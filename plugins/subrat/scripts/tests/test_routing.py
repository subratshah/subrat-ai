from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from routing import (
    build_routing_index,
    load_vocabulary,
    render_routing_graph,
    validate_catalogs,
)
from plugin_maintenance import (
    check_routing_artifacts,
    routing_artifact_contents,
    write_routing_artifacts,
)


SCRIPT_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = SCRIPT_ROOT.parent
VOCABULARY = load_vocabulary(PLUGIN_ROOT / "routing-vocabulary.json")
TEST_VERSION = "9.8.7"


def mode(
    name: str,
    *,
    intents: list[str],
    operation: str,
    accepts: list[str],
    produces: list[str],
    requires: list[str] | None = None,
    capabilities: list[str] | None = None,
    mutation: str = "none",
    cost: str = "low",
    output_contract: str = "result-envelope",
    entrypoint: str = "public",
    domains: list[str] | None = None,
    concerns: list[str] | None = None,
) -> dict:
    return {
        "name": name,
        "intents": intents,
        "operation": operation,
        "accepts": accepts,
        "produces": produces,
        "requiresArtifacts": requires or [],
        "requiredCapabilities": capabilities or ["workspace.read"],
        "mutation": mutation,
        "cost": cost,
        "outputContract": output_contract,
        "entrypoint": entrypoint,
        "domains": domains or ["projects"],
        "concerns": concerns or ["correctness"],
    }


def catalogs() -> tuple[dict, dict]:
    skill_catalog = {
        "schemaVersion": 2,
        "skills": [
            {
                "name": "project-tracker",
                "family": "projects",
                "description": "Read durable project context.",
                "evalPath": "evals/project-tracker",
                "status": "stable",
                "modes": [
                    mode(
                        "read",
                        intents=["initiative-health"],
                        operation="analyze",
                        accepts=["request", "tracker-snapshot"],
                        produces=["project-context"],
                        capabilities=["workspace.read"],
                        concerns=["freshness"],
                    )
                ],
            },
            {
                "name": "project-source",
                "family": "projects",
                "description": "Create a tracker snapshot.",
                "evalPath": "evals/project-source",
                "status": "preview",
                "modes": [
                    mode(
                        "refresh",
                        intents=["refresh-project"],
                        operation="update",
                        accepts=["request"],
                        produces=["tracker-snapshot"],
                        mutation="approval-gated",
                        cost="medium",
                        capabilities=["workspace.write"],
                        concerns=["freshness", "mutation-safety"],
                    )
                ],
            },
        ],
    }
    agent_catalog = {
        "schemaVersion": 1,
        "agents": [
            {
                "name": "engg-manager",
                "modes": [
                    mode(
                        "cached-synthesis",
                        intents=[],
                        operation="analyze",
                        accepts=["request", "project-context"],
                        produces=["health-briefing"],
                        requires=["project-context"],
                        entrypoint="internal",
                        output_contract="health-briefing",
                        concerns=["freshness"],
                    )
                ],
            }
        ],
    }
    return skill_catalog, agent_catalog


