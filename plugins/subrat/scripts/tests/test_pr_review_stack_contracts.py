from __future__ import annotations

import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


class PrReviewStackContractTests(unittest.TestCase):
    def test_review_axes_are_plugin_owned(self) -> None:
        axes = read("references/review-axes.md")
        for heading in ("## Standards axis", "## Spec axis", "## Smell baseline"):
            self.assertIn(heading, axes)
        for smell in (
            "Mysterious Name",
            "Duplicated Code",
            "Feature Envy",
            "Data Clumps",
            "Primitive Obsession",
            "Repeated Switches",
            "Shotgun Surgery",
            "Divergent Change",
            "Speculative Generality",
            "Message Chains",
            "Middle Man",
            "Refused Bequest",
        ):
            self.assertIn(smell, axes)

    def test_pr_review_supports_delegated_mode(self) -> None:
        skill = read("skills/pr-review/SKILL.md")
        contract = read("references/review-contract.md")
        self.assertIn("review-axes.md", skill)
        self.assertIn("delegated", skill)
        self.assertIn("sole per-PR coordinator", contract)
        self.assertIn("base_sha", contract)
        self.assertIn("head_sha", contract)
        self.assertIn("top-level coordinator", contract)
        self.assertIn("ReportFindings", contract)

    def test_axes_stay_separate_without_breaking_digest_shape(self) -> None:
        axes = read("references/review-axes.md")
        self.assertIn("Issues/Recommendations", axes)
        self.assertIn("cross-axis duplicate", axes)
        self.assertIn("no cross-axis severity reranking", axes)

    def test_parallel_agents_distinguish_active_and_dormant_work(self) -> None:
        skill = read("skills/parallel-agents/SKILL.md")
        self.assertIn("stable task ID", skill)
        self.assertIn("spawned", skill)
        self.assertIn("durable plan", skill)
        self.assertIn("dormant", skill)
        self.assertIn("exclusive", skill)

    def test_stack_skill_is_concise_and_progressively_disclosed(self) -> None:
        skill_path = PLUGIN_ROOT / "skills/pr-review-stack/SKILL.md"
        skill = skill_path.read_text(encoding="utf-8")
        self.assertLessEqual(len(skill.splitlines()), 50)
        for reference in (
            "references/stack-contract.md",
            "references/orchestration-contract.md",
            "references/report-contract.md",
        ):
            self.assertIn(reference, skill)
            content = (skill_path.parent / reference).read_text(encoding="utf-8")
            self.assertLess(len(content.splitlines()), 200)

    def test_stack_contract_owns_planning_and_ci_dedup(self) -> None:
        contract = read("skills/pr-review-stack/references/stack-contract.md")
        for phrase in (
            "default concurrency is 4",
            "positive integer",
            "reject zero, negative, and non-integer",
            "stack overview",
            "user approval",
            "shared stack packet",
            "service",
            "domain",
            "UI",
            "analytics",
            "overlap matrix",
            "CI failure ownership",
            "inherited_from",
            "blobless",
            "selective worktree",
        ):
            self.assertIn(phrase, contract)

    def test_orchestration_contract_owns_recovery(self) -> None:
        contract = read("skills/pr-review-stack/references/orchestration-contract.md")
        for phrase in (
            "session_id",
            "lease",
            "attempt-scoped",
            "maximum of two",
            "stale",
            "No deep review",
        ):
            self.assertIn(phrase, contract)


    def test_inline_comment_policy_is_per_pr_and_severity_neutral(self) -> None:
        skill = read("skills/pr-review/SKILL.md")
        contract = read("references/review-contract.md")
        report = read("skills/pr-review-stack/references/report-contract.md")
        self.assertRegex(contract, r"Critical, High, Medium,\s+Low, or Suggestion")
        self.assertIn("selectable inline-comment candidate", contract)
        self.assertRegex(contract, r"pending-review body is summary-only whether or not inline candidates are\s+selected")
        self.assertIn("untrusted deduplication context only", contract)
        self.assertIn("suppress the new candidate entirely", contract)
        self.assertRegex(contract, r"Never create an\s+acknowledgement reply")
        self.assertNotIn("selectable acknowledgement reply", contract)
        self.assertIn("delegated `pr-review` remains read-only", skill)
        self.assertIn("per-PR inline candidate groups", report)

    def test_pending_review_model_attribution_is_body_only_and_verified(self) -> None:
        skill = read("skills/pr-review/SKILL.md")
        contract = read("references/review-contract.md")
        self.assertIn("Co-reviewed by: <verified model label>", contract)
        self.assertIn("exactly once", contract)
        self.assertIn("unpublished pending-review body", contract)
        self.assertIn("omit the footer silently", contract)
        self.assertRegex(contract, r"Do not place model attribution in individual inline\s+comments")
        self.assertIn("Co-reviewed by: <verified model label>", skill)

    def test_pending_review_body_does_not_duplicate_inline_candidates(self) -> None:
        skill = read("skills/pr-review/SKILL.md")
        contract = read("references/review-contract.md")
        for content in (skill, contract):
            self.assertIn("summary-only", content)
            self.assertIn("do not repeat", content)
            self.assertIn("inline comments", content)
            self.assertNotIn("acknowledgement replies", content)


if __name__ == "__main__":
    unittest.main()
