from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from plugin_maintenance import check_agent_evals, check_evals, check_mode_coverage


def mode(
    name: str,
    *,
    mutation: str = "none",
    capabilities: list[str] | None = None,
    entrypoint: str = "public",
) -> dict[str, object]:
    return {
        "name": name,
        "mutation": mutation,
        "requiredCapabilities": capabilities or [],
        "entrypoint": entrypoint,
    }


def case(
    identifier: str,
    mode_name: str,
    *,
    kind: str = "behavior",
) -> dict[str, object]:
    return {
        "id": identifier,
        "mode": mode_name,
        "kind": kind,
        "prompt": "Exercise the selected mode.",
        "expected_output": "A concrete result.",
        "assertions": [{"text": f"Checks {identifier} concretely."}],
    }


class SkillModeCoverageTests(unittest.TestCase):
    def test_requires_a_case_for_each_public_mode(self) -> None:
        problems = check_mode_coverage(
            [mode("read"), mode("write", mutation="approval-gated")],
            [case("read", "read")],
            Path("evals.json"),
            subject="skill",
        )

        self.assertTrue(any("'write' requires an eval case" in p.message for p in problems))

    def test_approval_and_external_fallback_are_enforced_per_mode(self) -> None:
        modes = [
            mode(
                "publish",
                mutation="approval-gated",
                capabilities=["code-host.write"],
            ),
            mode(
                "notify",
                mutation="approval-gated",
                capabilities=["messaging.write"],
            ),
        ]
        cases = [
            case("publish-behavior", "publish"),
            case("publish-approval", "publish", kind="approval-gate"),
            case(
                "publish-unavailable",
                "publish",
                kind="capability-unavailable",
            ),
            case("notify-behavior", "notify"),
        ]

        problems = check_mode_coverage(
            modes, cases, Path("evals.json"), subject="skill"
        )

        messages = {problem.message for problem in problems}
        self.assertIn(
            "approval-gated skill mode 'notify' requires an approval-gate case",
            messages,
        )
        self.assertIn(
            "external skill mode 'notify' requires a capability-unavailable case",
            messages,
        )

    def test_unknown_explicit_mode_is_rejected(self) -> None:
        problems = check_mode_coverage(
            [mode("read")],
            [case("typo", "reed")],
            Path("evals.json"),
            subject="skill",
        )

        self.assertTrue(any(problem.check == "eval-schema" for problem in problems))


class AgentCoverageTests(unittest.TestCase):
    def test_requires_mode_read_only_and_external_unavailable_coverage(self) -> None:
        catalog = {
            "agents": [
                {
                    "name": "design-worker",
                    "modes": [
                        mode(
                            "review",
                            capabilities=["workspace.read", "design.read"],
                            entrypoint="internal",
                        )
                    ],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            plugin_root = Path(directory)
            fixture = plugin_root / "evals" / "agents" / "design-worker.json"
            fixture.parent.mkdir(parents=True)
            fixture.write_text(
                json.dumps(
                    {
                        "agent_name": "design-worker",
                        "evals": [
                            {
                                "id": "review",
                                "mode": "review",
                                "prompt": "Review the design.",
                                "assertions": [{"text": "Returns a review."}],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            problems = check_agent_evals(catalog, plugin_root=plugin_root)

        messages = {problem.message for problem in problems}
        self.assertIn("agent requires a read-only case", messages)
        self.assertIn(
            "external agent mode 'review' requires a capability-unavailable case",
            messages,
        )


class CaptainCoverageTests(unittest.TestCase):
    def test_requires_routing_scenarios_and_both_trace_formats(self) -> None:
        catalog = {
            "skills": [
                {
                    "name": "captain",
                    "evalPath": "evals/captain",
                    "modes": [mode("route")],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            plugin_root = Path(directory)
            (plugin_root / "skills").mkdir()
            eval_root = plugin_root / "evals" / "captain"
            eval_root.mkdir(parents=True)
            (eval_root / "trigger-evals.json").write_text(
                json.dumps(
                    [
                        {"query": "Captain, route this.", "should_trigger": True},
                        {
                            "query": "Answer directly without routing.",
                            "should_trigger": False,
                        },
                    ]
                ),
                encoding="utf-8",
            )
            compact = case("compact", "route")
            compact["trace"] = "compact"
            (eval_root / "evals.json").write_text(
                json.dumps({"skill_name": "captain", "evals": [compact]}),
                encoding="utf-8",
            )

            problems = check_evals(catalog, plugin_root=plugin_root)

        messages = {problem.message for problem in problems}
        for scenario in (
            "captain-ambiguity",
            "captain-no-match",
            "captain-cycle",
            "captain-mutation",
        ):
            self.assertIn(f"Captain requires a {scenario} case", messages)
        self.assertIn("Captain requires a expanded trace case", messages)


if __name__ == "__main__":
    unittest.main()
