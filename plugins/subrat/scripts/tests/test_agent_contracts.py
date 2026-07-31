import json
from pathlib import Path
import re
import unittest


PLUGIN_ROOT = Path(__file__).parents[2]
AGENTS_ROOT = PLUGIN_ROOT / "agents"
CATALOG = PLUGIN_ROOT / "agent-catalog.json"
MODE_BULLET = re.compile(r"^- `([^`]+)`", re.MULTILINE)


class AgentContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))

    def test_every_profile_has_exactly_one_catalog_entry(self):
        profile_names = {path.stem for path in AGENTS_ROOT.glob("*.md")}
        catalog_names = [agent["name"] for agent in self.catalog["agents"]]
        self.assertEqual(len(catalog_names), len(set(catalog_names)))
        self.assertEqual(profile_names, set(catalog_names))

    def test_profiles_reference_contract_and_declare_exact_catalog_modes(self):
        for agent in self.catalog["agents"]:
            text = (AGENTS_ROOT / f"{agent['name']}.md").read_text(encoding="utf-8").lower()
            with self.subTest(agent=agent["name"]):
                self.assertIn("references/agent-contract.md", text)
                modes_section = text.split("## modes", 1)[1].split("\n## ", 1)[0]
                declared = set(MODE_BULLET.findall(modes_section))
                expected = {mode["name"] for mode in agent["modes"]}
                self.assertEqual(declared, expected)

    def test_shared_contract_owns_worker_boundaries(self):
        boundary_terms = (
            "never mutates",
            "never requests or collects approval",
            "never notifies",
            "never performs final",
            "never dispatches secondary",
            "findings explain impact",
            "missing context is recorded",
        )
        text = (PLUGIN_ROOT / "references" / "agent-contract.md").read_text(encoding="utf-8").lower()
        for term in boundary_terms:
            self.assertIn(term, text)

    def test_profiles_do_not_restate_shared_worker_boilerplate(self):
        repeated = (
            "never request or collect approval",
            "never dispatch secondary workers",
            "place its worker candidate packet",
        )
        for path in AGENTS_ROOT.glob("*.md"):
            text = path.read_text(encoding="utf-8").lower()
            with self.subTest(agent=path.stem):
                for phrase in repeated:
                    self.assertNotIn(phrase, text)

    def test_design_review_selects_profile_and_honest_fallback(self):
        text = (PLUGIN_ROOT / "skills" / "design-review" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`design-staff:design-review`", text)
        self.assertIn("direct-profile fallback", text)
        self.assertIn("do not claim that `design-staff` ran", text)


if __name__ == "__main__":
    unittest.main()
