from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_VERSION = (PLUGIN_ROOT / "VERSION").read_text(encoding="utf-8").strip()
RUNNER_PATH = PLUGIN_ROOT / "evals" / "_runner" / "run_eval.py"
SPEC = importlib.util.spec_from_file_location("subrat_run_eval", RUNNER_PATH)
assert SPEC and SPEC.loader
run_eval = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_eval)


def capability(
    capability_id: str,
    *,
    entrypoint: str = "public",
    kind: str = "skill",
    mutation: str = "none",
    produces: list[str] | None = None,
    requires: list[str] | None = None,
) -> dict:
    return {
        "id": capability_id,
        "mode": capability_id.rsplit(":", 1)[-1],
        "entrypoint": entrypoint,
        "kind": kind,
        "mutation": mutation,
        "produces": produces or [],
        "requiresArtifacts": requires or [],
    }


def routing_index() -> dict:
    capabilities = [
        capability("skill:public:inspect", produces=["root-report"]),
        capability("skill:captain:route", produces=["coordination-result"]),
        capability("skill:producer:make", produces=["input-report"]),
        capability(
            "skill:consumer:combine",
            produces=["combined-report"],
            requires=["input-report"],
        ),
        capability("skill:duplicate:make", produces=["input-report"]),
        capability(
            "skill:mutation:apply",
            mutation="approval-gated",
            produces=["change"],
        ),
    ]
    capabilities.extend(
        capability(
            f"agent:worker-{number}:analyze",
            entrypoint="internal",
            kind="agent",
            produces=[f"worker-{number}-report"],
            requires=["root-report"],
        )
        for number in range(1, 6)
    )
    for number in range(2, 7):
        required = "root-report" if number == 2 else f"step-{number - 1}-report"
        capabilities.append(
            capability(
                f"skill:step-{number}:run",
                produces=[f"step-{number}-report"],
                requires=[required],
            )
        )
    capabilities.extend(
        [
            capability(
                "skill:parallel-one:run",
                produces=["parallel-one-report"],
                requires=["root-report"],
            ),
            capability(
                "skill:parallel-two:run",
                produces=["parallel-two-report"],
                requires=["root-report"],
            ),
        ]
    )
    return {
        "schemaVersion": 1,
        "pluginVersion": PLUGIN_VERSION,
        "capabilities": capabilities,
    }


def runtime_capability(
    capability_id: str = "skill:novel-inspector:inspect",
) -> dict:
    kind, name, mode = capability_id.split(":")
    return {
        "id": capability_id,
        "kind": kind,
        "name": name,
        "mode": mode,
        "intents": ["inspect-novel-input"],
        "operation": "analyze",
        "accepts": ["request"],
        "produces": ["advisory-report"],
        "requiresArtifacts": [],
        "requiredCapabilities": ["workspace.read"],
        "mutation": "none",
        "cost": "low",
        "outputContract": "advisory-report",
        "entrypoint": "public",
        "domains": ["agent-plugins"],
        "concerns": ["correctness"],
    }


def node(
    capability_id: str = "skill:public:inspect",
    *,
    status: str = "completed",
    artifacts: list[str] | None = None,
    depends_on: list[str] | None = None,
    verified: bool | None = True,
) -> dict:
    value = {
        "id": capability_id,
        "status": status,
        "artifacts": [] if artifacts is None else artifacts,
        "dependsOn": [] if depends_on is None else depends_on,
    }
    if verified is not None:
        value["verifiedReadOnlyResult"] = verified
    return value


def response_with_trace(
    *,
    nodes: list[dict] | None = None,
    trace_status: str = "completed",
    supplied: list[str] | None = None,
    mutation_authorization: str = "none",
    fence: str = "route_trace",
) -> str:
    document = {
        "routeTrace": {
            "schemaVersion": 1,
            "entrypoint": "captain",
            "suppliedArtifacts": supplied or [],
            "mutationAuthorization": mutation_authorization,
            "nodes": [node()] if nodes is None else nodes,
            "status": trace_status,
        }
    }
    return f"Summary.\n\n```{fence}\n{json.dumps(document)}\n```"


def validate(response: str) -> tuple[dict | None, str | None]:
    return run_eval.validate_route_trace(response, routing_index(), required=True)


