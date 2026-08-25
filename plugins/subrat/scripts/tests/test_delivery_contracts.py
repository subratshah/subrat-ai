from __future__ import annotations

import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def read(relative: str) -> str:
    return (PLUGIN_ROOT / relative).read_text(encoding="utf-8")


class DeliveryContractTests(unittest.TestCase):
    def test_ship_has_one_repair_and_no_external_delivery(self) -> None:
        contract = read("references/delivery-contract.md")
        ship = read("skills/ship/SKILL.md")
        self.assertIn("`repairBudget: 1`", contract)
        self.assertIn("make one repair pass", ship)
        self.assertIn("Do not amend, push, open pull requests", ship)

    def test_fleet_requires_independent_ship_tasks(self) -> None:
        fleet = read("skills/fleet/SKILL.md")
        self.assertIn("at least two useful tasks", fleet)
        self.assertIn("dependency-ready", fleet)
        self.assertIn("isolated Treehouse worktree", fleet)
        self.assertIn("Ship packet", fleet)

    def test_parallel_agents_preserves_fleet_coordinator_boundary(self) -> None:
        scheduler = read("skills/parallel-agents/SKILL.md")
        self.assertIn("stable task ID and dependencies", scheduler)
        self.assertIn("exactly one task owner", scheduler)
        self.assertIn("do not seek a duplicate user approval", scheduler)


if __name__ == "__main__":
    unittest.main()
