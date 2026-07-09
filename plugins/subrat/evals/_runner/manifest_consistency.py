#!/usr/bin/env python3
"""Cross-cutting manifest-consistency check for the subrat plugin.

Standalone, stdlib-only, safe to re-run at any point (e.g. after each phase
of a larger migration) to catch drift between artifacts:

  (a) No two artifacts under commands/, skills/*/SKILL.md, agents/ share the
      same "name" (e.g. a skill and a command both named "pr-status").
  (b) Every agent name mentioned in routing/dispatch prose inside a command
      or skill (e.g. "dispatch the `ci-check` agent") corresponds to a real
      agents/<name>.md file on disk.

Usage:
    python3 manifest_consistency.py [--plugin-root PATH] [--json]

Exit code is 0 when clean, 1 when any violation is found (CI-friendly).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

FRONTMATTER_NAME_RE = re.compile(r"^name:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", re.MULTILINE)

# Patterns that indicate "this prose is naming an agent to dispatch/invoke".
# Matches things like:
#   Dispatch the `engg-manager` agent
#   Dispatches the `ci-check` agent
#   ## Dispatch the engg-manager Agent
#   invoke the `project-snapshot` agent
#   route to the android-staff agent
DISPATCH_VERBS = r"(?:[Dd]ispatch(?:es|ing)?|[Ii]nvoke[sd]?|[Rr]out(?:e|es|ing) to|[Dd]elegat(?:e|es|ing) to|[Ss]pawn(?:s|ing)?|[Ll]aunch(?:es|ing)?|[Cc]all(?:s|ing)?)"
AGENT_NAME = r"`?([a-zA-Z][a-zA-Z0-9_-]*)`?"
DISPATCH_AGENT_RE = re.compile(
    rf"{DISPATCH_VERBS}\s+(?:the\s+|one\s+|a\s+)*{AGENT_NAME}\s+[Aa]gent\b"
)
# Also catch bare `` `name` `` immediately followed by "agent" without a verb,
# e.g. "the `ci-check` agent with $ARGUMENTS".
BACKTICK_AGENT_RE = re.compile(r"`([a-zA-Z][a-zA-Z0-9_-]*)`\s+[Aa]gent\b")

# Names that are too generic to be real agent references (avoid false
# positives from prose like "route to exactly one specialist agent").
IGNORE_NAMES = {"the", "a", "an", "one", "specialist", "sub", "this", "that", "each"}


@dataclass
class Artifact:
    kind: str  # "command" | "skill" | "agent"
    name: str
    path: Path


@dataclass
class Violation:
    check: str
    message: str
    paths: list[str] = field(default_factory=list)


def extract_frontmatter_name(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    frontmatter = text[3:end]
    m = FRONTMATTER_NAME_RE.search(frontmatter)
    return m.group(1).strip() if m else None


def collect_artifacts(plugin_root: Path) -> list[Artifact]:
    artifacts: list[Artifact] = []

    commands_dir = plugin_root / "commands"
    if commands_dir.is_dir():
        for f in sorted(commands_dir.glob("*.md")):
            name = extract_frontmatter_name(f) or f.stem
            artifacts.append(Artifact("command", name, f))

    skills_dir = plugin_root / "skills"
    if skills_dir.is_dir():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            name = extract_frontmatter_name(skill_md) or skill_md.parent.name
            artifacts.append(Artifact("skill", name, skill_md))

    agents_dir = plugin_root / "agents"
    if agents_dir.is_dir():
        for f in sorted(agents_dir.glob("*.md")):
            name = extract_frontmatter_name(f) or f.stem
            artifacts.append(Artifact("agent", name, f))

    return artifacts


def check_name_collisions(artifacts: list[Artifact], plugin_root: Path) -> list[Violation]:
    by_name: dict[str, list[Artifact]] = {}
    for a in artifacts:
        by_name.setdefault(a.name, []).append(a)

    violations = []
    for name, group in sorted(by_name.items()):
        kinds = {a.kind for a in group}
        if len(group) <= 1:
            continue
        # A command dispatching a same-named agent (thin-wrapper pattern) is
        # intentional in this codebase and not a collision. Anything else
        # sharing a name (in particular any "skill" involved) is a real risk
        # of ambiguous triggering and IS flagged.
        if kinds == {"command", "agent"} and len(group) == 2:
            continue
        if len(group) > 1:
            violations.append(
                Violation(
                    check="name-collision",
                    message=(
                        f"name '{name}' is used by {len(group)} artifacts "
                        f"({', '.join(a.kind for a in group)}) — names must be unique "
                        f"across commands/, skills/*/SKILL.md, and agents/"
                    ),
                    paths=[str(a.path.relative_to(plugin_root)) for a in group],
                )
            )
    return violations


def find_referenced_agent_names(artifacts: list[Artifact]) -> dict[str, list[Path]]:
    """Scan command + skill prose for agent names mentioned in dispatch language."""
    referenced: dict[str, list[Path]] = {}
    for a in artifacts:
        if a.kind not in ("command", "skill"):
            continue
        text = a.path.read_text(encoding="utf-8", errors="replace")
        names = set(DISPATCH_AGENT_RE.findall(text)) | set(BACKTICK_AGENT_RE.findall(text))
        for name in names:
            if name.lower() in IGNORE_NAMES:
                continue
            # Real agent names in this codebase are always hyphenated
            # (e.g. "ci-check", "engg-manager"). Requiring a hyphen/underscore
            # filters out generic prose false-positives like "a fresh agent"
            # or "one specialist agent".
            if "-" not in name and "_" not in name:
                continue
            referenced.setdefault(name, []).append(a.path)
    return referenced


def check_dangling_agent_references(
    artifacts: list[Artifact], plugin_root: Path
) -> list[Violation]:
    agent_names = {a.name for a in artifacts if a.kind == "agent"}
    referenced = find_referenced_agent_names(artifacts)

    violations = []
    for name, referencing_paths in sorted(referenced.items()):
        if name not in agent_names:
            violations.append(
                Violation(
                    check="dangling-agent-reference",
                    message=(
                        f"'{name}' is referenced as an agent to dispatch/invoke, but "
                        f"agents/{name}.md does not exist"
                    ),
                    paths=sorted({str(p.relative_to(plugin_root)) for p in referencing_paths}),
                )
            )
    return violations


def run(plugin_root: Path) -> list[Violation]:
    artifacts = collect_artifacts(plugin_root)
    violations = []
    violations.extend(check_name_collisions(artifacts, plugin_root))
    violations.extend(check_dangling_agent_references(artifacts, plugin_root))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plugin-root",
        default=str(Path(__file__).resolve().parents[2]),
        help="Path to the plugin root (default: plugins/subrat, inferred from this file's location)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    args = parser.parse_args()

    plugin_root = Path(args.plugin_root).resolve()
    violations = run(plugin_root)

    if args.json:
        print(json.dumps(
            {
                "plugin_root": str(plugin_root),
                "passed": len(violations) == 0,
                "violations": [
                    {"check": v.check, "message": v.message, "paths": v.paths}
                    for v in violations
                ],
            },
            indent=2,
        ))
    else:
        if not violations:
            print(f"OK: no manifest-consistency violations found under {plugin_root}")
        else:
            print(f"FAIL: {len(violations)} manifest-consistency violation(s) under {plugin_root}\n")
            for v in violations:
                print(f"[{v.check}] {v.message}")
                for p in v.paths:
                    print(f"    - {p}")
                print()

    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