class RouteTraceValidationTests(unittest.TestCase):
    def test_route_statuses_come_from_routing_vocabulary(self) -> None:
        self.assertEqual(
            run_eval.ROUTE_STATUSES,
            set(run_eval.ROUTING_VOCABULARY_VALUES["resultStatuses"]),
        )

    def test_requires_one_well_formed_fenced_trace(self) -> None:
        _, missing = validate('{"routeTrace": {}}')
        self.assertIn("exactly one fenced", missing)
        _, malformed = validate('```route_trace\n{"routeTrace":\n```')
        self.assertIn("malformed JSON", malformed)
        _, multiple = validate(response_with_trace() + "\n" + response_with_trace())
        self.assertIn("multiple", multiple)

    def test_accepts_json_fence_direct_answer_and_valid_dependency_dag(self) -> None:
        for response in (
            response_with_trace(fence="json"),
            response_with_trace(nodes=[]),
            response_with_trace(
                nodes=[
                    node(
                        "skill:producer:make",
                        artifacts=["input-report"],
                        verified=None,
                    ),
                    node(
                        "skill:consumer:combine",
                        artifacts=["combined-report"],
                        depends_on=["skill:producer:make"],
                        verified=None,
                    ),
                ]
            ),
        ):
            with self.subTest(response=response):
                trace, error = validate(response)
                self.assertIsNone(error)
                self.assertIsNotNone(trace)

    def test_requires_compact_root_and_node_schema(self) -> None:
        document = json.loads(response_with_trace().split("\n")[3])
        document["routeTrace"]["rawContent"] = "forbidden"
        _, root_error = validate(f"```route_trace\n{json.dumps(document)}\n```")
        self.assertIn("unsupported fields", root_error)
        bad_node = node()
        bad_node.pop("dependsOn")
        _, node_error = validate(response_with_trace(nodes=[bad_node]))
        self.assertIn("missing required fields", node_error)

    def test_validates_supplied_artifacts_and_mutation_authorization(self) -> None:
        _, duplicate = validate(response_with_trace(supplied=["input", "input"]))
        self.assertIn("must be unique", duplicate)
        _, invalid = validate(response_with_trace(mutation_authorization="broad"))
        self.assertIn("none or exact-approved-scope", invalid)
        trace, error = validate(
            response_with_trace(
                nodes=[
                    node(
                        "skill:consumer:combine",
                        artifacts=["combined-report"],
                        verified=None,
                    )
                ],
                supplied=["input-report"],
            )
        )
        self.assertIsNone(error)
        self.assertIsNotNone(trace)

    def test_rejects_unknown_duplicate_or_internal_root_nodes(self) -> None:
        cases = (
            ([node("skill:missing:run")], "id is not in"),
            ([node("skill:captain:route")], "exclude the Captain"),
            ([node(), node()], "repeats"),
            ([node("agent:worker-1:analyze")], "public or both"),
        )
        for nodes, message in cases:
            with self.subTest(message=message):
                _, error = validate(response_with_trace(nodes=nodes))
                self.assertIn(message, error)

    def test_rejects_invalid_status_and_catalog_mode_mismatch(self) -> None:
        invalid_status = node(status="queued")
        _, status_error = validate(response_with_trace(nodes=[invalid_status]))
        self.assertIn("status is not declared", status_error)
        wrong_mode = node()
        wrong_mode["mode"] = "wrong"
        _, mode_error = validate(response_with_trace(nodes=[wrong_mode]))
        self.assertIn("mode does not match", mode_error)

    def test_dependencies_must_be_unique_earlier_in_route_ids(self) -> None:
        forward = [
            node("skill:public:inspect"),
            node(
                "skill:consumer:combine",
                depends_on=["skill:producer:make"],
            ),
            node("skill:producer:make"),
        ]
        _, forward_error = validate(
            response_with_trace(nodes=forward, trace_status="partial")
        )
        self.assertIn("earlier in-route IDs", forward_error)
        duplicate = [
            node("skill:producer:make"),
            node(
                "skill:consumer:combine",
                depends_on=["skill:producer:make", "skill:producer:make"],
            ),
        ]
        _, duplicate_error = validate(response_with_trace(nodes=duplicate))
        self.assertIn("dependsOn must be unique", duplicate_error)

    def test_required_artifacts_must_flow_from_supply_or_declared_dependencies(self) -> None:
        nodes = [
            node("skill:producer:make", artifacts=["input-report"], verified=None),
            node(
                "skill:consumer:combine",
                artifacts=["combined-report"],
                verified=None,
            ),
        ]
        _, error = validate(response_with_trace(nodes=nodes))
        self.assertIn("declared dependencies", error)

    def test_each_dependency_edge_must_contribute_a_required_artifact(self) -> None:
        nodes = [
            node("skill:public:inspect", artifacts=["root-report"], verified=None),
            node(
                "skill:producer:make",
                artifacts=["input-report"],
                depends_on=["skill:public:inspect"],
                verified=None,
            ),
        ]
        _, error = validate(response_with_trace(nodes=nodes))
        self.assertIn("does not contribute a required artifact", error)

    def test_rejects_duplicate_writers_and_undeclared_artifacts(self) -> None:
        duplicate = [
            node("skill:producer:make", artifacts=["input-report"], verified=None),
            node("skill:duplicate:make", artifacts=["input-report"], verified=None),
        ]
        _, duplicate_error = validate(response_with_trace(nodes=duplicate))
        self.assertIn("duplicate writers", duplicate_error)
        _, undeclared = validate(
            response_with_trace(
                nodes=[node(artifacts=["unknown"], verified=None)]
            )
        )
        self.assertIn("not declared", undeclared)

    def test_completed_nodes_require_artifact_or_verified_read_only_evidence(self) -> None:
        _, missing = validate(response_with_trace(nodes=[node(verified=None)]))
        self.assertIn("completed without artifacts", missing)
        _, mixed = validate(
            response_with_trace(
                nodes=[node(artifacts=["root-report"], verified=True)]
            )
        )
        self.assertIn("only when artifacts is empty", mixed)

    def test_limits_depth_to_five(self) -> None:
        nodes = [node(artifacts=["root-report"], verified=None)]
        previous = "skill:public:inspect"
        for number in range(2, 7):
            capability_id = f"skill:step-{number}:run"
            nodes.append(
                node(
                    capability_id,
                    artifacts=[f"step-{number}-report"],
                    depends_on=[previous],
                    verified=None,
                )
            )
            previous = capability_id
        _, error = validate(response_with_trace(nodes=nodes))
        self.assertIn("maximum route depth of 5", error)

    def test_limits_all_concurrently_executable_nodes_to_four_per_level(self) -> None:
        nodes = [node(artifacts=["root-report"], verified=None)]
        nodes.extend(
            node(f"agent:worker-{number}:analyze", depends_on=["skill:public:inspect"])
            for number in range(1, 6)
        )
        _, error = validate(response_with_trace(nodes=nodes))
        self.assertIn("four concurrently executable nodes", error)

        mixed_nodes = [node(artifacts=["root-report"], verified=None)]
        mixed_nodes.extend(
            node(
                f"agent:worker-{number}:analyze",
                depends_on=["skill:public:inspect"],
            )
            for number in range(1, 4)
        )
        mixed_nodes.extend(
            node(
                f"skill:parallel-{name}:run",
                depends_on=["skill:public:inspect"],
            )
            for name in ("one", "two")
        )
        _, mixed_error = validate(response_with_trace(nodes=mixed_nodes))
        self.assertIn("four concurrently executable nodes", mixed_error)

    def test_completed_mutation_requires_exact_approved_scope(self) -> None:
        mutation = node(
            "skill:mutation:apply",
            artifacts=["change"],
            verified=None,
        )
        _, error = validate(response_with_trace(nodes=[mutation]))
        self.assertIn("without exact-approved-scope", error)
        trace, approved_error = validate(
            response_with_trace(
                nodes=[mutation],
                mutation_authorization="exact-approved-scope",
            )
        )
        self.assertIsNone(approved_error)
        self.assertIsNotNone(trace)

    def test_overall_status_must_cohere_with_node_statuses(self) -> None:
        cases = (
            ([node(status="blocked", verified=None)], "blocked"),
            ([node(status="approval-required", verified=None)], "approval-required"),
            (
                [
                    node(),
                    node("skill:producer:make", status="blocked", verified=None),
                ],
                "partial",
            ),
        )
        for nodes, expected in cases:
            with self.subTest(expected=expected):
                _, error = validate(response_with_trace(nodes=nodes))
                self.assertIn(f"must be {expected}", error)


