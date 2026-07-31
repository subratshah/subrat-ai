#!/usr/bin/env python3
"""Validate and project host-neutral routing capability catalogs."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable

VOCABULARY_KEYS = {
    "operations",
    "entrypoints",
    "costs",
    "mutations",
    "catalogStatuses",
    "resultStatuses",
    "domains",
    "concerns",
    "capabilities",
    "artifacts",
    "outputContracts",
}
SKILL_ROOT_KEYS = {"schemaVersion", "skills"}
AGENT_ROOT_KEYS = {"schemaVersion", "agents"}
SKILL_KEYS = {"name", "family", "description", "evalPath", "status", "modes"}
AGENT_KEYS = {"name", "modes"}
MODE_KEYS = {
    "name",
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
KEBAB_CASE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def load_vocabulary(path: Path) -> dict[str, frozenset[str]]:
    """Load the finite authored vocabulary without inventing defaults."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("routing vocabulary root must be an object")
    expected = VOCABULARY_KEYS | {"schemaVersion"}
    if set(raw) != expected:
        raise ValueError(
            f"routing vocabulary keys missing={sorted(expected - set(raw))} "
            f"unknown={sorted(set(raw) - expected)}"
        )
    if raw["schemaVersion"] != 1:
        raise ValueError("routing vocabulary schemaVersion must be 1")
    vocabulary: dict[str, frozenset[str]] = {}
    for key in sorted(VOCABULARY_KEYS):
        values = raw[key]
        if (
            not isinstance(values, list)
            or not values
            or any(not isinstance(value, str) or not value for value in values)
            or len(values) != len(set(values))
        ):
            raise ValueError(f"routing vocabulary {key} must be a non-empty unique string array")
        vocabulary[key] = frozenset(values)
    return vocabulary


def _object_keys(
    value: Any,
    expected: set[str],
    label: str,
    problems: list[str],
) -> bool:
    if not isinstance(value, dict):
        problems.append(f"{label} must be an object")
        return False
    missing = expected - set(value)
    unknown = set(value) - expected
    if missing or unknown:
        problems.append(f"{label} missing={sorted(missing)} unknown={sorted(unknown)}")
        return False
    return True


def _unique_strings(
    value: Any,
    label: str,
    problems: list[str],
    *,
    nonempty: bool = False,
    kebab: bool = False,
) -> list[str] | None:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        problems.append(f"{label} must be a string array")
        return None
    if nonempty and not value:
        problems.append(f"{label} must not be empty")
    if len(value) != len(set(value)):
        problems.append(f"{label} must not contain duplicates")
    if kebab:
        for item in value:
            if not KEBAB_CASE.fullmatch(item):
                problems.append(f"{label} contains non-kebab-case value {item!r}")
    return value


def _enum(
    value: Any,
    allowed: frozenset[str],
    label: str,
    problems: list[str],
) -> None:
    if not isinstance(value, str) or value not in allowed:
        problems.append(f"{label} has unknown value {value!r}")


def _enum_array(
    value: Any,
    allowed: frozenset[str],
    label: str,
    problems: list[str],
    *,
    nonempty: bool = False,
) -> list[str] | None:
    values = _unique_strings(value, label, problems, nonempty=nonempty)
    if values is not None:
        for item in values:
            if item not in allowed:
                problems.append(f"{label} has unknown value {item!r}")
    return values


