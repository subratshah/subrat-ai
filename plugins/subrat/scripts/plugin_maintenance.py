#!/usr/bin/env python3
"""Validate and maintain the filesystem-discovered Subrat skill tree."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PLUGIN_ROOT.parents[1]
VERSION_PATH = PLUGIN_ROOT / "VERSION"
MANIFEST_PATHS = (
    PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
    PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
    PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
    PLUGIN_ROOT / ".plugin" / "plugin.json",
)
BEGIN = "<!-- BEGIN GENERATED:SKILL-CATALOG -->"
END = "<!-- END GENERATED:SKILL-CATALOG -->"
FAMILIES = {
    "pull-requests": {"pr-"},
    "planning": {"plan-"},
    "projects": {"project-"},
    "delivery": {"daily-", "dd-"},
    "quality": {"analytics-", "design-", "fact-", "second-", "test-"},
    "utilities": {"btw", "captain", "fleet", "help", "parallel-", "plugin-", "setup", "treehouse", "ship"},
}
FAMILY_TITLES = {
    "pull-requests": "Pull requests", "planning": "Planning", "projects": "Projects",
    "delivery": "Delivery", "quality": "Quality", "utilities": "Utilities",
}
class Problem:
    def __init__(self, check: str, message: str, path: Path | None = None):
        self.check, self.message, self.path = check, message, path

    def __repr__(self) -> str:
        location = f"{self.path.relative_to(REPO_ROOT)}: " if self.path else ""
        return f"[{self.check}] {location}{self.message}"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_version(path: Path = VERSION_PATH) -> str:
    version = path.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"{path}: version must be SemVer X.Y.Z")
    return version


def skill_paths(plugin_root: Path = PLUGIN_ROOT) -> list[Path]:
    return sorted((plugin_root / "skills").glob("*/SKILL.md"))


def frontmatter(path: Path) -> tuple[dict[str, object], list[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        return {}, ["missing opening delimiter"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return {}, ["missing closing delimiter"]
    values: dict[str, object] = {}
    errors = []
    for line in lines[1:end]:
        match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):\s*(.*)", line)
        if not match:
            errors.append(f"cannot parse frontmatter line: {line}")
        else:
            key, value = match.group(1), match.group(2).strip()
            if key == "metadata" and value:
                try:
                    parsed = json.loads(value)
                except json.JSONDecodeError:
                    errors.append("metadata must be an inline JSON object")
                else:
                    if not isinstance(parsed, dict):
                        errors.append("metadata must be a mapping")
                    else:
                        values[key] = parsed
            else:
                values[key] = value.strip('"\'')
    return values, errors


def family(name: str) -> str:
    for group, prefixes in FAMILIES.items():
        if any(name == prefix or (prefix.endswith("-") and name.startswith(prefix)) for prefix in prefixes):
            return group
    return "utilities"


def skill_records(plugin_root: Path = PLUGIN_ROOT) -> list[dict[str, str]]:
    records = []
    for path in skill_paths(plugin_root):
        metadata, _ = frontmatter(path)
        records.append({"name": path.parent.name, "description": metadata.get("description", "")})
    return records


def render_catalog(records: list[dict[str, str]]) -> str:
    lines = [BEGIN, "", "_Generated from `skills/*/SKILL.md`; run `plugin_maintenance.py docs --write` after changing a skill._"]
    for group, title in FAMILY_TITLES.items():
        entries = [r for r in records if family(r["name"]) == group]
        if not entries:
            continue
        lines += ["", f"### {title}", "", "| Skill | Purpose |", "|---|---|"]
        lines += [f"| `{r['name']}` | {r['description']} |" for r in entries]
    return "\n".join(lines + ["", END])


def replace_generated(text: str, generated: str, path: Path) -> str:
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError(f"{path} must contain exactly one generated catalog marker pair")
    start, finish = text.index(BEGIN), text.index(END) + len(END)
    return text[:start] + generated + text[finish:]


def docs_paths() -> tuple[Path, ...]:
    return (PLUGIN_ROOT / "README.md",)


def check_skills(plugin_root: Path = PLUGIN_ROOT) -> list[Problem]:
    problems = []
    for path in skill_paths(plugin_root):
        metadata, errors = frontmatter(path)
        for error in errors:
            problems.append(Problem("frontmatter", error, path))
        if set(metadata) - {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}:
            problems.append(Problem("frontmatter", "unsupported keys present", path))
        name = metadata.get("name")
        description = metadata.get("description")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
            problems.append(Problem("frontmatter", "name must be lowercase hyphenated text no longer than 64 characters", path))
        elif name != path.parent.name:
            problems.append(Problem("frontmatter", "name must equal directory name", path))
        if not isinstance(description, str) or not 1 <= len(description) <= 1024:
            problems.append(Problem("frontmatter", "description must be 1-1024 characters", path))
        if "metadata" in metadata and not isinstance(metadata["metadata"], dict):
            problems.append(Problem("frontmatter", "metadata must be a mapping", path))
    return problems


def check_references(plugin_root: Path = PLUGIN_ROOT) -> list[Problem]:
    problems = []
    pattern = re.compile(r"\]\(([^)#]+)(?:#[^)]+)?\)")
    for path in [*skill_paths(plugin_root), *((plugin_root / "references").glob("*.md")), *((plugin_root / "skills").glob("*/references/**/*.md"))]:
        for target in pattern.findall(path.read_text(encoding="utf-8")):
            if "://" in target or target.startswith("mailto:") or target.startswith(".agents/"):
                continue
            if not (path.parent / target).exists():
                problems.append(Problem("reference-link", f"missing reference {target}", path))
    return problems


def check_docs(records: list[dict[str, str]]) -> list[Problem]:
    problems = []
    generated = render_catalog(records)
    for path in docs_paths():
        try:
            text = path.read_text(encoding="utf-8")
            if replace_generated(text, generated, path) != text:
                problems.append(Problem("generated-docs", "skill discovery block is stale", path))
        except (OSError, ValueError) as exc:
            problems.append(Problem("generated-docs", str(exc), path))
    return problems


def check_evals(plugin_root: Path = PLUGIN_ROOT) -> list[Problem]:
    expected = {path.parent.name for path in skill_paths(plugin_root)}
    actual = {path.name for path in (plugin_root / "evals").iterdir() if path.is_dir() and path.name != "_runner"}
    return [Problem("eval-drift", f"missing={sorted(expected - actual)} extra={sorted(actual - expected)}", plugin_root / "evals")] if expected != actual else []


def check_structure(plugin_root: Path = PLUGIN_ROOT) -> list[Problem]:
    retired = ("agents", "agent-catalog.json", "skill-catalog.json", "routing-index.json", "routing-vocabulary.json")
    return [Problem("retired-surface", f"{name} must be absent", plugin_root / name) for name in retired if (plugin_root / name).exists()]


def check_versions(version: str) -> list[Problem]:
    problems = []
    for path in MANIFEST_PATHS:
        try:
            if load_json(path).get("version") != version:
                problems.append(Problem("version-drift", f"manifest must use {version}", path))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(Problem("version-drift", str(exc), path))
    return problems


def run_checks() -> list[Problem]:
    try:
        version = load_version()
    except (OSError, ValueError) as exc:
        return [Problem("version", str(exc), VERSION_PATH)]
    records = skill_records()
    return check_skills() + check_references() + check_docs(records) + check_evals() + check_structure() + check_versions(version)


def write_docs() -> None:
    generated = render_catalog(skill_records())
    for path in docs_paths():
        current = path.read_text(encoding="utf-8")
        updated = replace_generated(current, generated, path)
        if updated != current:
            path.write_text(updated, encoding="utf-8")
            print(f"updated {path.relative_to(REPO_ROOT)}")


def write_versions(version: str) -> None:
    for path in MANIFEST_PATHS:
        data = load_json(path)
        data["version"] = version
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("check", "docs", "version", "sync"))
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.command in {"docs", "sync"} and args.write:
        write_docs()
    if args.command in {"version", "sync"} and args.write:
        write_versions(load_version())
    if args.command == "check" or not args.write:
        problems = run_checks()
        for problem in problems:
            print(problem, file=sys.stderr)
        return int(bool(problems))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