class RoutingContractTests(unittest.TestCase):
    def test_valid_mode_catalogs_have_no_problems(self) -> None:
        self.assertEqual(validate_catalogs(*catalogs(), VOCABULARY), [])

    def test_rejects_unknown_artifact_capability_status_operation_cost_and_entrypoint(
        self,
    ) -> None:
        skills, agents = catalogs()
        candidate = skills["skills"][0]
        candidate["status"] = "retired"
        candidate["modes"][0].update(
            {
                "operation": "guess",
                "accepts": ["mystery"],
                "requiredCapabilities": ["host.magic"],
                "cost": "enormous",
                "entrypoint": "hidden",
            }
        )
        text = "\n".join(validate_catalogs(skills, agents, VOCABULARY))
        for unknown in ("retired", "guess", "mystery", "host.magic", "enormous", "hidden"):
            self.assertIn(unknown, text)

    def test_rejects_duplicate_capability_mode_ids(self) -> None:
        skills, agents = catalogs()
        skills["skills"][0]["modes"].append(
            copy.deepcopy(skills["skills"][0]["modes"][0])
        )
        self.assertTrue(
            any(
                "duplicate capability mode id" in problem
                for problem in validate_catalogs(skills, agents, VOCABULARY)
            )
        )

    def test_worker_modes_must_be_read_only(self) -> None:
        skills, agents = catalogs()
        worker = agents["agents"][0]["modes"][0]
        worker["mutation"] = "approval-gated"
        worker["requiredCapabilities"].append("subagents.run")
        text = "\n".join(validate_catalogs(skills, agents, VOCABULARY))
        self.assertIn("worker mode must be read-only", text)
        self.assertIn("worker mode must not dispatch workers", text)

    def test_agent_catalog_rejects_redundant_top_level_metadata(self) -> None:
        skills, agents = catalogs()
        agents["agents"][0]["description"] = "Duplicated from the agent profile."
        text = "\n".join(validate_catalogs(skills, agents, VOCABULARY))
        self.assertIn("unknown=['description']", text)

    def test_internal_mode_cannot_be_selected_as_public_entrypoint(self) -> None:
        skills, agents = catalogs()
        agents["agents"][0]["modes"][0]["entrypoint"] = "public"
        self.assertTrue(
            any(
                "worker mode must use internal entrypoint" in problem
                for problem in validate_catalogs(skills, agents, VOCABULARY)
            )
        )

    def test_required_artifact_must_have_a_declared_producer(self) -> None:
        skills, agents = catalogs()
        agents["agents"][0]["modes"][0]["requiresArtifacts"] = ["design"]
        self.assertTrue(
            any(
                "no declared producer" in problem
                for problem in validate_catalogs(skills, agents, VOCABULARY)
            )
        )

    def test_index_is_deterministic_when_sources_are_shuffled(self) -> None:
        skills, agents = catalogs()
        expected = build_routing_index(skills, agents, TEST_VERSION)
        skills["skills"].reverse()
        for skill in skills["skills"]:
            skill["modes"].reverse()
        agents["agents"].reverse()
        self.assertEqual(build_routing_index(skills, agents, TEST_VERSION), expected)

    def test_index_excludes_descriptions_paths_eval_locations_and_host_tools(self) -> None:
        skills, agents = catalogs()
        index = build_routing_index(skills, agents, TEST_VERSION)
        self.assertEqual(index["pluginVersion"], TEST_VERSION)
        encoded = json.dumps(index)
        self.assertNotIn("description", encoded)
        self.assertNotIn("evalPath", encoded)
        self.assertNotIn("SKILL.md", encoded)
        self.assertNotIn("Claude", encoded)
        self.assertNotIn("Codex", encoded)

    def test_graph_is_derived_from_requirements_and_outputs(self) -> None:
        skills, agents = catalogs()
        graph = render_routing_graph(build_routing_index(skills, agents, TEST_VERSION))
        self.assertIn(
            'cap_skill_project_tracker_read -->|"project-context"| '
            "cap_agent_engg_manager_cached_synthesis",
            graph,
        )
        self.assertNotIn("caller", graph)

    def test_load_vocabulary_rejects_an_open_ended_or_duplicate_set(self) -> None:
        raw = json.loads((PLUGIN_ROOT / "routing-vocabulary.json").read_text())
        raw["operations"].append("answer")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vocabulary.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique string array"):
                load_vocabulary(path)

    def test_non_update_mode_cannot_consume_and_produce_same_artifact(self) -> None:
        skills, agents = catalogs()
        target = skills["skills"][0]["modes"][0]
        target["accepts"].append("project-context")
        self.assertTrue(
            any(
                "operation must be update" in problem
                for problem in validate_catalogs(skills, agents, VOCABULARY)
            )
        )


