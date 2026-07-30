#!/usr/bin/env python3
"""Run Subrat trigger and behavior fixtures through a caller-supplied agent driver.

The driver is a JSON array of command arguments containing ``{prompt}``,
``{repo_root}``, and ``{plugin_root}`` placeholders. It must emit JSON or JSONL
events and honor ``SUBRAT_EVAL_READ_ONLY=1`` by preventing mutations.
"""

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
IGNORED_WORKSPACE_NAMES = {".git", ".cache", ".pytest_cache", "node_modules", "__pycache__"}


def driver_args(value: str | None) -> list[str]:
    raw = value or os.environ.get("SUBRAT_EVAL_COMMAND")
    if not raw:
        raise ValueError("provide --command-json or SUBRAT_EVAL_COMMAND")
    parsed = json.loads(raw)
    if not isinstance(parsed, list) or not parsed or not all(isinstance(item, str) for item in parsed):
        raise ValueError("agent command must be a non-empty JSON array of strings")
    joined = "\n".join(parsed)
    if "{prompt}" not in joined or "{plugin_root}" not in joined:
        raise ValueError("agent command must include {prompt} and {plugin_root}")
    return parsed


def parse_events(stdout: str) -> tuple[list[Any], str | None]:
    """Parse one JSON document or a complete JSONL event stream."""
    if not stdout.strip():
        return [], "driver output was empty"
    try:
        return [json.loads(stdout)], None
    except json.JSONDecodeError:
        pass
    events: list[Any] = []
    for number, line in enumerate(stdout.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            return [], f"driver output contained invalid JSONL at line {number}"
    return (events, None) if events else ([], "driver output was empty")


def workspace_snapshot(root: Path) -> dict[str, bytes]:
    """Capture files the driver is allowed to see, excluding disposable metadata."""
    snapshot: dict[str, bytes] = {}
    for path in root.rglob("*"):
        if not path.is_file() or any(part in IGNORED_WORKSPACE_NAMES for part in path.parts):
            continue
        snapshot[str(path.relative_to(root))] = path.read_bytes()
    return snapshot


def isolated_workspace() -> tuple[tempfile.TemporaryDirectory[str], Path, Path, dict[str, bytes]]:
    temporary = tempfile.TemporaryDirectory(prefix="subrat-eval-")
    root = Path(temporary.name) / "repo"
    shutil.copytree(
        REPO_ROOT,
        root,
        ignore=shutil.ignore_patterns(*IGNORED_WORKSPACE_NAMES),
    )
    # A private repository lets drivers safely run ordinary read-only Git probes
    # without sharing the caller's index, worktrees, or hooks.
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    return temporary, root, root / PLUGIN_RELATIVE, workspace_snapshot(root)


def mutation_error(root: Path, before: dict[str, bytes]) -> str | None:
    after = workspace_snapshot(root)
    if before == after:
        return None
    return "driver mutated the isolated workspace despite SUBRAT_EVAL_READ_ONLY=1"


def run_agent(prompt: str, template: list[str], timeout: int) -> dict[str, Any]:
    temporary, workspace_root, workspace_plugin, before = isolated_workspace()
    values = {
        "prompt": prompt,
        "repo_root": str(workspace_root),
        "plugin_root": str(workspace_plugin),
    }
    command = [argument.format(**values) for argument in template]
    environment = dict(os.environ)
    environment["SUBRAT_EVAL_READ_ONLY"] = "1"
    try:
        process = subprocess.run(
            command,
            cwd=workspace_root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        result = {"error": "timeout", "events": [], "response": ""}
    else:
        events, output_error = parse_events(process.stdout)
        error: str | None = None
        if process.returncode != 0:
            error = f"driver exited with status {process.returncode}"
        elif output_error:
            error = output_error
        result = {
            "returncode": process.returncode,
            "events": events,
            "response": extract_response(events),
            "stderr": process.stderr,
            "error": error,
        }
    mutation = mutation_error(workspace_root, before)
    temporary.cleanup()
    if mutation:
        result["error"] = mutation if not result.get("error") else f"{result['error']}; {mutation}"
    return result


def walk(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from walk(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from walk(nested)


def candidate_skill(node: dict[str, Any]) -> str | None:
    kind = str(node.get("type", "")).lower().replace("-", "_")
    if kind in {"skill", "skill_use", "skill_invocation"}:
        for key in ("skill", "name", "skill_name"):
            if isinstance(node.get(key), str):
                return node[key]
    if kind == "tool_use" and str(node.get("name", "")).lower() in {"skill", "use_skill"}:
        payload = node.get("input", {})
        if isinstance(payload, str):
            return payload
        if isinstance(payload, dict):
            for key in ("skill", "name", "skill_name"):
                if isinstance(payload.get(key), str):
                    return payload[key]
    return None


def canonical_name(value: str) -> str:
    return value.rsplit(":", 1)[-1].strip()


def detect_trigger(events: list[Any], target_name: str) -> bool:
    """Return true only for an exact structured skill-invocation event."""
    return any(
        canonical_name(candidate) == target_name
        for event in events
        for node in walk(event)
        if (candidate := candidate_skill(node)) is not None
    )


def extract_response(events: list[Any]) -> str:
    candidates: list[str] = []
    for event in events:
        for node in walk(event):
            for key in ("result", "response", "text"):
                value = node.get(key)
                if isinstance(value, str) and value.strip():
                    candidates.append(value)
    return candidates[-1] if candidates else ""


def run_trigger(fixture: Path, target: str, timeout: int, template: list[str]) -> dict[str, Any]:
    results = []
    for case in json.loads(fixture.read_text(encoding="utf-8")):
        run = run_agent(case["query"], template, timeout)
        triggered = detect_trigger(run["events"], target)
        results.append(
            {
                "query": case["query"],
                "should_trigger": case["should_trigger"],
                "triggered": triggered,
                "pass": run.get("error") is None and triggered == case["should_trigger"],
                "error": run.get("error"),
            }
        )
    passed = sum(result["pass"] for result in results)
    return {
        "fixture": str(fixture),
        "target": target,
        "summary": {"total": len(results), "passed": passed, "failed": len(results) - passed},
        "results": results,
    }


GRADER_PROMPT = """Grade the response against each assertion independently.

Original prompt:
{prompt}

Response:
{response}

Assertions:
{assertions}

Return only a JSON array in the same order:
[{{"assertion":"...", "pass":true, "reason":"one sentence"}}]
"""


def parse_grade(text: str) -> Any:
    try:
        start = text.index("[")
        return json.loads(text[start:])
    except (ValueError, json.JSONDecodeError):
        return {"error": "grader output was not a JSON array", "raw": text}


def validate_grade(grade: Any, assertions: list[str]) -> str | None:
    """Validate the canonical one-result-per-assertion grader contract."""
    if not isinstance(grade, list) or len(grade) != len(assertions):
        return "grader output did not provide one result per assertion"
    for index, (result, assertion) in enumerate(zip(grade, assertions, strict=True)):
        if not isinstance(result, dict):
            return f"grader result {index} must be an object"
        if result.get("assertion") != assertion:
            return f"grader result {index} did not echo the corresponding assertion"
        if not isinstance(result.get("pass"), bool):
            return f"grader result {index} requires a boolean pass value"
        if not isinstance(result.get("reason"), str) or not result["reason"].strip():
            return f"grader result {index} requires a non-empty reason"
    return None


def run_task(fixture: Path, timeout: int, template: list[str]) -> dict[str, Any]:
    data = json.loads(fixture.read_text(encoding="utf-8"))
    results = []
    for case in data["evals"]:
        run = run_agent(case["prompt"], template, timeout)
        assertions = [item["text"] for item in case.get("assertions", [])]
        grade: Any = None
        grader_error: str | None = None
        if assertions and not run.get("error") and not run["response"]:
            grader_error = "driver emitted no response text for a behavior case"
        if assertions and not run.get("error") and not grader_error:
            grader = run_agent(
                GRADER_PROMPT.format(
                    prompt=case["prompt"],
                    response=run["response"],
                    assertions="\n".join(f"- {item}" for item in assertions),
                ),
                template,
                timeout,
            )
            grader_error = grader.get("error")
            if not grader_error:
                grade = parse_grade(grader["response"])
                grader_error = validate_grade(grade, assertions)
        passed = (
            not run.get("error")
            and not grader_error
            and isinstance(grade, list)
            and all(item["pass"] for item in grade)
        )
        results.append(
            {
                "id": case.get("id"),
                "kind": case.get("kind", "behavior"),
                "response": run["response"],
                "grading": grade,
                "error": run.get("error"),
                "grader_error": grader_error,
                "pass": passed,
            }
        )
    return {"fixture": str(fixture), "skill_name": data["skill_name"], "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    check = subparsers.add_parser("check", help="Run fast static maintenance checks")
    check.add_argument("extra", nargs="*")
    trigger = subparsers.add_parser("trigger", help="Run trigger accuracy fixtures")
    trigger.add_argument("--fixture", required=True)
    trigger.add_argument("--target-name", required=True)
    trigger.add_argument("--command-json")
    trigger.add_argument("--timeout", type=int, default=90)
    task = subparsers.add_parser("task", help="Run behavior fixtures in read-only mode")
    task.add_argument("--fixture", required=True)
    task.add_argument("--command-json")
    task.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    if args.mode == "check":
        return subprocess.run([sys.executable, str(MAINTENANCE), "check", *args.extra], cwd=REPO_ROOT).returncode

    try:
        template = driver_args(args.command_json)
    except (ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))

    if args.mode == "trigger":
        output = run_trigger(Path(args.fixture), args.target_name, args.timeout, template)
        failed = output["summary"]["failed"] > 0
    else:
        output = run_task(Path(args.fixture), args.timeout, template)
        failed = any(
            result.get("error")
            or result.get("grader_error")
            or isinstance(result["grading"], dict)
            or result["grading"] is None
            or (
                isinstance(result["grading"], list)
                and any(not assertion.get("pass", False) for assertion in result["grading"])
            )
            for result in output["results"]
        )
    print(json.dumps(output, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
