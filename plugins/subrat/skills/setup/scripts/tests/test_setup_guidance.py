from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "setup-guidance.sh"


class SetupGuidanceTests(unittest.TestCase):
    def run_setup(self, home: Path, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            env={**os.environ, "HOME": str(home)},
            text=True,
            capture_output=True,
            cwd=cwd,
        )

    def test_install_backs_up_existing_files_and_restore_recovers_them(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            plugin = root / "plugin"
            plugin.mkdir()
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")
            existing = home / ".codex" / "AGENTS.md"
            existing.parent.mkdir(parents=True)
            existing.write_text("previous\n", encoding="utf-8")

            result = self.run_setup(home, "install", str(plugin), "2026-08-06", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertTrue(existing.is_symlink())
            self.assertEqual("../.agents/AGENTS.md", os.readlink(existing))
            backup = Path(f"{existing}.backup-2026-08-06")
            self.assertEqual("previous\n", backup.read_text(encoding="utf-8"))

            result = self.run_setup(home, "restore", str(plugin), "2026-08-06", "--approved")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertFalse(existing.is_symlink())
            self.assertEqual("previous\n", existing.read_text(encoding="utf-8"))

    def test_second_install_uses_numbered_backup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            plugin = root / "plugin"
            plugin.mkdir()
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")
            target = home / ".agents" / "AGENTS.md"
            target.parent.mkdir(parents=True)
            target.write_text("one\n", encoding="utf-8")
            self.assertEqual(0, self.run_setup(home, "install", str(plugin), "2026-08-06", "--approved").returncode)
            target.unlink()
            target.write_text("two\n", encoding="utf-8")
            self.assertEqual(0, self.run_setup(home, "install", str(plugin), "2026-08-06", "--approved").returncode)
            self.assertTrue(Path(f"{target}.backup-2026-08-06-2").exists())

    def test_install_resolves_relative_plugin_root_before_linking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            plugin = root / "plugin"
            plugin.mkdir()
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")

            result = self.run_setup(home, "install", "plugin", "2026-08-06", "--approved", cwd=root)

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(str((plugin / "AGENTS.user.md").resolve()), os.readlink(home / ".agents" / "AGENTS.md"))
            self.assertEqual(
                str((plugin / "references" / "agent-artifacts.md").resolve()),
                os.readlink(home / ".agents" / "references" / "agent-artifacts.md"),
            )

    def test_host_status_reports_live_local_routes_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            plugin = root / "plugin"
            (plugin / ".plugin").mkdir(parents=True)
            (plugin / "skills" / "setup").mkdir(parents=True)
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")
            (plugin / ".plugin" / "plugin.json").write_text("{}\n", encoding="utf-8")
            (plugin / "skills" / "setup" / "SKILL.md").write_text("---\nname: setup\ndescription: setup\n---\n", encoding="utf-8")

            result = subprocess.run(
                ["/bin/bash", str(SCRIPT), "host-status", str(plugin)],
                env={**os.environ, "HOME": str(home), "PATH": ""},
                text=True,
                capture_output=True,
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("claude=missing", result.stdout)
            self.assertIn("cursor_local=local plugin link", result.stdout)
            self.assertNotIn(str(home / ".cursor" / "skills"), result.stdout)
            self.assertFalse(home.exists())

    def test_catalog_actions_are_not_setup_commands(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / "home"

            for action in ("catalog-status", "catalog-sync"):
                result = self.run_setup(home, action, "unused", "--approved")
                self.assertEqual(64, result.returncode)
                self.assertIn("Usage:", result.stderr)
                self.assertNotIn("catalog-status", result.stderr)
                self.assertNotIn("catalog-sync", result.stderr)

            self.assertFalse(home.exists())

    def test_local_hosts_installs_claude_and_codex_from_local_marketplace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            repository = root / "repo"
            plugin = repository / "plugins" / "subrat"
            tools = root / "tools"
            log = root / "hosts.log"
            (plugin / ".plugin").mkdir(parents=True)
            (plugin / "skills" / "setup").mkdir(parents=True)
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")
            (plugin / ".plugin" / "plugin.json").write_text("{}\n", encoding="utf-8")
            (plugin / "skills" / "setup" / "SKILL.md").write_text("---\nname: setup\ndescription: setup\n---\n", encoding="utf-8")
            tools.mkdir()
            codex = tools / "codex"
            codex.write_text(
                "#!/bin/sh\nprintf '%s %s\\n' \"$(basename \"$0\")\" \"$*\" >> \"$HOST_LOG\"\n",
                encoding="utf-8",
            )
            codex.chmod(0o755)
            claude = tools / "claude"
            claude.write_text(
                "#!/bin/sh\n"
                "printf '%s %s\\n' \"$(basename \"$0\")\" \"$*\" >> \"$HOST_LOG\"\n"
                "case \"$*\" in\n"
                "  'plugin list --json') printf '[]\\n' ;;\n"
                "esac\n",
                encoding="utf-8",
            )
            claude.chmod(0o755)

            result = subprocess.run(
                ["/bin/bash", str(SCRIPT), "local-hosts", str(plugin), "2026-08-07", "--approved"],
                env={
                    **os.environ,
                    "HOME": str(home),
                    "HOST_LOG": str(log),
                    "PATH": f"{tools}:/usr/bin:/bin",
                },
                text=True,
                capture_output=True,
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(str(plugin.resolve()), os.readlink(home / ".cursor" / "plugins" / "local" / "subrat"))
            self.assertEqual(str(repository.resolve()), os.readlink(home / ".agents" / "marketplaces" / "subrat-ai"))
            self.assertFalse((home / ".cursor" / "skills").exists())
            self.assertFalse((home / ".agents" / "skills").exists())
            self.assertEqual(
                [
                    "claude plugin marketplace list",
                    f"claude plugin marketplace add --scope user {home / '.agents' / 'marketplaces' / 'subrat-ai'}",
                    "claude plugin list --json",
                    "claude plugin install --scope user subrat@subrat-ai",
                    "codex plugin list",
                    "codex plugin add subrat@subrat-ai --json",
                ],
                log.read_text(encoding="utf-8").splitlines(),
            )

    def test_local_hosts_refuses_non_local_claude_marketplace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            plugin = root / "repo" / "plugins" / "subrat"
            tools = root / "tools"
            (plugin / ".plugin").mkdir(parents=True)
            (plugin / "AGENTS.user.md").write_text("guidance\n", encoding="utf-8")
            (plugin / "references").mkdir()
            (plugin / "references" / "agent-artifacts.md").write_text("artifacts\n", encoding="utf-8")
            (plugin / ".plugin" / "plugin.json").write_text("{}\n", encoding="utf-8")
            tools.mkdir()
            claude = tools / "claude"
            claude.write_text(
                "#!/bin/sh\n"
                "if [ \"$*\" = 'plugin marketplace list' ]; then\n"
                "  printf 'subrat-ai\\n  Source: GitHub (someone/else)\\n'\n"
                "fi\n",
                encoding="utf-8",
            )
            claude.chmod(0o755)

            result = subprocess.run(
                ["/bin/bash", str(SCRIPT), "local-hosts", str(plugin), "2026-08-07", "--approved"],
                env={**os.environ, "HOME": str(home), "PATH": f"{tools}:/usr/bin:/bin"},
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("refusing to replace non-local Claude marketplace", result.stderr)

if __name__ == "__main__":
    unittest.main()