class RoutingMaintenanceTests(unittest.TestCase):
    def paths(self, directory: str) -> tuple[Path, Path]:
        root = Path(directory)
        return root / "routing-index.json", root / "routing-graph.mmd"

    def test_check_rejects_stale_routing_index(self) -> None:
        skills, agents = catalogs()
        with tempfile.TemporaryDirectory() as directory:
            index_path, graph_path = self.paths(directory)
            expected_index, expected_graph = routing_artifact_contents(
                skills, agents, TEST_VERSION
            )
            index_path.write_text(expected_index + "stale\n", encoding="utf-8")
            graph_path.write_text(expected_graph, encoding="utf-8")
            problems = check_routing_artifacts(
                skills,
                agents,
                VOCABULARY,
                TEST_VERSION,
                index_path=index_path,
                graph_path=graph_path,
            )
            self.assertEqual(len(problems), 1)
            self.assertIn("routing index is stale", problems[0].message)

    def test_check_rejects_stale_routing_graph(self) -> None:
        skills, agents = catalogs()
        with tempfile.TemporaryDirectory() as directory:
            index_path, graph_path = self.paths(directory)
            expected_index, expected_graph = routing_artifact_contents(
                skills, agents, TEST_VERSION
            )
            index_path.write_text(expected_index, encoding="utf-8")
            graph_path.write_text(expected_graph + "stale\n", encoding="utf-8")
            problems = check_routing_artifacts(
                skills,
                agents,
                VOCABULARY,
                TEST_VERSION,
                index_path=index_path,
                graph_path=graph_path,
            )
            self.assertEqual(len(problems), 1)
            self.assertIn("routing graph is stale", problems[0].message)

    def test_routing_write_is_the_only_generated_artifact_writer(self) -> None:
        skills, agents = catalogs()
        source_before = json.dumps([skills, agents], sort_keys=True)
        with tempfile.TemporaryDirectory() as directory:
            index_path, graph_path = self.paths(directory)
            problems = write_routing_artifacts(
                skills,
                agents,
                VOCABULARY,
                TEST_VERSION,
                index_path=index_path,
                graph_path=graph_path,
            )
            self.assertEqual(problems, [])
            self.assertTrue(index_path.is_file())
            self.assertTrue(graph_path.is_file())
            self.assertEqual(
                list(Path(directory).glob(".*.tmp")),
                [],
                "atomic writer must not leave temporary siblings",
            )
        self.assertEqual(json.dumps([skills, agents], sort_keys=True), source_before)

    def test_generated_output_is_byte_stable(self) -> None:
        skills, agents = catalogs()
        with tempfile.TemporaryDirectory() as directory:
            index_path, graph_path = self.paths(directory)
            self.assertEqual(
                write_routing_artifacts(
                    skills,
                    agents,
                    VOCABULARY,
                    TEST_VERSION,
                    index_path=index_path,
                    graph_path=graph_path,
                ),
                [],
            )
            first = (index_path.read_bytes(), graph_path.read_bytes())
            skills["skills"].reverse()
            self.assertEqual(
                write_routing_artifacts(
                    skills,
                    agents,
                    VOCABULARY,
                    TEST_VERSION,
                    index_path=index_path,
                    graph_path=graph_path,
                ),
                [],
            )
            self.assertEqual(
                (index_path.read_bytes(), graph_path.read_bytes()),
                first,
            )

    def test_invalid_agent_catalog_fails_before_generation(self) -> None:
        skills, agents = catalogs()
        agents["agents"][0]["modes"][0]["mutation"] = "approval-gated"
        with tempfile.TemporaryDirectory() as directory:
            index_path, graph_path = self.paths(directory)
            index_path.write_text("keep-index", encoding="utf-8")
            graph_path.write_text("keep-graph", encoding="utf-8")
            problems = write_routing_artifacts(
                skills,
                agents,
                VOCABULARY,
                TEST_VERSION,
                index_path=index_path,
                graph_path=graph_path,
            )
            self.assertTrue(problems)
            self.assertEqual(index_path.read_text(encoding="utf-8"), "keep-index")
            self.assertEqual(graph_path.read_text(encoding="utf-8"), "keep-graph")


if __name__ == "__main__":
    unittest.main()
