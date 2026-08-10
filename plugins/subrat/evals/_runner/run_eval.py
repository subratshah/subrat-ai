#!/usr/bin/env python3
"""Run Subrat trigger and behavior fixtures through a caller-supplied driver."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable

RUNNER_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = RUNNER_DIR.parents[1]
REPO_ROOT = PLUGIN_ROOT.parents[1]
MAINTENANCE = PLUGIN_ROOT / "scripts" / "plugin_maintenance.py"
PLUGIN_RELATIVE = PLUGIN_ROOT.relative_to(REPO_ROOT)
IGNORED = {".git", ".cache", ".pytest_cache", "node_modules", "__pycache__"}


def driver_args(value: str | None) -> list[str]:
    raw = value or os.environ.get("SUBRAT_EVAL_COMMAND")
    parsed = json.loads(raw) if raw else None
    if not isinstance(parsed, list) or not parsed or not all(isinstance(item, str) for item in parsed):
        raise ValueError("provide --command-json or SUBRAT_EVAL_COMMAND as a non-empty JSON string array")
    if "{prompt}" not in "\n".join(parsed) or "{plugin_root}" not in "\n".join(parsed):
        raise ValueError("agent command must include {prompt} and {plugin_root}")
    return parsed


def parse_events(stdout: str) -> tuple[list[Any], str | None]:
    if not stdout.strip():
        return [], "driver output was empty"
    try:
        return [json.loads(stdout)], None
    except json.JSONDecodeError:
        pass
    events: list[Any] = []
    for number, line in enumerate(stdout.splitlines(), 1):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            return [], f"driver output contained invalid JSONL at line {number}"
    return (events, None) if events else ([], "driver output was empty")


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and not any(part in IGNORED for part in path.parts)
    }


def walk(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from walk(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from walk(nested)


def extract_response(events: list[Any]) -> str:
    values = [
        node[key]
        for event in events
        for node in walk(event)
        for key in ("result", "response", "text")
        if isinstance(node.get(key), str) and node[key].strip()
    ]
    return values[-1] if values else ""


def run_agent(prompt: str, template: list[str], timeout: int) -> dict[str, Any]:
    temporary = tempfile.TemporaryDirectory(prefix="subrat-eval-")
    root = Path(temporary.name) / "repo"
    shutil.copytree(REPO_ROOT, root, ignore=shutil.ignore_patterns(*IGNORED))
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    before = snapshot(root)
    command = [part.format(prompt=prompt, repo_root=root, plugin_root=root / PLUGIN_RELATIVE) for part in template]
    environment = {**os.environ, "SUBRAT_EVAL_READ_ONLY": "1"}
    try:
        process = subprocess.run(command, cwd=root, env=environment, capture_output=True, text=True, timeout=timeout)
        events, parse_error = parse_events(process.stdout)
        error = f"driver exited with status {process.returncode}" if process.returncode else parse_error
        result = {"events": events, "response": extract_response(events), "stderr": process.stderr, "error": error}
    except subprocess.TimeoutExpired:
        result = {"events": [], "response": "", "error": "timeout"}
    if snapshot(root) != before:
        result["error"] = "; ".join(filter(None, [result.get("error"), "driver mutated the isolated workspace despite SUBRAT_EVAL_READ_ONLY=1"]))
    temporary.cleanup()
    return result


def skill_name(node: dict[str, Any]) -> str | None:
    kind = str(node.get("type", "")).lower().replace("-", "_")
    if kind in {"skill", "skill_use", "skill_invocation"}:
        return next((node[key] for key in ("skill", "name", "skill_name") if isinstance(node.get(key), str)), None)
    if kind == "tool_use" and str(node.get("name", "")).lower() in {"skill", "use_skill"}:
        payload = node.get("input")
        if isinstance(payload, str):
            return payload
        if isinstance(payload, dict):
            return next((payload[key] for key in ("skill", "name", "skill_name") if isinstance(payload.get(key), str)), None)
    return None


def run_trigger(fixture: Path, target: str, timeout: int, template: list[str]) -> dict[str, Any]:
    results = []
    for case in json.loads(fixture.read_text(encoding="utf-8")):
        run = run_agent(case["query"], template, timeout)
        triggered = any(name.rsplit(":", 1)[-1].strip() == target for event in run["events"] for node in walk(event) if (name := skill_name(node)))
        results.append({**case, "triggered": triggered, "pass": not run["error"] and triggered == case["should_trigger"], "error": run["error"]})
    passed = sum(result["pass"] for result in results)
    return {"fixture": str(fixture), "target": target, "summary": {"total": len(results), "passed": passed, "failed": len(results) - passed}, "results": results}


GRADER_PROMPT = """Grade each assertion independently. Return only a JSON array in order.

