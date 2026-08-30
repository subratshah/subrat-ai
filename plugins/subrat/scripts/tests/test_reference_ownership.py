from __future__ import annotations

import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


class ReferenceOwnershipTests(unittest.TestCase):

    def test_routing_contract_owns_the_compact_route(self) -> None:
        documents = {
            relative: read(relative)
            for relative in (
                "references/routing-contract.md",
                "skills/captain/SKILL.md",
                "skills/help/SKILL.md",
                "README.md",
            )
        }
        owners = {
            relative for relative, content in documents.items() if "Route: <selected" in content
        }
        self.assertEqual(owners, {"references/routing-contract.md"})

    def test_skill_authoring_defers_to_repository_guardrails(self) -> None:
        authoring = read("references/skill-authoring.md")
        self.assertIn("AGENTS.md", authoring)
        self.assertIn("host hooks", authoring)
        self.assertIn("override skill defaults", authoring)

    def test_result_contract_owns_all_canonical_result_labels(self) -> None:
        result_contract = read("references/result-contract.md")
        for label in (
            "✅ Completed",
            "⚠️ Partial",
            "⛔ Blocked",
            "⏸ Approval required",
        ):
            with self.subTest(label=label):
                self.assertIn(label, result_contract)
                self.assertNotIn(label, read("skills/captain/SKILL.md"))
                self.assertNotIn(label, read("README.md"))
                self.assertNotIn(label, read("skills/help/SKILL.md"))


if __name__ == "__main__":
    unittest.main()
