import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "agent-init.sh"

class AgentInitTests(unittest.TestCase):
    def run_it(self, *args):
        return subprocess.run(["bash", str(SCRIPT), *map(str, args)], text=True, capture_output=True)

    def setup_repo(self, root):
        draft = root / "draft.md"
        draft.write_text("# Project\n\nRun `make test`.\n", encoding="utf-8")
        repo = root / "repo"
        repo.mkdir()
        return repo, draft

    def test_clean_topology_and_idempotency(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            result = self.run_it("install", repo, draft, "2026-08-24", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(draft.read_text(), (repo / "AGENTS.md").read_text())
            self.assertEqual("AGENTS.md", os.readlink(repo / "CLAUDE.md"))
            self.assertEqual("../AGENTS.md", os.readlink(repo / ".github/copilot-instructions.md"))
            before = sorted((repo / ".agents").rglob("*"))
            result = self.run_it("install", repo, draft, "2026-08-24", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(before, sorted((repo / ".agents").rglob("*")))

    def test_conflict_backup_and_cursor_migration(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            (repo / ".cursorrules").write_text("old\n", encoding="utf-8")
            result = self.run_it("install", repo, draft, "2026-08-24", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            backups = list((repo / ".agents/agent-init-backups").rglob(".cursorrules"))
            self.assertEqual(1, len(backups))
            self.assertEqual("old\n", backups[0].read_text())
            self.assertEqual("AGENTS.md", os.readlink(repo / ".cursorrules"))

    def test_preflight_failure_does_not_mutate(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            (repo / "CLAUDE.md").mkdir()
            result = self.run_it("install", repo, draft, "2026-08-24", "--approved")
            self.assertNotEqual(0, result.returncode)
            self.assertTrue((repo / "CLAUDE.md").is_dir())
            self.assertFalse((repo / "AGENTS.md").exists())

    def test_invalid_draft_and_missing_approval(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            bad = Path(d) / "bad"
            bad.write_text("token: abc\n", encoding="utf-8")
            self.assertNotEqual(0, self.run_it("plan", repo, bad, "2026-08-24").returncode)
            self.assertNotEqual(0, self.run_it("install", repo, draft, "2026-08-24").returncode)

    def test_rejects_filesystem_root(self):
        with tempfile.TemporaryDirectory() as d:
            draft = Path(d) / "draft.md"
            draft.write_text("# Project\n", encoding="utf-8")
            result = self.run_it("plan", "/", draft, "2026-08-24")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("filesystem root", result.stderr)

    def test_rejects_invalid_calendar_date(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            result = self.run_it("plan", repo, draft, "2026-99-99")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("valid calendar date", result.stderr)

    def test_replaces_canonical_agents_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            repo, draft = self.setup_repo(Path(d))
            external = Path(d) / "external.md"
            external.write_text(draft.read_text(), encoding="utf-8")
            (repo / "AGENTS.md").symlink_to(external)
            result = self.run_it("install", repo, draft, "2026-08-24", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertFalse((repo / "AGENTS.md").is_symlink())
            self.assertEqual(draft.read_text(), (repo / "AGENTS.md").read_text())
            self.assertEqual(external.read_text(), next((repo / ".agents/agent-init-backups").rglob("AGENTS.md")).read_text())

    def test_rejects_symlinked_backup_directory(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            repo, draft = self.setup_repo(root)
            outside = root / "outside"
            outside.mkdir()
            (repo / ".agents").symlink_to(outside, target_is_directory=True)
            result = self.run_it("plan", repo, draft, "2026-08-24")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("symlinked .agents", result.stderr)

if __name__ == "__main__":
    unittest.main()