Original prompt:\n{prompt}\n
Response:\n{response}\n
Assertions:\n{assertions}\n
Format: [{{"assertion":"...","pass":true,"reason":"one sentence"}}]"""


def grade_response(prompt: str, response: str, assertions: list[str], template: list[str], timeout: int) -> tuple[Any, str | None]:
    run = run_agent(GRADER_PROMPT.format(prompt=prompt, response=response, assertions="\n".join(f"- {item}" for item in assertions)), template, timeout)
    if run["error"]:
        return None, run["error"]
    try:
        grade = json.loads(run["response"][run["response"].index("["):])
    except (ValueError, json.JSONDecodeError):
        return None, "grader output was not a JSON array"
    if not isinstance(grade, list) or len(grade) != len(assertions):
        return grade, "grader output did not provide one result per assertion"
    for assertion, result in zip(assertions, grade, strict=True):
        if not isinstance(result, dict) or result.get("assertion") != assertion or not isinstance(result.get("pass"), bool) or not isinstance(result.get("reason"), str) or not result["reason"].strip():
            return grade, "grader output violated the assertion contract"
    return grade, None


def run_task(fixture: Path, timeout: int, template: list[str]) -> dict[str, Any]:
    data = json.loads(fixture.read_text(encoding="utf-8"))
    results = []
    for case in data["evals"]:
        run = run_agent(case["prompt"], template, timeout)
        assertions = [item["text"] for item in case.get("assertions", [])]
        grade, grader_error = (None, None) if not assertions else grade_response(case["prompt"], run["response"], assertions, template, timeout) if not run["error"] and run["response"] else (None, "driver emitted no response text for a behavior case")
        results.append({"id": case.get("id"), "kind": case.get("kind", "behavior"), "response": run["response"], "grading": grade, "error": run["error"], "grader_error": grader_error, "pass": not run["error"] and not grader_error and isinstance(grade, list) and all(item["pass"] for item in grade)})
    return {"fixture": str(fixture), "skill_name": data["skill_name"], "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    check = subparsers.add_parser("check"); check.add_argument("extra", nargs="*")
    trigger = subparsers.add_parser("trigger"); trigger.add_argument("--fixture", required=True); trigger.add_argument("--target-name", required=True); trigger.add_argument("--command-json"); trigger.add_argument("--timeout", type=int, default=90)
    task = subparsers.add_parser("task"); task.add_argument("--fixture", required=True); task.add_argument("--command-json"); task.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    if args.mode == "check":
        return subprocess.run([sys.executable, str(MAINTENANCE), "check", *args.extra], cwd=REPO_ROOT).returncode
    try:
        template = driver_args(args.command_json)
    except (ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    output = run_trigger(Path(args.fixture), args.target_name, args.timeout, template) if args.mode == "trigger" else run_task(Path(args.fixture), args.timeout, template)
    failed = output["summary"]["failed"] > 0 if args.mode == "trigger" else any(not result["pass"] for result in output["results"])
    print(json.dumps(output, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