def _validate_mode(
    mode: Any,
    label: str,
    vocabulary: dict[str, frozenset[str]],
    problems: list[str],
    *,
    worker: bool,
) -> None:
    if not _object_keys(mode, MODE_KEYS, label, problems):
        return
    name = mode["name"]
    if not isinstance(name, str) or not KEBAB_CASE.fullmatch(name):
        problems.append(f"{label}.name must be kebab-case")
    entrypoint = mode["entrypoint"]
    _enum(entrypoint, vocabulary["entrypoints"], f"{label}.entrypoint", problems)
    public = entrypoint in {"public", "both"}
    _unique_strings(
        mode["intents"],
        f"{label}.intents",
        problems,
        nonempty=public,
        kebab=True,
    )
    _enum(mode["operation"], vocabulary["operations"], f"{label}.operation", problems)
    accepts = _enum_array(
        mode["accepts"],
        vocabulary["artifacts"],
        f"{label}.accepts",
        problems,
        nonempty=True,
    )
    produces = _enum_array(
        mode["produces"],
        vocabulary["artifacts"],
        f"{label}.produces",
        problems,
        nonempty=True,
    )
    _enum_array(
        mode["requiresArtifacts"],
        vocabulary["artifacts"],
        f"{label}.requiresArtifacts",
        problems,
    )
    capabilities = _enum_array(
        mode["requiredCapabilities"],
        vocabulary["capabilities"],
        f"{label}.requiredCapabilities",
        problems,
    )
    _enum(mode["mutation"], vocabulary["mutations"], f"{label}.mutation", problems)
    _enum(mode["cost"], vocabulary["costs"], f"{label}.cost", problems)
    _enum(
        mode["outputContract"],
        vocabulary["outputContracts"],
        f"{label}.outputContract",
        problems,
    )
    _enum_array(mode["domains"], vocabulary["domains"], f"{label}.domains", problems)
    _enum_array(mode["concerns"], vocabulary["concerns"], f"{label}.concerns", problems)
    if worker:
        if mode["mutation"] != "none":
            problems.append(f"{label} worker mode must be read-only")
        if entrypoint != "internal":
            problems.append(f"{label} worker mode must use internal entrypoint")
        if capabilities is not None and "subagents.run" in capabilities:
            problems.append(f"{label} worker mode must not dispatch workers")
    if (
        accepts is not None
        and produces is not None
        and set(accepts) & set(produces)
        and mode["operation"] != "update"
    ):
        overlap = sorted(set(accepts) & set(produces))
        problems.append(
            f"{label} consumes and produces {overlap}; operation must be update"
        )


def validate_catalogs(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    vocabulary: dict[str, frozenset[str]],
) -> list[str]:
    """Return all structural and finite-vocabulary contract violations."""
    problems: list[str] = []
    if set(vocabulary) != VOCABULARY_KEYS:
        problems.append("vocabulary has incomplete or unknown sets")
        return problems

    valid_skill_root = _object_keys(
        skill_catalog, SKILL_ROOT_KEYS, "skill catalog", problems
    )
    valid_agent_root = _object_keys(
        agent_catalog, AGENT_ROOT_KEYS, "agent catalog", problems
    )
    if not valid_skill_root or not valid_agent_root:
        return problems
    if skill_catalog["schemaVersion"] != 2:
        problems.append("skill catalog schemaVersion must be 2")
    if agent_catalog["schemaVersion"] != 1:
        problems.append("agent catalog schemaVersion must be 1")

    collections = (
        ("skill", skill_catalog["skills"], SKILL_KEYS),
        ("agent", agent_catalog["agents"], AGENT_KEYS),
    )
    capability_ids: set[str] = set()
    producers: set[str] = set()
    requirements: list[tuple[str, str]] = []
    for kind, records, expected_keys in collections:
        if not isinstance(records, list) or not records:
            problems.append(f"{kind} catalog entries must be a non-empty array")
            continue
        names: set[str] = set()
        for index, record in enumerate(records):
            label = f"{kind}s[{index}]"
            if not _object_keys(record, expected_keys, label, problems):
                continue
            name = record["name"]
            if not isinstance(name, str) or not KEBAB_CASE.fullmatch(name):
                problems.append(f"{label}.name must be kebab-case")
                name = f"invalid-{index}"
            elif name in names:
                problems.append(f"duplicate {kind} name {name!r}")
            names.add(name)
            if kind == "skill":
                if not isinstance(record["description"], str) or not record["description"].strip():
                    problems.append(f"{label}.description must be non-empty")
                _enum(
                    record["status"],
                    vocabulary["catalogStatuses"],
                    f"{label}.status",
                    problems,
                )
                if (
                    not isinstance(record["family"], str)
                    or not KEBAB_CASE.fullmatch(record["family"])
                ):
                    problems.append(f"{label}.family must be kebab-case")
                if record["evalPath"] != f"evals/{name}":
                    problems.append(f"{label}.evalPath must be evals/{name}")
            modes = record["modes"]
            if not isinstance(modes, list) or not modes:
                problems.append(f"{label}.modes must be a non-empty array")
                continue
            mode_names: set[str] = set()
            for mode_index, mode in enumerate(modes):
                mode_label = f"{label}.modes[{mode_index}]"
                _validate_mode(
                    mode,
                    mode_label,
                    vocabulary,
                    problems,
                    worker=kind == "agent",
                )
                if not isinstance(mode, dict):
                    continue
                mode_name = mode.get("name")
                capability_id = f"{kind}:{name}:{mode_name}"
                if isinstance(mode_name, str):
                    if mode_name in mode_names or capability_id in capability_ids:
                        problems.append(f"duplicate capability mode id {capability_id!r}")
                    mode_names.add(mode_name)
                    capability_ids.add(capability_id)
                if set(MODE_KEYS).issubset(mode):
                    if isinstance(mode["produces"], list):
                        producers.update(
                            item for item in mode["produces"] if isinstance(item, str)
                        )
                    if isinstance(mode["requiresArtifacts"], list):
                        requirements.extend(
                            (capability_id, artifact)
                            for artifact in mode["requiresArtifacts"]
                            if isinstance(artifact, str)
                        )
    for capability_id, artifact in requirements:
        if artifact not in producers:
            problems.append(
                f"{capability_id} requires artifact {artifact!r} with no declared producer"
            )
    return problems


