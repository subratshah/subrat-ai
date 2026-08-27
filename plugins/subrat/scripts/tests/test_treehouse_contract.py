from __future__ import annotations

import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]


class TreehouseContractTests(unittest.TestCase):
    def test_acquire_uses_root_pool_and_verified_shared_agents(self) -> None:
        skill = (PLUGIN_ROOT / "skills/treehouse/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`<primary-repo>/.worktree/pool-state.json`", skill)
        self.assertIn("`<primary-repo>/.worktree/trunk-N`", skill)
        self.assertIn("symlink to `<primary-repo>/.agents`", skill)
        self.assertIn("real file, a real directory, or contains unverified user-owned data", skill)


if __name__ == "__main__":
    unittest.main()
