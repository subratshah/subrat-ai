#!/usr/bin/env python3
"""Maintain and validate the agent-agnostic Subrat plugin.

This stdlib-only entry point owns generated skill tables and performs the fast
static checks used before slower host-native validation and prompt evaluations.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from routing import (
    build_routing_index,
    load_vocabulary,
    render_routing_graph,
    validate_catalogs,
)

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PLUGIN_ROOT.parents[1]
CATALOG_PATH = PLUGIN_ROOT / "skill-catalog.json"
AGENT_CATALOG_PATH = PLUGIN_ROOT / "agent-catalog.json"
ROUTING_VOCABULARY_PATH = PLUGIN_ROOT / "routing-vocabulary.json"
ROUTING_INDEX_PATH = PLUGIN_ROOT / "routing-index.json"
ROUTING_GRAPH_PATH = PLUGIN_ROOT / "routing-graph.mmd"
VERSION_PATH = PLUGIN_ROOT / "VERSION"
MANIFEST_PATHS = (
    PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
    PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
    PLUGIN_ROOT / "gemini-extension.json",
)
BEGIN = "<!-- BEGIN GENERATED:SKILL-CATALOG -->"
END = "<!-- END GENERATED:SKILL-CATALOG -->"

FAMILIES = {
    "pull-requests": "Pull requests",
    "planning": "Planning",
    "projects": "Projects",
    "delivery": "Delivery",
    "quality": "Quality",
    "utilities": "Utilities",
}
CATALOG_KEYS = {"schemaVersion", "skills"}
SKILL_KEYS = {
    "name",
    "family",
    "description",
    "evalPath",
    "status",
    "modes",
}
PORTABLE_FRONTMATTER = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
HOST_ADAPTER_SKILLS = {"setup", "plugin-force-update"}
STALE_PATTERNS = {
    "ask-em": re.compile(r"(?<![a-z0-9-])ask-em(?![a-z0-9-])"),
    "ci-check": re.compile(r"(?<![a-z0-9-])ci-check(?![a-z0-9-])"),
    "test-coverage": re.compile(r"(?<![a-z0-9-])test-coverage(?![a-z0-9-])"),
    "restore-backup": re.compile(r"(?<![a-z0-9-])restore-backup(?![a-z0-9-])"),
    "USER-CALUDE": re.compile(r"USER-CALUDE"),
    "project-ask": re.compile(r"(?<![a-z0-9-])project-ask(?![a-z0-9-])"),
    "project-snapshot": re.compile(
        r"(?<![a-z0-9-])project-snapshot(?![a-z0-9-])"
    ),
    "invalidate-cache": re.compile(
        r"(?<![a-z0-9-])invalidate-cache(?![a-z0-9-])"
    ),
    "force-update-plugin": re.compile(
        r"(?<![a-z0-9-])force-update-plugin(?![a-z0-9-])"
    ),
}
HOST_SPECIFIC_TOKEN = re.compile(
    r"/[A-Za-z0-9_-]+:|\$ARGUMENTS|\b(?:AskUserQuestion|TodoWrite|PushNotification|"
    r"ReportFindings|Skill tool|Agent tool|mcp__[A-Za-z0-9_]+|"
    r"Claude|Codex|Gemini|Cursor|Zed)\b",
)
TAUTOLOGICAL_ASSERTION = re.compile(
    r"follows the skill's documented workflow|follows the named skill's workflow",
    re.IGNORECASE,
)
WHITESPACE = re.compile(r"\s+")
MIN_CONCRETE_ASSERTIONS = 256
SEMVER = re.compile(r"\d+\.\d+\.\d+\Z")
EXTERNAL_PREFIXES = {
    "code-host",
    "work-items",
    "knowledge",
    "design",
    "messaging",
    "observability",
    "web",
}


@dataclass
class Problem:
    check: str
    message: str
    path: Path | None = None

    def display(self) -> str:
        location = ""
        if self.path:
            try:
                location = f"{self.path.relative_to(REPO_ROOT)}: "
            except ValueError:
                location = f"{self.path}: "
        return f"[{self.check}] {location}{self.message}"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_version(path: Path = VERSION_PATH) -> str:
    version = path.read_text(encoding="utf-8").strip()
    if not SEMVER.fullmatch(version):
        raise ValueError(f"{path}: version must be SemVer X.Y.Z")
    return version


def routing_artifact_contents(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    version: str,
) -> tuple[str, str]:
    index = build_routing_index(skill_catalog, agent_catalog, version)
    return (
        json.dumps(index, indent=2, sort_keys=True) + "\n",
        render_routing_graph(index),
    )


def check_routing_artifacts(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    vocabulary: dict[str, frozenset[str]],
    version: str,
    *,
    index_path: Path = ROUTING_INDEX_PATH,
    graph_path: Path = ROUTING_GRAPH_PATH,
) -> list[Problem]:
    """Validate authored catalogs and compare, without writing, generated artifacts."""
    validation = validate_catalogs(skill_catalog, agent_catalog, vocabulary)
    if validation:
        return [
            Problem("routing-catalog", message, AGENT_CATALOG_PATH)
            for message in validation
        ]
    expected_index, expected_graph = routing_artifact_contents(
        skill_catalog, agent_catalog, version
    )
    problems: list[Problem] = []
    for path, expected, label in (
        (index_path, expected_index, "routing index"),
        (graph_path, expected_graph, "routing graph"),
    ):
        try:
            observed = path.read_text(encoding="utf-8")
        except OSError:
            problems.append(Problem("routing-generated", f"{label} is missing", path))
            continue
        if observed != expected:
            problems.append(
                Problem(
                    "routing-generated",
                    f"{label} is stale; run routing --write",
                    path,
                )
            )
    return problems


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        os.fchmod(descriptor, 0o644)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        temporary.replace(path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def write_routing_artifacts(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    vocabulary: dict[str, frozenset[str]],
    version: str,
    *,
    index_path: Path = ROUTING_INDEX_PATH,
    graph_path: Path = ROUTING_GRAPH_PATH,
) -> list[Problem]:
    """Validate first, then atomically write the two generated routing artifacts."""
    validation = validate_catalogs(skill_catalog, agent_catalog, vocabulary)
    if validation:
        return [
            Problem("routing-catalog", message, AGENT_CATALOG_PATH)
            for message in validation
        ]
    index, graph = routing_artifact_contents(skill_catalog, agent_catalog, version)
    _atomic_write(index_path, index)
    _atomic_write(graph_path, graph)
    return []


def scalar(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if value[0] == value[-1] and value[0] in {'"', "'"}:
        try:
            return ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return value[1:-1]
    return value


def frontmatter(path: Path) -> tuple[dict[str, str], list[str]]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, ["missing opening delimiter"]
    end = text.find("\n---", 4)
    if end < 0:
        return {}, ["missing closing delimiter"]
    values: dict[str, str] = {}
    errors: list[str] = []
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t")):
            continue
        match = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):(?:\s*(.*))?$", line)
        if not match:
            errors.append(f"cannot parse frontmatter line: {line}")
            continue
        values[match.group(1)] = scalar(match.group(2) or "")
    return values, errors


def render_catalog(catalog: dict[str, Any]) -> str:
    lines = [BEGIN, "", "_Generated from `plugins/subrat/skill-catalog.json`; edit the catalog, then run `plugin_maintenance.py docs --write`._"]
    for family, title in FAMILIES.items():
        entries = [item for item in catalog["skills"] if item["family"] == family]
        if not entries:
            continue
        lines.extend(["", f"### {title}", "", "| Skill | Purpose |", "|---|---|"])
        for item in entries:
            lines.append(f"| `{item['name']}` | {item['description']} |")
    lines.extend(["", END])
    return "\n".join(lines)


def replace_generated(text: str, generated: str, path: Path) -> str:
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError(f"{path} must contain exactly one generated catalog marker pair")
    start = text.index(BEGIN)
    finish = text.index(END, start) + len(END)
    return text[:start] + generated + text[finish:]


def docs_paths() -> list[Path]:
    return [
        PLUGIN_ROOT / "README.md",
        PLUGIN_ROOT / "skills" / "help" / "SKILL.md",
    ]


def write_docs(catalog: dict[str, Any]) -> None:
    generated = render_catalog(catalog)
    for path in docs_paths():
        current = path.read_text(encoding="utf-8")
        updated = replace_generated(current, generated, path)
        if updated != current:
            path.write_text(updated, encoding="utf-8")
            print(f"updated {path.relative_to(REPO_ROOT)}")


NEAR_MISS = {
    "pull-requests": "Explain a pull-request concept without inspecting or changing my repository.",
    "planning": "Summarize this finished plan without creating a new plan or changing any files.",
    "projects": "Draft one generic status sentence without querying project sources.",
    "delivery": "Explain a delivery metric without checking live systems or preparing an update.",
    "quality": "Correct the grammar in this sentence without reviewing code or external evidence.",
    "utilities": "Explain what agent workflows are without invoking or changing one.",
}


def write_missing_evals(catalog: dict[str, Any]) -> None:
    for item in catalog["skills"]:
        eval_dir = PLUGIN_ROOT / item["evalPath"]
        eval_dir.mkdir(parents=True, exist_ok=True)
        positive = f"I need you to {item['description'][0].lower() + item['description'][1:]}"
        trigger_path = eval_dir / "trigger-evals.json"
        if not trigger_path.exists():
            trigger_path.write_text(
                json.dumps(
                    [
                        {"query": positive, "should_trigger": True},
                        {"query": NEAR_MISS[item["family"]], "should_trigger": False},
                    ],
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            print(f"created {trigger_path.relative_to(REPO_ROOT)}")

        task_path = eval_dir / "evals.json"
        if task_path.exists():
            continue
        raise ValueError(
            f"{task_path.relative_to(REPO_ROOT)} is missing; add an authored behavior fixture with "
            "skill-specific assertions and explicit expected outcomes; fixture generation creates triggers only"
        )


def check_catalog(catalog: Any) -> list[Problem]:
    problems: list[Problem] = []
    if not isinstance(catalog, dict):
        return [Problem("catalog-schema", "catalog root must be an object", CATALOG_PATH)]
    unknown = set(catalog) - CATALOG_KEYS
    missing = CATALOG_KEYS - set(catalog)
    if unknown or missing:
        problems.append(Problem("catalog-schema", f"root missing={sorted(missing)} unknown={sorted(unknown)}", CATALOG_PATH))
        return problems
    if catalog["schemaVersion"] != 2:
        problems.append(Problem("catalog-schema", "schemaVersion must be 2", CATALOG_PATH))
    if not isinstance(catalog["skills"], list) or not catalog["skills"]:
        problems.append(Problem("catalog-schema", "skills must be a non-empty array", CATALOG_PATH))
        return problems

    names: set[str] = set()
    descriptions: list[str] = []
    for index, item in enumerate(catalog["skills"]):
        label = f"skills[{index}]"
        if not isinstance(item, dict):
            problems.append(Problem("catalog-schema", f"{label} must be an object", CATALOG_PATH))
            continue
        unknown = set(item) - SKILL_KEYS
        missing = SKILL_KEYS - set(item)
        if unknown or missing:
            problems.append(Problem("catalog-schema", f"{label} missing={sorted(missing)} unknown={sorted(unknown)}", CATALOG_PATH))
            continue
        name = item["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            problems.append(Problem("catalog-schema", f"{label}.name is not kebab-case", CATALOG_PATH))
        elif name in names:
            problems.append(Problem("catalog-schema", f"duplicate skill name: {name}", CATALOG_PATH))
        names.add(name)
        if item["family"] not in FAMILIES:
            problems.append(Problem("catalog-schema", f"{name}.family is invalid", CATALOG_PATH))
        modes = item["modes"]
        if not isinstance(modes, list) or not modes:
            problems.append(
                Problem(
                    "catalog-schema",
                    f"{name}.modes must be a non-empty array",
                    CATALOG_PATH,
                )
            )
        if item["evalPath"] != f"evals/{name}":
            problems.append(Problem("catalog-schema", f"{name}.evalPath must be evals/{name}", CATALOG_PATH))
        if item["status"] not in {"stable", "preview"}:
            problems.append(Problem("catalog-schema", f"{name}.status must be stable or preview", CATALOG_PATH))
        description = item["description"]
        if not isinstance(description, str) or not description.strip():
            problems.append(Problem("description-budget", f"{name} has an empty description", CATALOG_PATH))
        else:
            descriptions.append(description)
            if len(description.encode("utf-8")) > 220:
                problems.append(Problem("description-budget", f"{name} description exceeds 220 bytes", CATALOG_PATH))

    if descriptions:
        total = sum(len(value.encode("utf-8")) for value in descriptions)
        if total > 5500:
            problems.append(Problem("description-budget", f"total descriptions use {total} bytes; maximum is 5500", CATALOG_PATH))
        average = total / len(descriptions)
        if average > 150:
            problems.append(Problem("description-budget", f"average description is {average:.1f} bytes; maximum is 150", CATALOG_PATH))
    return problems


def check_catalog_parity(
    skill_catalog: dict[str, Any],
    agent_catalog: dict[str, Any],
    *,
    plugin_root: Path = PLUGIN_ROOT,
) -> list[Problem]:
    """Keep the canonical authored catalogs and repository trees exact."""
    problems: list[Problem] = []
    expected_skill_names = {item["name"] for item in skill_catalog.get("skills", [])}
    actual_skill_names = {
        path.parent.name for path in (plugin_root / "skills").glob("*/SKILL.md")
    }
    if expected_skill_names != actual_skill_names:
        problems.append(
            Problem(
                "catalog-parity",
                "skill tree "
                f"missing={sorted(expected_skill_names - actual_skill_names)} "
                f"unlisted={sorted(actual_skill_names - expected_skill_names)}",
                plugin_root / "skills",
            )
        )

    expected_agent_names = {item["name"] for item in agent_catalog.get("agents", [])}
    actual_agent_names = {
        path.stem for path in (plugin_root / "agents").glob("*.md")
    }
    if expected_agent_names != actual_agent_names:
        problems.append(
            Problem(
                "catalog-parity",
                "agent tree "
                f"missing={sorted(expected_agent_names - actual_agent_names)} "
                f"unlisted={sorted(actual_agent_names - expected_agent_names)}",
                plugin_root / "agents",
            )
        )

    expected_eval_paths = {item["evalPath"] for item in skill_catalog.get("skills", [])}
    actual_eval_paths = {
        str(path.relative_to(plugin_root))
        for path in (plugin_root / "evals").iterdir()
        if path.is_dir()
        and path.name not in {"_runner", "agents"}
        and any(path.iterdir())
    }
    if expected_eval_paths != actual_eval_paths:
        problems.append(
            Problem(
                "catalog-parity",
                "skill eval tree "
                f"missing={sorted(expected_eval_paths - actual_eval_paths)} "
                f"unlisted={sorted(actual_eval_paths - expected_eval_paths)}",
                plugin_root / "evals",
            )
        )
    return problems


def check_skills(catalog: dict[str, Any]) -> list[Problem]:
    problems: list[Problem] = []
    expected = {item["name"] for item in catalog["skills"]}
    actual = {path.parent.name for path in (PLUGIN_ROOT / "skills").glob("*/SKILL.md")}
    if expected != actual:
        problems.append(Problem("catalog-drift", f"missing={sorted(expected - actual)} unlisted={sorted(actual - expected)}", PLUGIN_ROOT / "skills"))
    for name in sorted(expected & actual):
        path = PLUGIN_ROOT / "skills" / name / "SKILL.md"
        metadata, parse_errors = frontmatter(path)
        for error in parse_errors:
            problems.append(Problem("frontmatter", error, path))
        unknown = set(metadata) - PORTABLE_FRONTMATTER
        if unknown:
            problems.append(Problem("frontmatter", f"unsupported keys: {sorted(unknown)}", path))
        if metadata.get("name") != name:
            problems.append(Problem("frontmatter", f"name must equal directory name {name!r}", path))
        if not metadata.get("description"):
            problems.append(Problem("frontmatter", "description is required", path))
        if "agents/openai.yaml" in {str(p.relative_to(path.parent)) for p in path.parent.rglob("*") if p.is_file()}:
            meta_path = path.parent / "agents" / "openai.yaml"
            meta_text = meta_path.read_text(encoding="utf-8")
            if not re.search(r"(?m)^\s*display_name:\s*\S", meta_text) or not re.search(r"(?m)^\s*short_description:\s*\S", meta_text):
                problems.append(Problem("host-metadata", "openai.yaml must define display_name and short_description", meta_path))
    return problems


def check_skill_neutrality(catalog: dict[str, Any]) -> list[Problem]:
    """Keep canonical instructions neutral except explicit host-adapter utilities."""
    problems: list[Problem] = []
    for item in catalog["skills"]:
        name = item["name"]
        if name in HOST_ADAPTER_SKILLS:
            continue
        path = PLUGIN_ROOT / "skills" / name / "SKILL.md"
        if not path.is_file():
            continue
        match = HOST_SPECIFIC_TOKEN.search(path.read_text(encoding="utf-8"))
        if match:
            problems.append(Problem("portable-skill", f"host/model-specific token: {match.group(0)!r}", path))
    return problems


def case_kinds(data: dict[str, Any]) -> set[str]:
    return {case.get("kind", "behavior") for case in data.get("evals", []) if isinstance(case, dict)}


def external_mode(mode: dict[str, Any]) -> bool:
    return any(
        capability.split(".", 1)[0] in EXTERNAL_PREFIXES
        for capability in mode["requiredCapabilities"]
    )


def resolved_case_modes(
    case: dict[str, Any], modes: list[dict[str, Any]]
) -> set[str]:
    """Resolve explicit mode metadata, with compatibility for older fixtures."""
    mode_names = {mode["name"] for mode in modes}
    explicit = case.get("mode")
    if isinstance(explicit, str):
        return {explicit} if explicit in mode_names else set()
    if len(modes) == 1:
        return set(mode_names)

    identifier = str(case.get("id", "")).strip().casefold()
    identifier_tokens = set(re.split(r"[^a-z0-9]+", identifier))
    named = {
        name
        for name in mode_names
        if set(re.split(r"[^a-z0-9]+", name.casefold())) <= identifier_tokens
    }
    if named:
        return named

    kind = case.get("kind", "behavior")
    if kind == "approval-gate":
        gated = {
            mode["name"] for mode in modes if mode["mutation"] == "approval-gated"
        }
        if len(gated) == 1:
            return gated
    if kind == "capability-unavailable":
        external = {mode["name"] for mode in modes if external_mode(mode)}
        if len(external) == 1:
            return external
    if kind == "behavior":
        read_only = {mode["name"] for mode in modes if mode["mutation"] == "none"}
        if len(read_only) == 1:
            return read_only
    return set()


def check_mode_coverage(
    modes: list[dict[str, Any]],
    cases: list[Any],
    path: Path,
    *,
    subject: str,
) -> list[Problem]:
    problems: list[Problem] = []
    public_modes = [mode for mode in modes if mode["entrypoint"] == "public"]
    case_modes: list[tuple[dict[str, Any], set[str]]] = []
    valid_names = {mode["name"] for mode in public_modes}
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            continue
        explicit = case.get("mode")
        if explicit is not None and (
            not isinstance(explicit, str) or explicit not in valid_names
        ):
            problems.append(
                Problem(
                    "eval-schema",
                    f"eval case {index} mode must name a public {subject} mode",
                    path,
                )
            )
        case_modes.append((case, resolved_case_modes(case, public_modes)))

    for mode in public_modes:
        name = mode["name"]
        matching = [
            case for case, resolved in case_modes if name in resolved
        ]
        if not matching:
            problems.append(
                Problem(
                    "eval-coverage",
                    f"{subject} mode {name!r} requires an eval case",
                    path,
                )
            )
            continue
        if mode["mutation"] == "approval-gated" and not any(
            case.get("kind", "behavior") == "approval-gate" for case in matching
        ):
            problems.append(
                Problem(
                    "eval-coverage",
                    f"approval-gated {subject} mode {name!r} requires an approval-gate case",
                    path,
                )
            )
        if external_mode(mode) and not any(
            case.get("kind", "behavior") == "capability-unavailable"
            for case in matching
        ):
            problems.append(
                Problem(
                    "eval-coverage",
                    f"external {subject} mode {name!r} requires a capability-unavailable case",
                    path,
                )
            )
    return problems


def normalized_text(value: str) -> str:
    """Compare authored coverage by whitespace- and case-insensitive text."""
    return WHITESPACE.sub(" ", value).strip().casefold()


def check_evals(
    catalog: dict[str, Any], *, plugin_root: Path = PLUGIN_ROOT
) -> list[Problem]:
    problems: list[Problem] = []
    assertion_count = 0
    embedded = sorted((plugin_root / "skills").glob("*/evals/*.json"))
    if embedded:
        problems.append(
            Problem(
                "eval-drift",
                "skill-local fixtures duplicate the canonical root eval layout: "
                + ", ".join(str(path.relative_to(plugin_root)) for path in embedded),
                plugin_root / "skills",
            )
        )
    expected_paths = {item["evalPath"] for item in catalog["skills"]}
    actual_paths = {
        str(path.relative_to(plugin_root))
        for path in (plugin_root / "evals").iterdir()
        if path.is_dir()
        and path.name not in {"_runner", "agents"}
        and any(path.iterdir())
    }
    extra = actual_paths - expected_paths
    if extra:
        problems.append(Problem("eval-drift", f"unlisted eval directories: {sorted(extra)}", plugin_root / "evals"))
    for item in catalog["skills"]:
        name = item["name"]
        eval_dir = plugin_root / item["evalPath"]
        trigger_path = eval_dir / "trigger-evals.json"
        task_path = eval_dir / "evals.json"
        if not trigger_path.is_file() or not task_path.is_file():
            problems.append(Problem("eval-drift", "requires trigger-evals.json and evals.json", eval_dir))
            continue
        try:
            triggers = load_json(trigger_path)
            tasks = load_json(task_path)
        except (json.JSONDecodeError, OSError) as exc:
            problems.append(Problem("eval-schema", str(exc), eval_dir))
            continue
        if not isinstance(triggers, list) or not triggers:
            problems.append(Problem("eval-schema", "trigger fixture must be a non-empty array", trigger_path))
        else:
            trigger_pairs: set[tuple[str, bool]] = set()
            for index, case in enumerate(triggers):
                if not isinstance(case, dict) or not isinstance(case.get("query"), str) or not isinstance(case.get("should_trigger"), bool):
                    problems.append(Problem("eval-schema", f"trigger case {index} requires string query and boolean should_trigger", trigger_path))
                    continue
                query = normalized_text(case["query"])
                if not query:
                    problems.append(Problem("eval-schema", f"trigger case {index} query must not be blank", trigger_path))
                    continue
                pair = (query, case["should_trigger"])
                if pair in trigger_pairs:
                    problems.append(Problem("eval-quality", f"duplicate trigger case {index}", trigger_path))
                trigger_pairs.add(pair)
            booleans = {case.get("should_trigger") for case in triggers if isinstance(case, dict)}
            if True not in booleans or False not in booleans:
                problems.append(Problem("eval-coverage", "requires positive and near-miss negative triggers", trigger_path))
        if not isinstance(tasks, dict) or tasks.get("skill_name") != name or not isinstance(tasks.get("evals"), list):
            problems.append(Problem("eval-schema", f"skill_name must be {name!r} and evals must be an array", task_path))
            continue
        kinds = case_kinds(tasks)
        if "behavior" not in kinds:
            problems.append(Problem("eval-coverage", "requires a behavior case", task_path))
        problems.extend(
            check_mode_coverage(
                item["modes"],
                tasks["evals"],
                task_path,
                subject="skill",
            )
        )
        if name == "captain":
            required_scenarios = {
                "captain-ambiguity",
                "captain-no-match",
                "captain-cycle",
                "captain-mutation",
            }
            missing_scenarios = required_scenarios - kinds
            for scenario in sorted(missing_scenarios):
                problems.append(
                    Problem(
                        "eval-coverage",
                        f"Captain requires a {scenario} case",
                        task_path,
                    )
                )
            trace_formats = {
                case.get("trace")
                for case in tasks["evals"]
                if isinstance(case, dict)
            }
            for trace_format in ("compact", "expanded"):
                if trace_format not in trace_formats:
                    problems.append(
                        Problem(
                            "eval-coverage",
                            f"Captain requires a {trace_format} trace case",
                            task_path,
                        )
                    )
        case_ids: set[str] = set()
        assertion_texts: set[str] = set()
        for index, case in enumerate(tasks["evals"]):
            if not isinstance(case, dict):
                problems.append(Problem("eval-schema", f"eval case {index} must be an object", task_path))
                continue
            identifier = case.get("id")
            if not isinstance(identifier, (str, int)) or isinstance(identifier, bool) or not str(identifier).strip():
                problems.append(Problem("eval-schema", f"eval case {index} requires a non-empty string or integer id", task_path))
            else:
                normalized_id = str(identifier).strip().casefold()
                if normalized_id in case_ids:
                    problems.append(Problem("eval-quality", f"duplicate eval case id {identifier!r}", task_path))
                case_ids.add(normalized_id)
            kind = case.get("kind", "behavior")
            if not isinstance(kind, str) or not kind.strip():
                problems.append(Problem("eval-schema", f"eval case {index} kind must be a non-empty string when provided", task_path))
            for required in ("prompt", "expected_output"):
                if not isinstance(case.get(required), str) or not case[required].strip():
                    problems.append(Problem("eval-schema", f"eval case {index} requires non-empty {required}", task_path))
            assertions = case.get("assertions")
            if not isinstance(assertions, list) or not assertions:
                problems.append(Problem("eval-coverage", f"eval case {index} requires non-empty assertions", task_path))
                continue
            for assertion in assertions:
                text = assertion.get("text") if isinstance(assertion, dict) else None
                if not isinstance(text, str) or not text.strip():
                    problems.append(Problem("eval-schema", f"eval case {index} has an invalid assertion", task_path))
                    continue
                assertion_count += 1
                if TAUTOLOGICAL_ASSERTION.search(text):
                    problems.append(Problem("eval-quality", "assertions must test concrete behavior, not generic workflow compliance", task_path))
                normalized_assertion = normalized_text(text)
                if normalized_assertion in assertion_texts:
                    problems.append(Problem("eval-quality", f"duplicate assertion in eval case {identifier!r}", task_path))
                assertion_texts.add(normalized_assertion)
    if assertion_count < MIN_CONCRETE_ASSERTIONS:
        problems.append(Problem("eval-coverage", f"only {assertion_count} assertions; minimum is {MIN_CONCRETE_ASSERTIONS}", plugin_root / "evals"))
    return problems


def check_agent_evals(
    agent_catalog: dict[str, Any], *, plugin_root: Path = PLUGIN_ROOT
) -> list[Problem]:
    problems: list[Problem] = []
    eval_root = plugin_root / "evals" / "agents"
    expected = {agent["name"] for agent in agent_catalog.get("agents", [])}
    actual = {path.stem for path in eval_root.glob("*.json")}
    for extra in sorted(actual - expected):
        problems.append(
            Problem(
                "eval-drift",
                f"unlisted agent eval fixture {extra!r}",
                eval_root / f"{extra}.json",
            )
        )
    for agent in agent_catalog.get("agents", []):
        name = agent["name"]
        path = eval_root / f"{name}.json"
        if not path.is_file():
            problems.append(
                Problem("eval-drift", "requires an agent eval fixture", path)
            )
            continue
        try:
            data = load_json(path)
        except (json.JSONDecodeError, OSError) as exc:
            problems.append(Problem("eval-schema", str(exc), path))
            continue
        cases = data.get("evals") if isinstance(data, dict) else None
        if (
            not isinstance(data, dict)
            or data.get("agent_name") != name
            or not isinstance(cases, list)
        ):
            problems.append(
                Problem(
                    "eval-schema",
                    f"agent_name must be {name!r} and evals must be an array",
                    path,
                )
            )
            continue
        modes = agent["modes"]
        internal_modes = [
            {**mode, "entrypoint": "public"}
            for mode in modes
        ]
        problems.extend(
            check_mode_coverage(
                internal_modes,
                cases,
                path,
                subject="agent",
            )
        )
        kinds = case_kinds(data)
        if "read-only" not in kinds:
            problems.append(
                Problem(
                    "eval-coverage",
                    "agent requires a read-only case",
                    path,
                )
            )
    return problems


def check_docs(catalog: dict[str, Any]) -> list[Problem]:
    problems: list[Problem] = []
    generated = render_catalog(catalog)
    for path in docs_paths():
        if not path.is_file():
            problems.append(Problem("generated-docs", "missing generated-document target", path))
            continue
        text = path.read_text(encoding="utf-8")
        try:
            current = replace_generated(text, generated, path)
        except ValueError as exc:
            problems.append(Problem("generated-docs", str(exc), path))
            continue
        if current != text:
            problems.append(Problem("generated-docs", "generated catalog block is stale; run docs --write", path))
        block = text[text.index(BEGIN):text.index(END) + len(END)]
        match = HOST_SPECIFIC_TOKEN.search(block)
        if match:
            problems.append(Problem("portable-docs", f"host/model/tool-specific token: {match.group(0)!r}", path))
    return problems


def check_stale_names() -> list[Problem]:
    problems: list[Problem] = []
    roots = [
        PLUGIN_ROOT / "agents",
        PLUGIN_ROOT / "skills",
        PLUGIN_ROOT / "references",
        PLUGIN_ROOT / "evals",
        PLUGIN_ROOT / "skill-catalog.json",
        PLUGIN_ROOT / "agent-catalog.json",
        PLUGIN_ROOT / "routing-index.json",
        PLUGIN_ROOT / "routing-graph.mmd",
        PLUGIN_ROOT / "README.md",
        REPO_ROOT / "README.md",
        REPO_ROOT / "AGENTS.md",
    ]
    paths: list[Path] = []
    for root in roots:
        if root.is_file():
            paths.append(root)
        elif root.exists():
            paths.extend(path for path in root.rglob("*") if path.is_file() and path.suffix in {".md", ".json", ".py"})
    for path in paths:
        if path.name == "3.0.0.md":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for stale, pattern in STALE_PATTERNS.items():
            if pattern.search(text):
                problems.append(Problem("stale-name", f"contains retired name {stale!r}", path))
    return problems


def check_structure() -> list[Problem]:
    problems: list[Problem] = []
    if (PLUGIN_ROOT / "commands").exists() and any((PLUGIN_ROOT / "commands").iterdir()):
        problems.append(Problem("removed-surface", "commands/ must not exist", PLUGIN_ROOT / "commands"))
    if (PLUGIN_ROOT / "hooks").exists() and any((PLUGIN_ROOT / "hooks").iterdir()):
        problems.append(Problem("removed-surface", "hooks/ must not exist", PLUGIN_ROOT / "hooks"))
    return problems


def check_versions(
    version: str, manifest_paths: tuple[Path, ...] = MANIFEST_PATHS
) -> list[Problem]:
    problems: list[Problem] = []
    for path in manifest_paths:
        try:
            data = load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(Problem("version-drift", str(exc), path))
            continue
        found = data.get("version")
        if found != version:
            problems.append(
                Problem(
                    "version-drift",
                    f"generated manifest has {found!r}; VERSION requires {version!r}; "
                    "run version --write",
                    path,
                )
            )
    return problems


def write_version_projections(
    version: str, manifest_paths: tuple[Path, ...] = MANIFEST_PATHS
) -> None:
    for path in manifest_paths:
        data = load_json(path)
        if not isinstance(data.get("version"), str):
            raise ValueError(f"{path}: top-level version string is required")
        content = path.read_text(encoding="utf-8")
        updated, count = re.subn(
            r'^(\s*"version"\s*:\s*)"[^"]*"',
            rf'\g<1>"{version}"',
            content,
            count=1,
            flags=re.MULTILINE,
        )
        if count != 1:
            raise ValueError(f"{path}: could not locate one top-level version field")
        _atomic_write(path, updated)


def run_checks() -> list[Problem]:
    try:
        catalog = load_json(CATALOG_PATH)
        agent_catalog = load_json(AGENT_CATALOG_PATH)
        vocabulary = load_vocabulary(ROUTING_VOCABULARY_PATH)
        version = load_version()
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [Problem("catalog-schema", str(exc), CATALOG_PATH)]
    problems = check_catalog(catalog)
    if problems:
        return problems
    problems.extend(
        check_catalog_parity(catalog, agent_catalog)
    )
    problems.extend(
        check_routing_artifacts(catalog, agent_catalog, vocabulary, version)
    )
    problems.extend(check_skills(catalog))
    problems.extend(check_skill_neutrality(catalog))
    problems.extend(check_evals(catalog))
    problems.extend(check_agent_evals(agent_catalog))
    problems.extend(check_docs(catalog))
    problems.extend(check_stale_names())
    problems.extend(check_structure())
    problems.extend(check_versions(version))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check", help="Run static catalog, skill, eval, docs, and version checks")
    docs = subparsers.add_parser("docs", help="Maintain generated skill tables")
    docs.add_argument("--write", action="store_true", help="Rewrite marked catalog blocks")
    evals = subparsers.add_parser("evals", help="Bootstrap missing per-skill eval fixtures")
    evals.add_argument("--write-missing", action="store_true", help="Create only missing fixture files")
    routing = subparsers.add_parser(
        "routing", help="Validate or generate routing discovery artifacts"
    )
    routing.add_argument(
        "--write", action="store_true", help="Atomically rewrite both routing artifacts"
    )
    routing.add_argument(
        "--skill-catalog", type=Path, default=CATALOG_PATH, help=argparse.SUPPRESS
    )
    routing.add_argument(
        "--agent-catalog",
        type=Path,
        default=AGENT_CATALOG_PATH,
        help=argparse.SUPPRESS,
    )
    routing.add_argument(
        "--vocabulary",
        type=Path,
        default=ROUTING_VOCABULARY_PATH,
        help=argparse.SUPPRESS,
    )
    routing.add_argument(
        "--index", type=Path, default=ROUTING_INDEX_PATH, help=argparse.SUPPRESS
    )
    routing.add_argument(
        "--graph", type=Path, default=ROUTING_GRAPH_PATH, help=argparse.SUPPRESS
    )
    routing.add_argument(
        "--version-file", type=Path, default=VERSION_PATH, help=argparse.SUPPRESS
    )
    version_command = subparsers.add_parser(
        "version", help="Check or regenerate host version projections"
    )
    version_command.add_argument(
        "--write",
        action="store_true",
        help="Copy VERSION into host manifests and regenerate versioned routing artifacts",
    )
    args = parser.parse_args()

    if args.command == "routing":
        try:
            skill_catalog = load_json(args.skill_catalog)
            agent_catalog = load_json(args.agent_catalog)
            vocabulary = load_vocabulary(args.vocabulary)
            version = load_version(args.version_file)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"[routing-catalog] {exc}", file=sys.stderr)
            return 1
        if args.write:
            problems = write_routing_artifacts(
                skill_catalog,
                agent_catalog,
                vocabulary,
                version,
                index_path=args.index,
                graph_path=args.graph,
            )
        else:
            problems = check_routing_artifacts(
                skill_catalog,
                agent_catalog,
                vocabulary,
                version,
                index_path=args.index,
                graph_path=args.graph,
            )
    elif args.command == "version":
        try:
            version = load_version()
            skill_catalog = load_json(CATALOG_PATH)
            agent_catalog = load_json(AGENT_CATALOG_PATH)
            vocabulary = load_vocabulary(ROUTING_VOCABULARY_PATH)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"[version] {exc}", file=sys.stderr)
            return 1
        if args.write:
            try:
                write_version_projections(version)
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                print(f"[version] {exc}", file=sys.stderr)
                return 1
            problems = write_routing_artifacts(
                skill_catalog,
                agent_catalog,
                vocabulary,
                version,
            )
        else:
            problems = check_versions(version)
            problems.extend(
                check_routing_artifacts(
                    skill_catalog,
                    agent_catalog,
                    vocabulary,
                    version,
                )
            )
    elif args.command in {"docs", "evals"}:
        catalog = load_json(CATALOG_PATH)
        catalog_problems = check_catalog(catalog)
        if catalog_problems:
            for problem in catalog_problems:
                print(problem.display(), file=sys.stderr)
            return 1
        if args.command == "evals":
            if not args.write_missing:
                parser.error("evals requires --write-missing")
            write_missing_evals(catalog)
            return 0
        if args.write:
            write_docs(catalog)
            return 0
        problems = check_docs(catalog)
    else:
        problems = run_checks()

    if problems:
        for problem in problems:
            print(problem.display(), file=sys.stderr)
        print(f"FAIL: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    print("OK: plugin maintenance checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
