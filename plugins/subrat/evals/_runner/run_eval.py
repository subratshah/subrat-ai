#!/usr/bin/env python3
"""Minimal eval runner for subrat's per-skill evals.json / trigger-evals.json
fixtures, plus the cross-cutting manifest-consistency check.

This is a lightweight adaptation of skill-creator's scripts/run_eval.py
(see ~/.claude/plugins/cache/*/skill-creator*/skills/skill-creator/scripts/),
trimmed to what subrat's existing fixtures need. It does not reimplement
skill-creator's benchmark/loop/description-tuning machinery — just enough to
execute what's already checked in under skills/*/evals/ and evals/<name>/.

Modes
-----
trigger    Run a trigger-evals.json fixture: for each {query, should_trigger}
           case, invoke `claude -p <query>` and check whether the target
           skill/command is actually invoked (via the Skill tool).

task       Run an evals.json fixture: for each {prompt, expected_output,
           assertions} case, invoke `claude -p <prompt>`, then use a second
           `claude -p` call as an LLM grader to check the transcript against
           each assertion. Prints a PASS/FAIL per assertion.

consistency  Run manifest_consistency.py (see that file for what it checks).
             Equivalent to: python3 manifest_consistency.py [--json]

Examples
--------
    # Trigger accuracy for the daily-standup skill
    python3 run_eval.py trigger \\
        --fixture ../../skills/daily-standup/evals/trigger-evals.json \\
        --target-name daily-standup

    # Task/output-quality eval for ask-em
    python3 run_eval.py task --fixture ../ask-em/evals.json

    # Cross-cutting consistency check (safe to re-run any time)
    python3 run_eval.py consistency

Requires the `claude` CLI on PATH. Not wired into CI — this is a manual /
periodic benchmarking tool, matching how skill-creator's evals are used.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent


def find_project_root() -> Path:
    """Walk up from cwd looking for .claude/, so `claude -p` sees this repo."""
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / ".claude").is_dir() or (parent / ".claude-plugin").exists():
            return parent
    return current


def run_claude_p(prompt: str, project_root: Path, timeout: int, model: str | None) -> dict:
    """Run `claude -p <prompt>` and return the parsed final JSON result.

    Uses --output-format json (single final message) rather than streaming —
    simpler and sufficient for grading transcripts after the fact.
    """
    cmd = ["claude", "-p", prompt, "--output-format", "json"]
    if model:
        cmd.extend(["--model", model])
    try:
        proc = subprocess.run(
            cmd, cwd=project_root, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return {"error": "timeout", "result": ""}
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"error": "unparseable output", "raw": proc.stdout, "stderr": proc.stderr}


def detect_trigger(result: dict, target_name: str) -> bool:
    """Heuristic: did the transcript/result mention invoking the target skill?

    `claude -p --output-format json` doesn't expose intermediate tool_use
    blocks directly, so this checks the final result text plus any available
    tool-call trace for the target's name. For higher-fidelity trigger
    detection (watching stream events live), port skill-creator's
    run_single_query() — this is the "lightweight" tradeoff called out in
    this runner's docstring.
    """
    haystack = json.dumps(result)
    return target_name in haystack


def run_trigger(fixture_path: Path, target_name: str, timeout: int, model: str | None) -> dict:
    cases = json.loads(fixture_path.read_text())
    project_root = find_project_root()
    results = []
    for case in cases:
        query = case["query"]
        should_trigger = case["should_trigger"]
        result = run_claude_p(query, project_root, timeout, model)
        triggered = detect_trigger(result, target_name)
        results.append({
            "query": query,
            "should_trigger": should_trigger,
            "triggered": triggered,
            "pass": triggered == should_trigger,
        })
    passed = sum(1 for r in results if r["pass"])
    return {"fixture": str(fixture_path), "target": target_name,
            "summary": {"total": len(results), "passed": passed, "failed": len(results) - passed},
            "results": results}


GRADER_PROMPT_TEMPLATE = """You are grading whether an AI assistant's response to a prompt satisfies a list of assertions.

Prompt given to the assistant:
{prompt}

Assistant's response:
{response}

Assertions to check (each must be independently judged true/false against the response above):
{assertions}

Respond with ONLY a JSON array, one object per assertion, in the same order, like:
[{{"assertion": "<text>", "pass": true, "reason": "<one sentence>"}}]
No other text."""


def run_task(fixture_path: Path, timeout: int, model: str | None, grader_model: str | None) -> dict:
    data = json.loads(fixture_path.read_text())
    project_root = find_project_root()
    results = []
    for case in data.get("evals", []):
        result = run_claude_p(case["prompt"], project_root, timeout, model)
        response_text = result.get("result", json.dumps(result))
        assertions = case.get("assertions", [])
        assertion_texts = "\n".join(f"- {a['text']}" for a in assertions)
        grading = None
        if assertions:
            grader_result = run_claude_p(
                GRADER_PROMPT_TEMPLATE.format(
                    prompt=case["prompt"], response=response_text, assertions=assertion_texts
                ),
                project_root,
                timeout,
                grader_model or model,
            )
            grader_text = grader_result.get("result", "")
            try:
                start = grader_text.index("[")
                grading = json.loads(grader_text[start:])
            except (ValueError, json.JSONDecodeError):
                grading = {"error": "grader output unparseable", "raw": grader_text}
        results.append({
            "id": case.get("id"),
            "prompt": case["prompt"],
            "response": response_text,
            "grading": grading,
        })
    return {"fixture": str(fixture_path), "skill_name": data.get("skill_name"), "results": results}


def run_consistency(plugin_root: str | None, as_json: bool) -> int:
    cmd = [sys.executable, str(RUNNER_DIR / "manifest_consistency.py")]
    if plugin_root:
        cmd.extend(["--plugin-root", plugin_root])
    if as_json:
        cmd.append("--json")
    proc = subprocess.run(cmd)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)

    p_trigger = sub.add_parser("trigger", help="Run a trigger-evals.json fixture")
    p_trigger.add_argument("--fixture", required=True, help="Path to trigger-evals.json")
    p_trigger.add_argument("--target-name", required=True, help="Skill/command name expected to trigger")
    p_trigger.add_argument("--timeout", type=int, default=60)
    p_trigger.add_argument("--model", default=None)

    p_task = sub.add_parser("task", help="Run an evals.json fixture with LLM grading")
    p_task.add_argument("--fixture", required=True, help="Path to evals.json")
    p_task.add_argument("--timeout", type=int, default=120)
    p_task.add_argument("--model", default=None, help="Model to run the prompt with")
    p_task.add_argument("--grader-model", default=None, help="Model to use for grading (default: same as --model)")

    p_consistency = sub.add_parser("consistency", help="Run the manifest-consistency check")
    p_consistency.add_argument("--plugin-root", default=None)
    p_consistency.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.mode == "trigger":
        output = run_trigger(Path(args.fixture), args.target_name, args.timeout, args.model)
        print(json.dumps(output, indent=2))
        return 0 if output["summary"]["failed"] == 0 else 1

    if args.mode == "task":
        output = run_task(Path(args.fixture), args.timeout, args.model, args.grader_model)
        print(json.dumps(output, indent=2))
        return 0

    if args.mode == "consistency":
        return run_consistency(args.plugin_root, args.json)

    return 1


if __name__ == "__main__":
    sys.exit(main())
