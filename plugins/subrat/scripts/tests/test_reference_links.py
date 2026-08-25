"""Structural checks for Markdown references embedded in skills and agents."""

from __future__ import annotations

import re
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SKILLS_ROOT = PLUGIN_ROOT / "skills"
AGENTS_ROOT = PLUGIN_ROOT / "agents"
BACKTICKED_MARKDOWN = re.compile(r"`([^`\n]+\.md(?:#[^`\s]*)?)`")
TEMPLATE_MARKERS = frozenset("*<>")
EXTERNAL_PREFIXES = (
    "/",
    "~",
    ".agents/",
    ".claude/",
    "http://",
    "https://",
    "file://",
)
EXTERNAL_BASENAMES = {"AGENTS.md", "AGENTS.override.md"}


def referenced_markdown(source_path: Path) -> list[tuple[int, str]]:
    """Return repository-relative Markdown paths with their source line."""
    references: list[tuple[int, str]] = []
    for line_number, line in enumerate(
        source_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        for match in BACKTICKED_MARKDOWN.finditer(line):
            raw_path = match.group(1).split("#", maxsplit=1)[0]
            if raw_path in EXTERNAL_BASENAMES:
                continue
            prefix = line[: match.start()].lower()
            if prefix.rstrip().endswith(("do not add", "non-required", "not required:")):
                continue
            if raw_path.startswith(EXTERNAL_PREFIXES):
                continue
            if any(marker in raw_path for marker in TEMPLATE_MARKERS):
                continue
            if "/" not in raw_path:
                continue
            references.append((line_number, raw_path))
    return references


class ReferenceLinkTests(unittest.TestCase):
    def test_review_contract_uses_shared_runtime_paths(self) -> None:
        review_contract = (PLUGIN_ROOT / "references" / "review-contract.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(".agents/plans/pr-review-", review_contract)
        self.assertIn("Co-reviewed by: <verified model label>", review_contract)
        self.assertNotIn("~/.claude/plans", review_contract)
        self.assertNotIn("Co-reviewed by [Claude Code]", review_contract)

    def test_initiative_contract_uses_dated_reuse_aware_directories(self) -> None:
        artifacts = (PLUGIN_ROOT / "references" / "agent-artifacts.md").read_text(
            encoding="utf-8"
        )
        tracker = (SKILLS_ROOT / "project-tracker" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(".agents/MM-DD_<initiative>/", artifacts)
        self.assertIn(".agents/.tmp/MM-DD_<initiative>/", artifacts)
        self.assertIn("exact normalized initiative slug", artifacts)
        self.assertIn("never merge separate initiatives automatically", artifacts)
        self.assertIn(".agents/MM-DD_<slug>/", tracker)

    def test_backticked_prohibited_and_non_required_paths_are_not_references(self) -> None:
        source = PLUGIN_ROOT / "skills" / "agent-init" / "SKILL.md"
        self.assertNotIn((15, ".codex/AGENTS.md"), referenced_markdown(source))

    def test_backticked_markdown_references_resolve(self) -> None:
        failures: list[str] = []
        source_paths = sorted(SKILLS_ROOT.glob("*/SKILL.md")) + sorted(
            AGENTS_ROOT.glob("*.md")
        )
        self.assertTrue(source_paths, "expected skills and agents")

        for source_path in source_paths:
            for line_number, raw_path in referenced_markdown(source_path):
                target = (source_path.parent / raw_path).resolve()
                try:
                    target.relative_to(PLUGIN_ROOT)
                except ValueError:
                    failures.append(
                        f"{source_path.relative_to(PLUGIN_ROOT)}:{line_number}: "
                        f"{raw_path} escapes the plugin root"
                    )
                    continue
                if not target.is_file():
                    failures.append(
                        f"{source_path.relative_to(PLUGIN_ROOT)}:{line_number}: "
                        f"{raw_path} does not resolve to a file"
                    )

        self.assertEqual([], failures, "\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
