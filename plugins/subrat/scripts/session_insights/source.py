import json
import os
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from types import TracebackType

from .models import CompatibilityReport, CoverageReport, CoverageStatus


SETTINGS_KEY = "CLAUDE_MEM_DATA_DIR"
SUPPORTED_SCHEMA = 40
REQUIRED_COLUMNS = {
    "schema_versions": {"version"},
    "sdk_sessions": {
        "id",
        "content_session_id",
        "memory_session_id",
        "project",
        "platform_source",
        "status",
    },
    "user_prompts": {"session_db_id"},
    "observations": {"memory_session_id"},
    "session_summaries": {"memory_session_id"},
}


def resolve_data_root(
    *,
    explicit: Path | None = None,
    environ: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    if explicit is not None:
        return explicit.expanduser()
    environment = os.environ if environ is None else environ
    configured = environment.get(SETTINGS_KEY)
    if configured:
        return Path(configured).expanduser()
    resolved_home = Path.home() if home is None else home
    settings_path = resolved_home / ".claude-mem" / "settings.json"
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        settings = {}
    if not isinstance(settings, dict):
        settings = {}
    redirected = settings.get(SETTINGS_KEY)
    return Path(redirected).expanduser() if redirected else resolved_home / ".claude-mem"


class ClaudeMemSource:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    @classmethod
    def open(cls, db_path: Path) -> "ClaudeMemSource":
        resolved = db_path.expanduser().resolve(strict=True)
        connection = sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True)
        connection.execute("PRAGMA query_only=ON")
        connection.row_factory = sqlite3.Row
        return cls(connection)

    def compatibility(self) -> CompatibilityReport:
        tables = {
            row["name"]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_schema WHERE type = 'table'"
            )
        }
        if "schema_versions" not in tables:
            return CompatibilityReport(SUPPORTED_SCHEMA, None, False, "missing-table")

        schema_columns = self._columns("schema_versions")
        if "version" not in schema_columns:
            return CompatibilityReport(SUPPORTED_SCHEMA, None, False, "missing-column")

        detected_schema = self.connection.execute(
            "SELECT MAX(version) FROM schema_versions"
        ).fetchone()[0]
        if detected_schema != SUPPORTED_SCHEMA:
            return CompatibilityReport(
                SUPPORTED_SCHEMA, detected_schema, False, "unsupported-schema"
            )

        for table, required in REQUIRED_COLUMNS.items():
            if table not in tables:
                return CompatibilityReport(
                    SUPPORTED_SCHEMA, detected_schema, False, "missing-table"
                )
            if not required <= self._columns(table):
                return CompatibilityReport(
                    SUPPORTED_SCHEMA, detected_schema, False, "missing-column"
                )
        return CompatibilityReport(SUPPORTED_SCHEMA, detected_schema, True, None)

    def coverage(self) -> CoverageReport:
        compatibility = self.compatibility()
        if not compatibility.compatible:
            raise RuntimeError(
                f"incompatible claude-mem source: {compatibility.reason}"
            )
        row = self.connection.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM sdk_sessions WHERE status = 'completed')
                AS completed_sessions,
              (SELECT COUNT(*) FROM user_prompts) AS prompts,
              (SELECT COUNT(*) FROM observations) AS observations,
              (SELECT COUNT(*) FROM session_summaries) AS summaries,
              (
                SELECT COUNT(DISTINCT s.id)
                FROM sdk_sessions AS s
                WHERE s.status = 'completed'
                  AND (
                    EXISTS (
                      SELECT 1 FROM observations AS o
                      WHERE o.memory_session_id = s.memory_session_id
                    )
                    OR EXISTS (
                      SELECT 1 FROM session_summaries AS m
                      WHERE m.memory_session_id = s.memory_session_id
                    )
                  )
              ) AS sessions_with_generated_content
            """
        ).fetchone()
        generated = row["sessions_with_generated_content"]
        return CoverageReport(
            completed_sessions=row["completed_sessions"],
            prompts=row["prompts"],
            observations=row["observations"],
            summaries=row["summaries"],
            sessions_with_generated_content=generated,
            status=CoverageStatus.READY if generated > 0 else CoverageStatus.BLOCKED,
        )

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "ClaudeMemSource":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _columns(self, table: str) -> set[str]:
        return {
            row["name"]
            for row in self.connection.execute(f'PRAGMA table_info("{table}")')
        }
