import json
import sys
import unittest
import tempfile
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import plugin_maintenance as maintenance


class ModelFirstTests(unittest.TestCase):
    def test_every_skill_uses_agent_skills_frontmatter(self):
        problems = maintenance.check_skills()
        self.assertEqual([], problems)

    def test_standard_optional_frontmatter_is_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills" / "example-skill"
            root.mkdir(parents=True)
            (root / "SKILL.md").write_text(
                "---\n"
                "name: example-skill\n"
                "description: A portable example skill.\n"
                "license: MIT\n"
                "compatibility: Requires git.\n"
                "metadata: {\"owner\": \"subrat\"}\n"
                "allowed-tools: Read\n"
                "---\n\n# Example\n"
            )
            self.assertEqual([], maintenance.check_skills(root.parent.parent))

    def test_discovery_matches_generated_docs(self):
        self.assertEqual([], maintenance.check_docs(maintenance.skill_records()))

    def test_lenses_are_skill_local_and_old_control_plane_is_gone(self):
        self.assertTrue((ROOT / "skills/pr-review/references/lenses").is_dir())
        self.assertFalse((ROOT / "skills/design-review/references/design-staff.md").exists())
        self.assertFalse((ROOT / "agents").exists())
        for name in ("agent-catalog.json", "skill-catalog.json", "routing-index.json"):
            self.assertFalse((ROOT / name).exists())

    def test_manifests_share_version(self):
        version = (ROOT / "VERSION").read_text().strip()
        for path in maintenance.MANIFEST_PATHS:
            self.assertEqual(version, json.loads(path.read_text())["version"])


if __name__ == "__main__":
    unittest.main()
