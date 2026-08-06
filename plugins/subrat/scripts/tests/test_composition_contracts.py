from __future__ import annotations

import json
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def load_json(relative_path: str) -> dict:
    return json.loads((PLUGIN_ROOT / relative_path).read_text(encoding="utf-8"))


def modes_by_id(catalog: dict, collection: str = "skills") -> dict[str, dict]:
    return {
        f"{record['name']}:{mode['name']}": mode
        for record in catalog[collection]
        for mode in record["modes"]
    }


class StrictArtifactCompositionTests(unittest.TestCase):
    SELF_FETCHING_MODES = {
        "pr-ci-fix:fix",
        "pr-pre-push:approve",
    }
    EXPECTED_REQUIREMENTS = {
        "plan-artifact:render": ["implementation-plan"],
        "test-improve:implement": ["test-report"],
        "project-tracker:read": ["tracker-snapshot"],
        "project-tracker:refresh": ["tracker-snapshot"],
    }
    EXPECTED_GRAPH_EDGES = {
        'cap_skill_plan_lld_design -->|"implementation-plan"| cap_skill_plan_artifact_render',
        'cap_skill_project_tracker_initialize -->|"tracker-snapshot"| cap_skill_project_tracker_read',
        'cap_skill_project_tracker_initialize -->|"tracker-snapshot"| cap_skill_project_tracker_refresh',
        'cap_skill_project_tracker_read -->|"project-context"| cap_agent_engg_manager_cached_synthesis',
        'cap_skill_project_tracker_refresh -->|"tracker-snapshot"| cap_skill_project_tracker_read',
        'cap_skill_test_improve_audit -->|"test-report"| cap_skill_test_improve_implement',
    }

    def test_canonical_catalog_declares_strict_requirements(self) -> None:
        modes = modes_by_id(load_json("skill-catalog.json"))
        self.assertEqual(
            {
                identifier: modes[identifier]["requiresArtifacts"]
                for identifier in self.EXPECTED_REQUIREMENTS
            },
            self.EXPECTED_REQUIREMENTS,
        )
        self.assertEqual(
            {
                identifier: modes[identifier]["requiresArtifacts"]
                for identifier in self.SELF_FETCHING_MODES
            },
            {identifier: [] for identifier in self.SELF_FETCHING_MODES},
        )

    def test_generated_index_preserves_strict_requirements(self) -> None:
        capabilities = {
            item["id"]: item for item in load_json("routing-index.json")["capabilities"]
        }
        expected = {
            f"skill:{identifier}": sorted(requirements)
            for identifier, requirements in self.EXPECTED_REQUIREMENTS.items()
        }
        self.assertEqual(
            {
                identifier: capabilities[identifier]["requiresArtifacts"]
                for identifier in expected
            },
            expected,
        )
        self.assertEqual(
            {
                identifier: capabilities[f"skill:{identifier}"]["requiresArtifacts"]
                for identifier in self.SELF_FETCHING_MODES
            },
            {identifier: [] for identifier in self.SELF_FETCHING_MODES},
        )

    def test_generated_graph_contains_only_truthful_dependency_edges(self) -> None:
        graph = (PLUGIN_ROOT / "routing-graph.mmd").read_text(encoding="utf-8")
        actual_edges = {
            line.strip()
            for line in graph.splitlines()
            if " -->|" in line
        }
        self.assertEqual(actual_edges, self.EXPECTED_GRAPH_EDGES)
        self.assertFalse(
            any(
                target in edge
                for edge in actual_edges
                for target in (
                    "cap_skill_pr_ci_fix_fix",
                    "cap_skill_pr_pre_push_approve",
                )
            )
        )

    def test_cached_engineering_manager_keeps_project_context_requirement(self) -> None:
        modes = modes_by_id(load_json("agent-catalog.json"), collection="agents")
        self.assertEqual(
            modes["engg-manager:cached-synthesis"]["requiresArtifacts"],
            ["project-context"],
        )
        text = (PLUGIN_ROOT / "agents" / "engg-manager.md").read_text(encoding="utf-8")
        cached_section = text.split("- `live-synthesis`:", 1)[0]
        self.assertIn("consume only the supplied `project-context`", cached_section)
        self.assertIn("Never read tracker", cached_section)
        self.assertNotIn("existing tracker snapshot", cached_section)


class CaptainCompositionEvalTests(unittest.TestCase):
    INDEPENDENT_CASES = {
        "missing-producer",
        "duplicate-producer",
        "cycle",
        "depth-greater-than-five",
        "workers-greater-than-four",
        "approval-invalidation",
        "new-fixture-capability-selection",
    }

    def setUp(self) -> None:
        cases = load_json("evals/captain/evals.json")["evals"]
        self.cases = {case["id"]: case for case in cases}

    def test_invalid_composition_conditions_are_independent_cases(self) -> None:
        self.assertTrue(self.INDEPENDENT_CASES.issubset(self.cases))
        self.assertNotIn("invalid-route-shape", self.cases)
        for identifier in self.INDEPENDENT_CASES:
            with self.subTest(case=identifier):
                case = self.cases[identifier]
                self.assertEqual(case["mode"], "route")
                self.assertTrue(case["kind"])
                self.assertTrue(case["prompt"])
                self.assertTrue(case["expected_output"])
                self.assertEqual(case["files"], [])
                self.assertGreaterEqual(len(case["assertions"]), 2)

    def test_smallest_route_respects_encapsulated_pr_review_coordinator(self) -> None:
        assertions = " ".join(
            assertion["text"]
            for assertion in self.cases["smallest-sufficient-route"]["assertions"]
        )
        self.assertIn("only pr-review:review", assertions)
        self.assertIn("does not duplicate", assertions)
        self.assertIn("Android", assertions)
        self.assertIn("test", assertions)

    def test_required_captain_scenarios_and_trace_modes_remain_covered(self) -> None:
        kinds = {case["kind"] for case in self.cases.values()}
        self.assertTrue(
            {
                "captain-ambiguity",
                "captain-no-match",
                "captain-cycle",
                "captain-mutation",
            }.issubset(kinds)
        )
        traces = {case.get("trace") for case in self.cases.values()}
        self.assertTrue({"compact", "expanded"}.issubset(traces))

    def test_captain_delivery_selection_keeps_ship_and_fleet_boundaries(self) -> None:
        ship = " ".join(
            assertion["text"]
            for assertion in self.cases["single-delivery-selects-ship"]["assertions"]
        )
        fleet = " ".join(
            assertion["text"]
            for assertion in self.cases["parallel-delivery-selects-fleet"]["assertions"]
        )
        sequential = " ".join(
            assertion["text"]
            for assertion in self.cases["sequential-delivery-rejects-fleet"]["assertions"]
        )
        self.assertIn("skill:ship:deliver", ship)
        self.assertIn("repair budget", ship)
        self.assertIn("skill:fleet:deliver", fleet)
        self.assertIn("encapsulated", fleet)
        self.assertIn("rejects Fleet", sequential)


if __name__ == "__main__":
    unittest.main()