def _records(
    skill_catalog: dict[str, Any], agent_catalog: dict[str, Any]
) -> Iterable[dict[str, Any]]:
    for kind, entries in (
        ("skill", skill_catalog["skills"]),
        ("agent", agent_catalog["agents"]),
    ):
        for entry in entries:
            for mode in entry["modes"]:
                yield {
                    "id": f"{kind}:{entry['name']}:{mode['name']}",
                    "kind": kind,
                    "name": entry["name"],
                    "mode": mode["name"],
                    "intents": sorted(mode["intents"]),
                    "operation": mode["operation"],
                    "accepts": sorted(mode["accepts"]),
                    "produces": sorted(mode["produces"]),
                    "requiresArtifacts": sorted(mode["requiresArtifacts"]),
                    "requiredCapabilities": sorted(mode["requiredCapabilities"]),
                    "mutation": mode["mutation"],
                    "cost": mode["cost"],
                    "outputContract": mode["outputContract"],
                    "entrypoint": mode["entrypoint"],
                    "domains": sorted(mode["domains"]),
                    "concerns": sorted(mode["concerns"]),
                }


def build_routing_index(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    plugin_version: str,
) -> dict[str, Any]:
    """Project authored catalogs into the compact deterministic runtime index."""
    return {
        "schemaVersion": 1,
        "pluginVersion": plugin_version,
        "capabilities": sorted(_records(skill_catalog, agent_catalog), key=lambda item: item["id"]),
    }


def render_routing_graph(index: dict[str, Any]) -> str:
    """Render artifact dependency edges; never infer caller/callee relationships."""
    records = sorted(index["capabilities"], key=lambda item: item["id"])
    producers: dict[str, list[str]] = {}
    for record in records:
        for artifact in record["produces"]:
            producers.setdefault(artifact, []).append(record["id"])

    edges: set[tuple[str, str, str]] = set()
    for consumer in records:
        for artifact in consumer["requiresArtifacts"]:
            for producer in producers.get(artifact, []):
                if producer != consumer["id"]:
                    edges.add((producer, consumer["id"], artifact))

    lines = [
        "flowchart LR",
        "  %% Generated from typed artifact requirements; do not edit.",
    ]
    for record in records:
        node_id = _mermaid_id(record["id"])
        label = _mermaid_label(record["id"])
        lines.append(f'  {node_id}["{label}"]')
    for producer, consumer, artifact in sorted(edges):
        lines.append(
            f'  {_mermaid_id(producer)} -->|"{_mermaid_label(artifact)}"| '
            f"{_mermaid_id(consumer)}"
        )
    return "\n".join(lines) + "\n"


def _mermaid_id(value: str) -> str:
    return "cap_" + re.sub(r"[^A-Za-z0-9_]", "_", value)


def _mermaid_label(value: str) -> str:
    return value.replace('"', "&quot;")
