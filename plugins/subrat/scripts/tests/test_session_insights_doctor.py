from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "session-insights"
sys.path.insert(0, str(SCRIPT_ROOT))

from session_insights import DoctorReport  # noqa: E402,F401


class SessionInsightsDoctorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.ready_data_root = self.create_data_root("ready", "claude-mem-13.11.0.sql")
        self.empty_data_root = self.create_data_root("empty", "claude-mem-13.11.0.sql")
        self.unsupported_data_root = self.create_data_root(
            "unsupported", "claude-mem-unsupported.sql"
        )
        self.missing_data_root = self.root / "missing"
        self.missing_data_root.mkdir()
        with closing(
            sqlite3.connect(self.empty_data_root / "claude-mem.db")
        ) as connection, connection:
            connection.execute("DELETE FROM observations")
            connection.execute("DELETE FROM session_summaries")

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_data_root(self, name: str, fixture: str) -> Path:
        data_root = self.root / name
        data_root.mkdir()
        with closing(sqlite3.connect(data_root / "claude-mem.db")) as connection, connection:
            connection.executescript(
                (FIXTURE_ROOT / fixture).read_text(encoding="utf-8")
            )
            if fixture == "claude-mem-13.11.0.sql":
                connection.execute(
                    "UPDATE user_prompts SET prompt_text = ?",
                    ("SECRET_PROMPT_BODY",),
                )
                connection.execute(
                    "UPDATE observations SET text = ?",
                    ("SECRET_OBSERVATION_BODY",),
                )
                connection.execute(
                    "UPDATE session_summaries SET learned = ?",
                    ("SECRET_SUMMARY_BODY",),
                )
        return data_root

    def run_doctor(self, data_root: Path) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(SCRIPT_ROOT)
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "session_insights.cli",
                "doctor",
                "--data-dir",
                str(data_root),
                "--json",
            ],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )

    def assert_contract(self, payload: dict[str, object]) -> None:
        self.assertEqual(
            {"schema_version", "status", "data_root", "adapter", "coverage", "limitations"},
            set(payload),
        )
        self.assertEqual(
            {"supported_schema", "detected_schema", "compatible", "reason"},
            set(payload["adapter"]),
        )

    def assert_safe_output(self, completed: subprocess.CompletedProcess[str]) -> None:
        output = completed.stdout + completed.stderr
        for secret in (
            "SECRET_PROMPT_BODY",
            "SECRET_OBSERVATION_BODY",
            "SECRET_SUMMARY_BODY",
            "settings-body",
            "credential",
            "Traceback",
        ):
            self.assertNotIn(secret, output)

    def test_ready_source_is_completed(self) -> None:
        completed = self.run_doctor(self.ready_data_root)
        self.assertEqual(0, completed.returncode)
        payload = json.loads(completed.stdout)
        self.assert_contract(payload)
        self.assertEqual(1, payload["schema_version"])
        self.assertEqual("completed", payload["status"])
        self.assertEqual(str(self.ready_data_root), payload["data_root"])
        self.assertTrue(payload["adapter"]["compatible"])
        self.assertEqual(
            {
                "completed_sessions",
                "prompts",
                "observations",
                "summaries",
                "sessions_with_generated_content",
                "status",
            },
            set(payload["coverage"]),
        )
        self.assertEqual("ready", payload["coverage"]["status"])
        self.assertEqual([], payload["limitations"])
        self.assert_safe_output(completed)

    def test_compatible_empty_source_is_blocked(self) -> None:
        completed = self.run_doctor(self.empty_data_root)
        self.assertEqual(2, completed.returncode)
        payload = json.loads(completed.stdout)
        self.assert_contract(payload)
        self.assertEqual(1, payload["schema_version"])
        self.assertEqual("blocked", payload["status"])
        self.assertTrue(payload["adapter"]["compatible"])
        self.assertEqual("blocked", payload["coverage"]["status"])
        self.assertEqual(0, payload["coverage"]["sessions_with_generated_content"])
        self.assertIn("no-generated-content", payload["limitations"])
        self.assert_safe_output(completed)

    def test_unsupported_source_is_blocked(self) -> None:
        completed = self.run_doctor(self.unsupported_data_root)
        self.assertEqual(2, completed.returncode)
        payload = json.loads(completed.stdout)
        self.assert_contract(payload)
        self.assertFalse(payload["adapter"]["compatible"])
        self.assertEqual("unsupported-schema", payload["adapter"]["reason"])
        self.assertIsNone(payload["coverage"])
        self.assertEqual(["unsupported-schema"], payload["limitations"])
        self.assert_safe_output(completed)

    def test_missing_database_is_blocked_with_safe_reason(self) -> None:
        completed = self.run_doctor(self.missing_data_root)
        self.assertEqual(2, completed.returncode)
        payload = json.loads(completed.stdout)
        self.assert_contract(payload)
        self.assertFalse(payload["adapter"]["compatible"])
        self.assertEqual("source-unavailable", payload["adapter"]["reason"])
        self.assertIsNone(payload["coverage"])
        self.assertEqual(["source-unavailable"], payload["limitations"])
        self.assert_safe_output(completed)


if __name__ == "__main__":
    unittest.main()