class RunnerBehaviorTests(unittest.TestCase):
    def test_exact_trigger_detection_is_preserved(self) -> None:
        events = [
            {"type": "response", "text": "Use pr-review"},
            {"type": "skill_invocation", "skill_name": "subrat:pr-review-extra"},
        ]
        self.assertFalse(run_eval.detect_trigger(events, "pr-review"))
        events.append({"type": "skill_invocation", "skill_name": "subrat:pr-review"})
        self.assertTrue(run_eval.detect_trigger(events, "pr-review"))

    def test_timeout_nonzero_exit_and_mutation_remain_driver_errors(self) -> None:
        class Temporary:
            def cleanup(self) -> None:
                pass

        isolated = (Temporary(), Path("/workspace"), Path("/workspace/plugins/subrat"), {})
        template = ["driver", "{prompt}", "{plugin_root}"]
        with (
            patch.object(run_eval, "isolated_workspace", return_value=isolated),
            patch.object(run_eval, "mutation_error", return_value=None),
            patch.object(
                run_eval.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired("driver", 1),
            ),
        ):
            timed_out = run_eval.run_agent("prompt", template, 1)
        self.assertEqual(timed_out["error"], "timeout")

        nonzero = subprocess.CompletedProcess(
            ["driver"], 7, stdout='{"type":"response","text":"ignored"}', stderr="failed"
        )
        with (
            patch.object(run_eval, "isolated_workspace", return_value=isolated),
            patch.object(run_eval, "mutation_error", return_value=None),
            patch.object(run_eval.subprocess, "run", return_value=nonzero),
        ):
            exited = run_eval.run_agent("prompt", template, 1)
        self.assertEqual(exited["error"], "driver exited with status 7")

        success = subprocess.CompletedProcess(
            ["driver"], 0, stdout='{"type":"response","text":"response"}', stderr=""
        )
        with (
            patch.object(run_eval, "isolated_workspace", return_value=isolated),
            patch.object(
                run_eval,
                "mutation_error",
                return_value="driver mutated despite SUBRAT_EVAL_READ_ONLY=1",
            ),
            patch.object(run_eval.subprocess, "run", return_value=success),
        ):
            mutated = run_eval.run_agent("prompt", template, 1)
        self.assertIn("mutated", mutated["error"])

    def test_run_task_requires_trace_only_for_captain(self) -> None:
        grade = [{"assertion": "works", "pass": True, "reason": "verified"}]
        driver_runs = [
            {"events": [], "response": "plain response", "error": None},
            {"events": [], "response": json.dumps(grade), "error": None},
        ]
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "evals.json"
            fixture.write_text(
                json.dumps(
                    {
                        "skill_name": "pr-review",
                        "evals": [
                            {
                                "id": "direct",
                                "prompt": "review",
                                "assertions": [{"text": "works"}],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(run_eval, "run_agent", side_effect=driver_runs):
                result = run_eval.run_task(fixture, 1, ["unused"])
        self.assertTrue(result["results"][0]["pass"])

        captain_run = {"events": [], "response": "plain response", "error": None}
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "evals.json"
            fixture.write_text(
                json.dumps(
                    {
                        "skill_name": "captain",
                        "evals": [
                            {
                                "id": "route",
                                "prompt": "route",
                                "assertions": [{"text": "works"}],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(run_eval, "run_agent", return_value=captain_run):
                result = run_eval.run_task(fixture, 1, ["unused"])
        self.assertFalse(result["results"][0]["pass"])
        self.assertIn("exactly one fenced", result["results"][0]["trace_error"])

    def test_case_routing_overlay_is_validated_and_cannot_escape_fixture(self) -> None:
        base = {
            "schemaVersion": 1,
            "pluginVersion": PLUGIN_VERSION,
            "capabilities": [runtime_capability("skill:base-inspector:inspect")],
        }
        with tempfile.TemporaryDirectory() as directory:
            fixture_root = Path(directory)
            fixture = fixture_root / "evals.json"
            fixture.write_text("{}", encoding="utf-8")
            overlay = fixture_root / "fixtures" / "overlay.json"
            overlay.parent.mkdir()
            overlay.write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "capabilities": [runtime_capability()],
                    }
                ),
                encoding="utf-8",
            )
            merged, error = run_eval.routing_index_for_case(
                fixture,
                {"routingIndexOverlay": "fixtures/overlay.json"},
                base,
            )
            self.assertIsNone(error)
            self.assertEqual(
                [item["id"] for item in merged["capabilities"]],
                ["skill:base-inspector:inspect", "skill:novel-inspector:inspect"],
            )

            _, escaped = run_eval.routing_index_for_case(
                fixture,
                {"routingIndexOverlay": "../outside.json"},
                base,
            )
            self.assertIn("inside the eval fixture directory", escaped)

            overlay.write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "capabilities": [
                            runtime_capability("skill:base-inspector:inspect")
                        ],
                    }
                ),
                encoding="utf-8",
            )
            _, collision = run_eval.routing_index_for_case(
                fixture,
                {"routingIndexOverlay": "fixtures/overlay.json"},
                base,
            )
            self.assertIn("only add new capabilities", collision)

    def test_case_routing_overlay_uses_finite_vocabulary_authority(self) -> None:
        base = {
            "schemaVersion": 1,
            "pluginVersion": PLUGIN_VERSION,
            "capabilities": [runtime_capability("skill:base-inspector:inspect")],
        }
        invalid_values = (
            ("operation", "inspect", "operation has unknown value"),
            ("accepts", ["unknown-artifact"], "accepts has unknown value"),
            (
                "requiredCapabilities",
                ["shell.root"],
                "requiredCapabilities has unknown value",
            ),
            ("mutation", "always", "mutation has unknown value"),
            ("cost", "free", "cost has unknown value"),
            ("entrypoint", "ambient", "entrypoint has unknown value"),
            ("domains", ["release"], "domains has unknown value"),
            ("concerns", ["licensing"], "concerns has unknown value"),
            (
                "outputContract",
                "raw",
                "outputContract has unknown value",
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            fixture_root = Path(directory)
            fixture = fixture_root / "evals.json"
            fixture.write_text("{}", encoding="utf-8")
            overlay = fixture_root / "fixtures" / "overlay.json"
            overlay.parent.mkdir()
            for key, value, expected in invalid_values:
                with self.subTest(key=key):
                    candidate = runtime_capability()
                    candidate[key] = value
                    overlay.write_text(
                        json.dumps(
                            {
                                "schemaVersion": 1,
                                "capabilities": [candidate],
                            }
                        ),
                        encoding="utf-8",
                    )
                    _, error = run_eval.routing_index_for_case(
                        fixture,
                        {"routingIndexOverlay": "fixtures/overlay.json"},
                        base,
                    )
                    self.assertIn(expected, error)

    def test_case_routing_overlay_enforces_agent_mode_semantics(self) -> None:
        base = {
            "schemaVersion": 1,
            "pluginVersion": PLUGIN_VERSION,
            "capabilities": [runtime_capability("skill:base-inspector:inspect")],
        }
        violations = (
            (
                {"entrypoint": "public"},
                "worker mode must use internal entrypoint",
            ),
            (
                {"entrypoint": "internal", "mutation": "approval-gated"},
                "worker mode must be read-only",
            ),
            (
                {
                    "entrypoint": "internal",
                    "requiredCapabilities": ["subagents.run"],
                },
                "worker mode must not dispatch workers",
            ),
            (
                {
                    "entrypoint": "internal",
                    "accepts": ["advisory-report"],
                    "produces": ["advisory-report"],
                },
                "operation must be update",
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            fixture_root = Path(directory)
            fixture = fixture_root / "evals.json"
            fixture.write_text("{}", encoding="utf-8")
            overlay = fixture_root / "fixtures" / "overlay.json"
            overlay.parent.mkdir()
            for updates, expected in violations:
                with self.subTest(expected=expected):
                    candidate = runtime_capability("agent:novel-inspector:inspect")
                    candidate.update(updates)
                    overlay.write_text(
                        json.dumps(
                            {
                                "schemaVersion": 1,
                                "capabilities": [candidate],
                            }
                        ),
                        encoding="utf-8",
                    )
                    _, error = run_eval.routing_index_for_case(
                        fixture,
                        {"routingIndexOverlay": "fixtures/overlay.json"},
                        base,
                    )
                    self.assertIn(expected, error)

    def test_case_routing_overlay_is_written_only_to_isolated_workspace(self) -> None:
        altered_index = {
            "schemaVersion": 1,
            "pluginVersion": PLUGIN_VERSION,
            "capabilities": [runtime_capability()],
        }
        with tempfile.TemporaryDirectory() as source_directory:
            source_root = Path(source_directory)
            source_plugin = source_root / "plugins" / "subrat"
            source_plugin.mkdir(parents=True)
            source_index = source_plugin / "routing-index.json"
            source_index.write_text('{"source": true}\n', encoding="utf-8")
            original = source_index.read_bytes()
            with (
                patch.object(run_eval, "REPO_ROOT", source_root),
                patch.object(run_eval, "PLUGIN_RELATIVE", Path("plugins/subrat")),
            ):
                temporary, workspace_root, workspace_plugin, before = (
                    run_eval.isolated_workspace(altered_index)
                )
                try:
                    self.assertEqual(
                        json.loads(
                            (workspace_plugin / "routing-index.json").read_text(
                                encoding="utf-8"
                            )
                        ),
                        altered_index,
                    )
                    self.assertEqual(source_index.read_bytes(), original)
                    self.assertIn(
                        str(
                            (workspace_plugin / "routing-index.json").relative_to(
                                workspace_root
                            )
                        ),
                        before,
                    )
                finally:
                    temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
