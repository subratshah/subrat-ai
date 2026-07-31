#!/usr/bin/env python3
"""Atomic, owner-safe refresh lock for project-tracker."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
from uuid import uuid4

STALE_AFTER_SECONDS = 30 * 60
_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass(frozen=True)
class LockResult:
    status: str
    owner_token: str | None
    started_at: str | None
    message: str

    def to_dict(self) -> dict[str, str | None]:
        return asdict(self)


def _lock_dir(cache_dir: Path, slug: str) -> Path:
    if not _SLUG.fullmatch(slug):
        raise ValueError("slug must be normalized kebab-case")
    return cache_dir / "refresh.lock"


def _owner_file(lock_dir: Path) -> Path:
    return lock_dir / "owner.json"


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return value.astimezone(timezone.utc)


def _read_owner(lock_dir: Path) -> dict[str, str]:
    payload = json.loads(_owner_file(lock_dir).read_text(encoding="utf-8"))
    required = {"ownerToken", "slug", "startedAt"}
    if not required.issubset(payload):
        raise ValueError("lock owner metadata is incomplete")
    return payload


def _same_owner(left: dict[str, str], right: dict[str, str]) -> bool:
    return all(left[key] == right[key] for key in ("ownerToken", "slug", "startedAt"))


def _move_to_quarantine(lock_dir: Path) -> Path:
    """Atomically detach one lock generation into a uniquely named directory."""
    quarantine = lock_dir.parent / f".refresh.lock.quarantine-{uuid4().hex}"
    lock_dir.rename(quarantine)
    return quarantine


def _restore_quarantine(quarantine: Path, lock_dir: Path) -> bool:
    """Restore a raced lock without replacing a newer canonical lock."""
    try:
        os.rename(quarantine, lock_dir)
    except (FileExistsError, OSError):
        return False
    return True


def _quarantine_owned_lock(
    lock_dir: Path,
    expected_owner: dict[str, str],
) -> tuple[str, Path | None, dict[str, str] | None]:
    """Move and verify one lock generation before its caller may delete it.

    The post-move verification closes the check-then-delete race: if another
    generation replaced the observed lock before the rename, that generation
    is restored (or preserved in quarantine when a canonical lock already
    exists) and is never deleted.
    """
    try:
        quarantine = _move_to_quarantine(lock_dir)
    except FileNotFoundError:
        return "race-lost", None, None

    try:
        moved_owner = _read_owner(quarantine)
    except (OSError, ValueError, json.JSONDecodeError):
        restored = _restore_quarantine(quarantine, lock_dir)
        return ("race-restored" if restored else "race-preserved"), None, None

    if not _same_owner(expected_owner, moved_owner):
        restored = _restore_quarantine(quarantine, lock_dir)
        return (
            "owner-changed-restored" if restored else "owner-changed-preserved",
            None,
            moved_owner,
        )
    return "verified", quarantine, moved_owner


def acquire_lock(cache_dir: Path, slug: str, owner_token: str, now: datetime) -> LockResult:
    if not owner_token:
        raise ValueError("owner_token is required")
    lock_dir = _lock_dir(cache_dir, slug)
    cache_dir.mkdir(parents=True, exist_ok=True)
    try:
        lock_dir.mkdir(exist_ok=False)
    except FileExistsError:
        try:
            owner = _read_owner(lock_dir)
        except (OSError, ValueError, json.JSONDecodeError):
            return LockResult(
                "busy",
                None,
                None,
                "A refresh lock is being initialized; use the current cache.",
            )
        started = datetime.fromisoformat(owner["startedAt"].replace("Z", "+00:00"))
        age = (_utc(now) - started.astimezone(timezone.utc)).total_seconds()
        status = "stale-confirmation-required" if age >= STALE_AFTER_SECONDS else "busy"
        message = (
            "Stale lock detected; preview recovery and obtain confirmation."
            if status == "stale-confirmation-required"
            else "A refresh is already active; use the current cache."
        )
        return LockResult(status, owner["ownerToken"], owner["startedAt"], message)

    started_at = _utc(now).isoformat().replace("+00:00", "Z")
    try:
        temporary_owner = lock_dir / "owner.json.tmp"
        temporary_owner.write_text(
            json.dumps(
                {"ownerToken": owner_token, "slug": slug, "startedAt": started_at},
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        temporary_owner.replace(_owner_file(lock_dir))
    except OSError:
        shutil.rmtree(lock_dir, ignore_errors=True)
        raise
    return LockResult("acquired", owner_token, started_at, "Refresh lock acquired.")


def recover_stale_lock(
    cache_dir: Path,
    observed_owner_token: str,
    replacement_owner_token: str,
    now: datetime,
) -> LockResult:
    lock_dir = cache_dir / "refresh.lock"
    try:
        owner = _read_owner(lock_dir)
    except FileNotFoundError:
        return LockResult("race-lost", None, None, "Lock changed before stale recovery.")
    if owner["ownerToken"] != observed_owner_token:
        return LockResult("owner-changed", owner["ownerToken"], owner["startedAt"], "Lock owner changed.")
    started = datetime.fromisoformat(owner["startedAt"].replace("Z", "+00:00"))
    if (_utc(now) - started.astimezone(timezone.utc)).total_seconds() < STALE_AFTER_SECONDS:
        return LockResult("not-stale", owner["ownerToken"], owner["startedAt"], "Lock is still fresh.")
    quarantine_status, quarantine, moved_owner = _quarantine_owned_lock(lock_dir, owner)
    if quarantine_status != "verified":
        current = moved_owner or owner
        return LockResult(
            quarantine_status,
            current.get("ownerToken"),
            current.get("startedAt"),
            "Lock changed during stale recovery; no lock generation was deleted.",
        )
    assert quarantine is not None
    shutil.rmtree(quarantine)
    return acquire_lock(cache_dir, owner["slug"], replacement_owner_token, now)


def release_lock(cache_dir: Path, owner_token: str) -> LockResult:
    lock_dir = cache_dir / "refresh.lock"
    if not lock_dir.exists():
        return LockResult("absent", None, None, "No refresh lock exists.")
    try:
        owner = _read_owner(lock_dir)
    except FileNotFoundError:
        return LockResult("race-lost", None, None, "Lock changed before release.")
    if owner["ownerToken"] != owner_token:
        return LockResult("owner-mismatch", owner["ownerToken"], owner["startedAt"], "Lock not released.")
    quarantine_status, quarantine, moved_owner = _quarantine_owned_lock(lock_dir, owner)
    if quarantine_status != "verified":
        current = moved_owner or owner
        return LockResult(
            quarantine_status,
            current.get("ownerToken"),
            current.get("startedAt"),
            "Lock changed during release; no lock generation was deleted.",
        )
    assert quarantine is not None
    shutil.rmtree(quarantine)
    return LockResult("released", owner_token, owner["startedAt"], "Refresh lock released.")
