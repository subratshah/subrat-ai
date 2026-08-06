from __future__ import annotations

import argparse
import json
import sqlite3
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .models import CompatibilityReport, CoverageStatus, DoctorReport
from .source import ClaudeMemSource, SUPPORTED_SCHEMA, resolve_data_root


def inspect_source(data_root: Path) -> DoctorReport:
    try:
        source = ClaudeMemSource.open(data_root / "claude-mem.db")
        with source:
            adapter = source.compatibility()
            if not adapter.compatible:
                return DoctorReport(
                    1,
                    "blocked",
                    str(data_root),
                    adapter,
                    None,
                    (adapter.reason or "compatibility-failure",),
                )
            coverage = source.coverage()
    except OSError:
        return _unavailable(data_root, "source-unavailable")
    except sqlite3.Error:
        return _unavailable(data_root, "database-error")

    ready = coverage.status is CoverageStatus.READY
    return DoctorReport(
        1,
        "completed" if ready else "blocked",
        str(data_root),
        adapter,
        coverage,
        () if ready else ("no-generated-content",),
    )


def _unavailable(data_root: Path, reason: str) -> DoctorReport:
    return DoctorReport(
        1,
        "blocked",
        str(data_root),
        CompatibilityReport(SUPPORTED_SCHEMA, None, False, reason),
        None,
        (reason,),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="session-insights")
    subcommands = parser.add_subparsers(dest="command", required=True)
    doctor = subcommands.add_parser("doctor")
    doctor.add_argument("--data-dir", type=Path)
    doctor.add_argument("--json", action="store_true", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = inspect_source(resolve_data_root(explicit=args.data_dir))
    payload = asdict(report)
    if report.coverage is not None:
        payload["coverage"]["status"] = report.coverage.status.value
    print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
    return 0 if report.status == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
