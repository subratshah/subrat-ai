from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[4]
NEUTRAL_GUIDANCE = REPO_ROOT / "plugins" / "subrat" / "AGENTS.user.md"
FORBIDDEN_NEUTRAL_TOKENS = (
    "~/.claude/projects/",
    "Use `/clear`",
    "primary Claude agent",
)


def bullets(path: Path) -> set[str]:
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("-")}


class GuidanceTopologyTests(unittest.TestCase):
    def test_user_guidance_is_neutral_without_an_active_host_overlay(self) -> None:
        neutral = NEUTRAL_GUIDANCE.read_text(encoding="utf-8")
        for token in FORBIDDEN_NEUTRAL_TOKENS:
            self.assertNotIn(token, neutral)
        self.assertFalse((REPO_ROOT / "config" / "agent-guidance" / "hosts" / "claude.md").exists())

    def test_project_guidance_does_not_duplicate_user_guidance(self) -> None:
        self.assertEqual(set(), bullets(REPO_ROOT / "AGENTS.md") & bullets(NEUTRAL_GUIDANCE))


if __name__ == "__main__":
    unittest.main()
