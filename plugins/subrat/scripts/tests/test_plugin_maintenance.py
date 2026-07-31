from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from plugin_maintenance import (
    AGENT_CATALOG_PATH,
    CATALOG_PATH,
    PLUGIN_ROOT,
    Problem,
    check_catalog_parity,
    check_skill_neutrality,
    load_json,
    run_checks,
)


class RepositoryCatalogParityTests(unittest.TestCase):
    def test_real_catalogs_are_canonical_and_match_repository_tree(self) -> None:
        skills = load_json(CATALOG_PATH)
        agents = load_json(AGENT_CATALOG_PATH)

        self.assertEqual(check_catalog_parity(skills, agents), [])

    def test_catalogs_have_no_byte_identical_expected_copies(self) -> None:
        fixture_root = PLUGIN_ROOT / "scripts" / "tests" / "fixtures"
        self.assertFalse((fixture_root / "expected-skill-modes.json").exists())
        self.assertFalse((fixture_root / "expected-agent-modes.json").exists())

    def test_agent_records_keep_only_routing_contract_fields(self) -> None:
        agents = load_json(AGENT_CATALOG_PATH)
        for agent in agents["agents"]:
            with self.subTest(agent=agent["name"]):
                self.assertEqual(set(agent), {"name", "modes"})

    def test_removed_surfaces_are_absent_from_catalogs_and_generated_routing(self) -> None:
        retired = {
            "ask-em",
            "project-ask",
            "project-snapshot",
            "invalidate-cache",
            "force-update-plugin",
        }
        values = [
            load_json(CATALOG_PATH),
            load_json(AGENT_CATALOG_PATH),
            load_json(PLUGIN_ROOT / "routing-index.json"),
        ]
        encoded = json.dumps(values, sort_keys=True)
        for name in retired:
            self.assertNotIn(name, encoded)

    def test_reserved_eval_roots_are_not_skill_eval_paths(self) -> None:
        skills = load_json(CATALOG_PATH)
        eval_paths = {item["evalPath"] for item in skills["skills"]}
        self.assertNotIn("evals/_runner", eval_paths)
        self.assertNotIn("evals/agents", eval_paths)

    def test_run_checks_includes_global_routing_artifact_validation(self) -> None:
        sentinel = Problem("routing-generated", "sentinel")
        with patch(
            "plugin_maintenance.check_routing_artifacts",
            return_value=[sentinel],
        ):
            problems = run_checks()
        self.assertIn(sentinel, problems)

    def test_parity_rejects_unlisted_populated_eval_root(self) -> None:
        skills = load_json(CATALOG_PATH)
        agents = load_json(AGENT_CATALOG_PATH)
        with tempfile.TemporaryDirectory() as directory:
            plugin_root = Path(directory)
            (plugin_root / "skills").mkdir()
            (plugin_root / "agents").mkdir()
            (plugin_root / "evals" / "_runner").mkdir(parents=True)
            (plugin_root / "evals" / "agents").mkdir()
            for item in skills["skills"]:
                skill_dir = plugin_root / "skills" / item["name"]
                skill_dir.mkdir()
                (skill_dir / "SKILL.md").write_text("---\n", encoding="utf-8")
                eval_dir = plugin_root / item["evalPath"]
                eval_dir.mkdir()
                (eval_dir / "evals.json").write_text("{}\n", encoding="utf-8")
            for item in agents["agents"]:
                (plugin_root / "agents" / f"{item['name']}.md").write_text(
                    "# agent\n", encoding="utf-8"
                )
            extra = plugin_root / "evals" / "retired-route"
            extra.mkdir()
            (extra / "evals.json").write_text("{}\n", encoding="utf-8")

            problems = check_catalog_parity(
                skills,
                agents,
                plugin_root=plugin_root,
            )

        self.assertTrue(
            any(
                problem.check == "catalog-parity"
                and "evals/retired-route" in problem.message
                for problem in problems
            )
        )

    def test_only_explicit_host_adapter_skills_skip_neutrality_check(self) -> None:
        catalog = {
            "skills": [
                {"name": "setup"},
                {"name": "plugin-force-update"},
                {"name": "ordinary-skill"},
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            plugin_root = Path(directory)
            for name in ("setup", "plugin-force-update", "ordinary-skill"):
                skill_dir = plugin_root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    "Use Codex for this workflow.\n", encoding="utf-8"
                )
            with patch("plugin_maintenance.PLUGIN_ROOT", plugin_root):
                problems = check_skill_neutrality(catalog)

        self.assertEqual(len(problems), 1)
        self.assertIn("ordinary-skill", str(problems[0].path))


if __name__ == "__main__":
    unittest.main()
