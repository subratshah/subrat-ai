from dataclasses import dataclass
from enum import Enum
from typing import Literal


class CoverageStatus(str, Enum):
    READY = "ready"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class CompatibilityReport:
    supported_schema: int
    detected_schema: int | None
    compatible: bool
    reason: str | None


@dataclass(frozen=True)
class CoverageReport:
    completed_sessions: int
    prompts: int
    observations: int
    summaries: int
    sessions_with_generated_content: int
    status: CoverageStatus


@dataclass(frozen=True)
class DoctorReport:
    schema_version: int
    status: Literal["completed", "blocked"]
    data_root: str
    adapter: CompatibilityReport
    coverage: CoverageReport | None
    limitations: tuple[str, ...]
