from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "session-insights"
sys.path.insert(0, str(SCRIPT_ROOT))

from session_insights import ClaudeMemSource, CoverageStatus, resolve_data_root


class DataRootResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.home = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write_settings(self, settings: dict[str, str]) -> None:
        settings_path = self.home / ".claude-mem" / "settings.json"
        settings_path.parent.mkdir()
        settings_path.write_text(json.dumps(settings), encoding="utf-8")

    def write_raw_settings(self, contents: str) -> None:
        settings_path = self.home / ".claude-mem" / "settings.json"
        settings_path.parent.mkdir()
        settings_path.write_text(contents, encoding="utf-8")

    def test_explicit_path_wins(self) -> None:
        resolved = resolve_data_root(
            explicit=Path("/explicit/memory"),
            environ={"CLAUDE_MEM_DATA_DIR": "/environment/memory"},
            home=Path("/home/example"),
        )
        self.assertEqual(Path("/explicit/memory"), resolved)

    def test_environment_wins_over_settings(self) -> None:
        self.write_settings({"CLAUDE_MEM_DATA_DIR": "/settings/memory"})
        resolved = resolve_data_root(
            environ={"CLAUDE_MEM_DATA_DIR": "/environment/memory"},
            home=self.home,
        )
        self.assertEqual(Path("/environment/memory"), resolved)

    def test_settings_redirects_default_directory(self) -> None:
        self.write_settings({"CLAUDE_MEM_DATA_DIR": "/shared/memory"})
        self.assertEqual(
            Path("/shared/memory"),
            resolve_data_root(environ={}, home=self.home),
        )

    def test_missing_or_malformed_settings_uses_dot_claude_mem(self) -> None:
        self.write_raw_settings("not json")
        self.assertEqual(
            self.home / ".claude-mem",
            resolve_data_root(environ={}, home=self.home),
        )

    def test_non_object_settings_uses_dot_claude_mem(self) -> None:
        self.write_raw_settings("[]")
        self.assertEqual(
            self.home / ".claude-mem",
            resolve_data_root(environ={}, home=self.home),
        )


class ClaudeMemSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.supported_db = self.create_database("claude-mem-13.11.0.sql")
        self.unsupported_db = self.create_database("claude-mem-unsupported.sql")

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_database(self, fixture: str, name: str | None = None) -> Path:
        database = self.root / (name or f"{fixture}.db")
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.executescript(
                (FIXTURE_ROOT / fixture).read_text(encoding="utf-8")
            )
        return database

    def test_schema_40_with_required_columns_is_compatible(self) -> None:
        with ClaudeMemSource.open(self.supported_db) as source:
            report = source.compatibility()
        self.assertTrue(report.compatible)
        self.assertEqual(40, report.detected_schema)

    def test_schema_41_fails_closed_even_with_matching_columns(self) -> None:
        with ClaudeMemSource.open(self.unsupported_db) as source:
            report = source.compatibility()
        self.assertFalse(report.compatible)
        self.assertEqual("unsupported-schema", report.reason)

    def test_schema_40_missing_required_column_is_incompatible(self) -> None:
        database = self.create_database("claude-mem-13.11.0.sql", "missing.db")
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("ALTER TABLE sdk_sessions DROP COLUMN platform_source")
        with ClaudeMemSource.open(database) as source:
            report = source.compatibility()
        self.assertFalse(report.compatible)
        self.assertEqual("missing-column", report.reason)

    def test_schema_40_missing_required_table_is_incompatible(self) -> None:
        database = self.create_database("claude-mem-13.11.0.sql", "missing-table.db")
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("DROP TABLE observations")
        with ClaudeMemSource.open(database) as source:
            report = source.compatibility()
        self.assertFalse(report.compatible)
        self.assertEqual("missing-table", report.reason)

    def test_missing_database_is_rejected(self) -> None:
        with self.assertRaises(FileNotFoundError):
            ClaudeMemSource.open(self.root / "missing.db")

    def test_coverage_counts_distinct_sessions_with_generated_content(self) -> None:
        with ClaudeMemSource.open(self.supported_db) as source:
            report = source.coverage()
        self.assertEqual(3, report.completed_sessions)
        self.assertEqual(1, report.prompts)
        self.assertEqual(1, report.observations)
        self.assertEqual(1, report.summaries)
        self.assertEqual(2, report.sessions_with_generated_content)
        self.assertEqual(CoverageStatus.READY, report.status)

    def test_compatible_source_without_generated_content_is_blocked(self) -> None:
        with closing(sqlite3.connect(self.supported_db)) as connection, connection:
            connection.execute("DELETE FROM observations")
            connection.execute("DELETE FROM session_summaries")
        with ClaudeMemSource.open(self.supported_db) as source:
            report = source.coverage()
        self.assertEqual(0, report.sessions_with_generated_content)
        self.assertEqual(CoverageStatus.BLOCKED, report.status)

    def test_compatibility_and_coverage_do_not_read_content_columns(self) -> None:
        forbidden = {
            ("user_prompts", "prompt_text"),
            ("observations", "text"),
            ("session_summaries", "learned"),
        }

        def deny_content_reads(
            action: int,
            table: str | None,
            column: str | None,
            _database: str | None,
            _trigger: str | None,
        ) -> int:
            if action == sqlite3.SQLITE_READ and (table, column) in forbidden:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        with ClaudeMemSource.open(self.supported_db) as source:
            source.connection.set_authorizer(deny_content_reads)
            self.assertTrue(source.compatibility().compatible)
            self.assertEqual(CoverageStatus.READY, source.coverage().status)

    def test_incompatible_source_rejects_coverage(self) -> None:
        with ClaudeMemSource.open(self.unsupported_db) as source:
            with self.assertRaises(RuntimeError):
                source.coverage()

    def test_source_connection_rejects_writes(self) -> None:
        with ClaudeMemSource.open(self.supported_db) as source:
            with self.assertRaises(sqlite3.OperationalError):
                source.connection.execute("DELETE FROM sdk_sessions")


if __name__ == "__main__":
    unittest.main()
