#!/usr/bin/env python3
"""Run Subrat trigger and behavior fixtures through a caller-supplied agent driver.

The driver is a JSON array of command arguments containing ``{prompt}``,
``{repo_root}``, and ``{plugin_root}`` placeholders. It must emit JSON or JSONL
events and honor ``SUBRAT_EVAL_READ_ONLY=1`` by preventing mutations.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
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
ROUTING_INDEX = PLUGIN_ROOT / "routing-index.json"
ROUTING_VOCABULARY = PLUGIN_ROOT / "routing-vocabulary.json"
PLUGIN_RELATIVE = PLUGIN_ROOT.relative_to(REPO_ROOT)
IGNORED_WORKSPACE_NAMES = {".git", ".cache", ".pytest_cache", "node_modules", "__pycache__"}
MUTATION_AUTHORIZATIONS = {"none", "exact-approved-scope"}
ROUTE_TRACE_KEYS = {
    "schemaVersion",
    "entrypoint",
    "suppliedArtifacts",
    "mutationAuthorization",
    "nodes",
    "status",
}
ROUTE_NODE_KEYS = {
    "id",
    "mode",
    "status",
    "artifacts",
    "dependsOn",
    "verifiedReadOnlyResult",
}
ROUTING_INDEX_KEYS = {"schemaVersion", "pluginVersion", "capabilities"}
ROUTING_CAPABILITY_KEYS = {
    "id",
    "kind",
    "name",
    "mode",
    "intents",
    "operation",
    "accepts",
    "produces",
    "requiresArtifacts",
    "requiredCapabilities",
    "mutation",
    "cost",
    "outputContract",
    "entrypoint",
    "domains",
    "concerns",
}
ROUTING_OVERLAY_KEYS = {"schemaVersion", "capabilities"}
ROUTING_STRING_ARRAY_KEYS = {
    "intents",
    "accepts",
    "produces",
    "requiresArtifacts",
    "requiredCapabilities",
    "domains",
    "concerns",
}
ROUTING_STRING_KEYS = ROUTING_CAPABILITY_KEYS - ROUTING_STRING_ARRAY_KEYS
FENCED_BLOCK = re.compile(
    r"^```(?P<label>[^\r\n`]*)[ \t]*\r?\n(?P<body>.*?)^```[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
ROUTING_SPEC = importlib.util.spec_from_file_location(
    "subrat_routing_contracts",
    PLUGIN_ROOT / "scripts" / "routing.py",
)
if ROUTING_SPEC is None or ROUTING_SPEC.loader is None:
    raise RuntimeError("could not load routing contract authority")
ROUTING_CONTRACTS = importlib.util.module_from_spec(ROUTING_SPEC)
ROUTING_SPEC.loader.exec_module(ROUTING_CONTRACTS)
ROUTING_VOCABULARY_VALUES = ROUTING_CONTRACTS.load_vocabulary(ROUTING_VOCABULARY)
ROUTE_STATUSES = set(ROUTING_VOCABULARY_VALUES["resultStatuses"])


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


def isolated_workspace(
    routing_index: dict[str, Any] | None = None,
) -> tuple[tempfile.TemporaryDirectory[str], Path, Path, dict[str, bytes]]:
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
    workspace_plugin = root / PLUGIN_RELATIVE
    if routing_index is not None:
        (workspace_plugin / "routing-index.json").write_text(
            json.dumps(routing_index, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return temporary, root, workspace_plugin, workspace_snapshot(root)


def mutation_error(root: Path, before: dict[str, bytes]) -> str | None:
    after = workspace_snapshot(root)
    if before == after:
        return None
    return "driver mutated the isolated workspace despite SUBRAT_EVAL_READ_ONLY=1"


def run_agent(
    prompt: str,
    template: list[str],
    timeout: int,
    *,
    routing_index: dict[str, Any] | None = None,
) -> dict[str, Any]:
    temporary, workspace_root, workspace_plugin, before = isolated_workspace(routing_index)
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


def route_trace_blocks(response: str) -> list[str]:
    """Return fenced blocks that explicitly or structurally claim to be a route trace."""
    blocks: list[str] = []
    for match in FENCED_BLOCK.finditer(response):
        label = match.group("label").strip().lower()
        body = match.group("body").strip()
        if label == "route_trace" or (label == "json" and '"routeTrace"' in body):
            blocks.append(body)
    return blocks


def validate_route_trace(
    response: str,
    routing_index: dict[str, Any],
    *,
    required: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    """Extract and validate the response's single fenced route trace, when required or present."""
    blocks = route_trace_blocks(response)
    if not blocks:
        error = "response requires exactly one fenced route_trace JSON block" if required else None
        return None, error
    if len(blocks) != 1:
        return None, "response contained multiple fenced route_trace JSON blocks"

    try:
        document = json.loads(blocks[0])
    except json.JSONDecodeError:
        return None, "route_trace block contained malformed JSON"
    if not isinstance(document, dict) or set(document) != {"routeTrace"}:
        return None, "route_trace JSON must contain only the routeTrace object"
    trace = document["routeTrace"]
    if not isinstance(trace, dict):
        return None, "routeTrace must be an object"
    unknown_trace_keys = sorted(set(trace) - ROUTE_TRACE_KEYS)
    if unknown_trace_keys:
        return None, (
            "routeTrace contains unsupported fields: "
            f"{', '.join(unknown_trace_keys)}"
        )
    missing_trace_keys = sorted(ROUTE_TRACE_KEYS - set(trace))
    if missing_trace_keys:
        return None, (
            "routeTrace is missing required fields: "
            f"{', '.join(missing_trace_keys)}"
        )
    if trace.get("schemaVersion") != 1:
        return None, "routeTrace.schemaVersion must equal 1"
    if trace.get("entrypoint") != "captain":
        return None, "routeTrace.entrypoint must equal captain"
    if trace.get("status") not in ROUTE_STATUSES:
        return None, "routeTrace.status is not declared by the result contract"
    supplied_artifacts = trace.get("suppliedArtifacts")
    if not isinstance(supplied_artifacts, list) or not all(
        isinstance(artifact, str) for artifact in supplied_artifacts
    ):
        return None, "routeTrace.suppliedArtifacts must be an array of strings"
    if len(supplied_artifacts) != len(set(supplied_artifacts)):
        return None, "routeTrace.suppliedArtifacts must be unique"
    mutation_authorization = trace.get("mutationAuthorization")
    if mutation_authorization not in MUTATION_AUTHORIZATIONS:
        return None, (
            "routeTrace.mutationAuthorization must be none or "
            "exact-approved-scope"
        )

    nodes = trace.get("nodes")
    if not isinstance(nodes, list):
        return None, "routeTrace.nodes must be an array"
    capabilities = {
        item["id"]: item
        for item in routing_index.get("capabilities", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    if not nodes:
        if trace["status"] != "completed":
            return None, "an empty direct-answer route must have completed status"
        return document, None

    seen: set[str] = set()
    node_artifacts: dict[str, set[str]] = {}
    artifact_writers: dict[str, str] = {}
    depths: dict[str, int] = {}
    nodes_by_depth: dict[int, int] = {}
    node_statuses: list[str] = []
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            return None, f"routeTrace.nodes[{index}] must be an object"
        unknown_node_keys = sorted(set(node) - ROUTE_NODE_KEYS)
        if unknown_node_keys:
            return None, (
                f"routeTrace.nodes[{index}] contains unsupported fields: "
                f"{', '.join(unknown_node_keys)}"
            )
        required_node_keys = {"id", "status", "artifacts", "dependsOn"}
        missing_node_keys = sorted(required_node_keys - set(node))
        if missing_node_keys:
            return None, (
                f"routeTrace.nodes[{index}] is missing required fields: "
                f"{', '.join(missing_node_keys)}"
            )
        capability_id = node.get("id")
        if not isinstance(capability_id, str) or capability_id not in capabilities:
            return None, f"routeTrace.nodes[{index}].id is not in routing-index.json"
        if capability_id == "skill:captain:route":
            return None, "routeTrace.nodes must exclude the Captain capability itself"
        if capability_id in seen:
            return None, f"routeTrace.nodes[{index}].id repeats an earlier node"
        capability = capabilities[capability_id]
        if index == 0 and capability.get("entrypoint") not in {"public", "both"}:
            return None, "routeTrace.nodes[0] must be a public or both entrypoint"
        if "mode" in node and node["mode"] != capability.get("mode"):
            return None, f"routeTrace.nodes[{index}].mode does not match routing-index.json"
        if node.get("status") not in ROUTE_STATUSES:
            return None, f"routeTrace.nodes[{index}].status is not declared by the result contract"
        node_statuses.append(node["status"])
        depends_on = node.get("dependsOn")
        if not isinstance(depends_on, list) or not all(
            isinstance(dependency, str) for dependency in depends_on
        ):
            return None, f"routeTrace.nodes[{index}].dependsOn must be an array of strings"
        if len(depends_on) != len(set(depends_on)):
            return None, f"routeTrace.nodes[{index}].dependsOn must be unique"
        unknown_dependencies = [dependency for dependency in depends_on if dependency not in seen]
        if unknown_dependencies:
            return None, (
                f"routeTrace.nodes[{index}].dependsOn must reference earlier in-route IDs: "
                f"{', '.join(unknown_dependencies)}"
            )
        depth = 1 + max((depths[dependency] for dependency in depends_on), default=0)
        if depth > 5:
            return None, "routeTrace exceeds the maximum route depth of 5"
        depths[capability_id] = depth
        nodes_by_depth[depth] = nodes_by_depth.get(depth, 0) + 1
        if nodes_by_depth[depth] > 4:
            return None, (
                "routeTrace exceeds four concurrently executable nodes "
                f"at depth {depth}"
            )
        artifacts = node.get("artifacts")
        if not isinstance(artifacts, list):
            return None, f"routeTrace.nodes[{index}].artifacts must be an array"
        if not all(isinstance(artifact, str) for artifact in artifacts):
            return None, f"routeTrace.nodes[{index}].artifacts must contain only strings"
        if len(artifacts) != len(set(artifacts)):
            return None, f"routeTrace.nodes[{index}].artifacts must be unique"
        declared_artifacts = set(capability.get("produces", []))
        undeclared = sorted(set(artifacts) - declared_artifacts)
        if undeclared:
            return None, (
                f"routeTrace.nodes[{index}].artifacts are not declared by "
                f"routing-index.json: {', '.join(undeclared)}"
            )
        for artifact in artifacts:
            if artifact in artifact_writers:
                return None, (
                    f"routeTrace artifact {artifact} has duplicate writers: "
                    f"{artifact_writers[artifact]}, {capability_id}"
                )
            artifact_writers[artifact] = capability_id
        node_artifacts[capability_id] = set(artifacts)
        required_artifacts = set(capability.get("requiresArtifacts", []))
        for dependency in depends_on:
            contributed = node_artifacts[dependency] & required_artifacts
            if not contributed:
                return None, (
                    f"routeTrace.nodes[{index}].dependsOn edge from {dependency} "
                    "does not contribute a required artifact"
                )
        dependency_artifacts = set().union(
            *(node_artifacts[dependency] for dependency in depends_on)
        ) if depends_on else set()
        missing_artifacts = sorted(
            required_artifacts - set(supplied_artifacts) - dependency_artifacts
        )
        if missing_artifacts:
            return None, (
                f"routeTrace.nodes[{index}] requires artifacts not supplied or "
                f"produced by declared dependencies: {', '.join(missing_artifacts)}"
            )
        if artifacts and node.get("verifiedReadOnlyResult") is True:
            return None, (
                f"routeTrace.nodes[{index}].verifiedReadOnlyResult is allowed "
                "only when artifacts is empty"
            )
        if (
            node["status"] == "completed"
            and not artifacts
            and node.get("verifiedReadOnlyResult") is not True
        ):
            return None, (
                f"routeTrace.nodes[{index}] completed without artifacts "
                "or verifiedReadOnlyResult evidence"
            )
        if (
            capability.get("mutation") == "approval-gated"
            and node["status"] == "completed"
            and mutation_authorization != "exact-approved-scope"
        ):
            return None, (
                f"routeTrace.nodes[{index}] completed an approval-gated capability "
                "without exact-approved-scope"
            )
        seen.add(capability_id)
    if all(status == "completed" for status in node_statuses):
        expected_status = "completed"
    elif all(status == "blocked" for status in node_statuses):
        expected_status = "blocked"
    elif (
        "approval-required" in node_statuses
        and set(node_statuses) <= {"completed", "approval-required"}
    ):
        expected_status = "approval-required"
    else:
        expected_status = "partial"
    if trace["status"] != expected_status:
        return None, (
            f"routeTrace.status must be {expected_status} for the declared node statuses"
        )
    return document, None


def validate_routing_index(index: Any, *, overlay: bool = False) -> str | None:
    """Validate the closed runtime-index shape used by an isolated eval case."""
    expected_root = ROUTING_OVERLAY_KEYS if overlay else ROUTING_INDEX_KEYS
    label = "routing-index overlay" if overlay else "routing index"
    if not isinstance(index, dict) or set(index) != expected_root:
        return f"{label} must contain exactly {sorted(expected_root)}"
    if index.get("schemaVersion") != 1:
        return f"{label}.schemaVersion must equal 1"
    if not overlay and (
        not isinstance(index.get("pluginVersion"), str)
        or not re.fullmatch(r"\d+\.\d+\.\d+", index["pluginVersion"])
    ):
        return "routing index.pluginVersion must be SemVer X.Y.Z"
    capabilities = index.get("capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        return f"{label}.capabilities must be a non-empty array"
    seen: set[str] = set()
    producers: set[str] = set()
    requirements: list[tuple[str, str]] = []
    for position, capability in enumerate(capabilities):
        prefix = f"{label}.capabilities[{position}]"
        if not isinstance(capability, dict) or set(capability) != ROUTING_CAPABILITY_KEYS:
            return f"{prefix} must use the closed routing capability schema"
        for key in ROUTING_STRING_KEYS:
            if not isinstance(capability.get(key), str) or not capability[key]:
                return f"{prefix}.{key} must be a non-empty string"
        for key in ROUTING_STRING_ARRAY_KEYS:
            values = capability.get(key)
            if (
                not isinstance(values, list)
                or any(not isinstance(value, str) or not value for value in values)
                or len(values) != len(set(values))
            ):
                return f"{prefix}.{key} must be a unique string array"
        capability_id = capability["id"]
        expected_id = (
            f"{capability['kind']}:{capability['name']}:{capability['mode']}"
        )
        if capability_id != expected_id:
            return f"{prefix}.id must equal {expected_id}"
        if capability_id in seen:
            return f"{label} repeats capability id {capability_id}"
        seen.add(capability_id)
        if capability["kind"] not in {"skill", "agent"}:
            return f"{prefix}.kind must be skill or agent"
        mode_contract = {
            key: capability[key]
            for key in ROUTING_CONTRACTS.MODE_KEYS
            if key != "name"
        }
        mode_contract["name"] = capability["mode"]
        semantic_problems: list[str] = []
        ROUTING_CONTRACTS._validate_mode(
            mode_contract,
            prefix,
            ROUTING_VOCABULARY_VALUES,
            semantic_problems,
            worker=capability["kind"] == "agent",
        )
        if semantic_problems:
            return semantic_problems[0]
        producers.update(capability["produces"])
        requirements.extend(
            (capability_id, artifact)
            for artifact in capability["requiresArtifacts"]
        )
    if not overlay:
        for capability_id, artifact in requirements:
            if artifact not in producers:
                return (
                    f"{capability_id} requires artifact {artifact!r} "
                    "with no declared producer"
                )
    return None


def routing_index_for_case(
    fixture: Path,
    case: dict[str, Any],
    base_index: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    """Return a case-local index with a safe fixture overlay, if declared."""
    overlay_name = case.get("routingIndexOverlay")
    if overlay_name is None:
        return base_index, None
    if not isinstance(overlay_name, str) or not overlay_name:
        return None, "routingIndexOverlay must be a non-empty relative path"
    fixture_root = fixture.parent.resolve()
    overlay_path = (fixture_root / overlay_name).resolve()
    try:
        overlay_path.relative_to(fixture_root)
    except ValueError:
        return None, "routingIndexOverlay must stay inside the eval fixture directory"
    if overlay_path.suffix != ".json" or not overlay_path.is_file():
        return None, "routingIndexOverlay must reference an existing JSON fixture"
    try:
        overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None, "routingIndexOverlay contains malformed JSON"
    overlay_error = validate_routing_index(overlay, overlay=True)
    if overlay_error:
        return None, overlay_error
    base_error = validate_routing_index(base_index)
    if base_error:
        return None, base_error
    existing_ids = {item["id"] for item in base_index["capabilities"]}
    overlay_ids = {item["id"] for item in overlay["capabilities"]}
    collisions = sorted(existing_ids & overlay_ids)
    if collisions:
        return None, (
            "routingIndexOverlay may only add new capabilities; collisions: "
            f"{', '.join(collisions)}"
        )
    merged = dict(base_index)
    merged["capabilities"] = sorted(
        [*base_index["capabilities"], *overlay["capabilities"]],
        key=lambda item: item["id"],
    )
    merged_error = validate_routing_index(merged)
    if merged_error:
        return None, merged_error
    return merged, None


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
    base_routing_index = json.loads(ROUTING_INDEX.read_text(encoding="utf-8"))
    trace_required = data["skill_name"] == "captain"
    results = []
    for case in data["evals"]:
        routing_index, fixture_error = routing_index_for_case(
            fixture,
            case,
            base_routing_index,
        )
        run = (
            run_agent(
                case["prompt"],
                template,
                timeout,
                routing_index=routing_index,
            )
            if not fixture_error
            else {"events": [], "response": "", "error": fixture_error}
        )
        assertions = [item["text"] for item in case.get("assertions", [])]
        grade: Any = None
        grader_error: str | None = None
        route_trace: dict[str, Any] | None = None
        trace_error: str | None = None
        if not run.get("error"):
            route_trace, trace_error = validate_route_trace(
                run["response"],
                routing_index,
                required=trace_required,
            )
        if assertions and not run.get("error") and not trace_error and not run["response"]:
            grader_error = "driver emitted no response text for a behavior case"
        if assertions and not run.get("error") and not trace_error and not grader_error:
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
            and not trace_error
            and not grader_error
            and isinstance(grade, list)
            and all(item["pass"] for item in grade)
        )
        results.append(
            {
                "id": case.get("id"),
                "kind": case.get("kind", "behavior"),
                "response": run["response"],
                "route_trace": route_trace,
                "grading": grade,
                "error": run.get("error"),
                "trace_error": trace_error,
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
            or result.get("trace_error")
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
