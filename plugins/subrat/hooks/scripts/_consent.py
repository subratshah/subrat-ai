"""Shared consent store for the network-write guard.

The approval hook (`grant_network_writes.py`) records one-shot `yes` approvals
and time-boxed `!allow-writes` directives; the guard (`block_network_writes.py`)
reads them. Keeping the store in one module means both sides agree on paths,
expiry rules and the scope vocabulary.

Consent is deliberately per-session and time-boxed. It lives outside the
repository so it is never committed, and it expires on its own so a forgotten
grant does not silently persist across a working day.

Threat model: this relaxes a guard against an *over-eager* agent, and the
directive must appear in a human-authored prompt to take effect. It is not a
defence against a deliberately adversarial agent, which could write the file
directly. The environment variable remains the strong control.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time

TTL_SECONDS = 30 * 60
ONE_SHOT_TTL_SECONDS = 5 * 60

# Scope names usable in an `!allow-writes:<scope>` directive. "all" is implied
# when the directive names no scope at all.
SCOPES = (
    "push",
    "stack",
    "gh",
    "http",
    "email",
    "publish",
    "docker",
    "copy",
    "cloud",
    "session",
    "mcp",
)

ALL = "all"


def store_dir():
    return os.path.join(tempfile.gettempdir(), "subrat-network-consent")


def safe_session_id(session_id):
    safe = "".join(c for c in str(session_id or "default") if c.isalnum() or c in "-_")
    return safe or "default"


def store_path(session_id):
    return os.path.join(store_dir(), safe_session_id(session_id) + ".json")


def one_shot_path(session_id):
    return os.path.join(store_dir(), safe_session_id(session_id) + ".once.json")


def session_of(payload):
    for key in ("session_id", "sessionId"):
        value = payload.get(key)
        if value:
            return value
    return "default"


def operation_digest(payload):
    operation = {
        "tool_name": payload.get("tool_name"),
        "tool_input": payload.get("tool_input"),
    }
    encoded = json.dumps(operation, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def write_record(path, record):
    os.makedirs(store_dir(), exist_ok=True)
    with open(path, "w") as handle:
        json.dump(record, handle)


def grant(session_id, scopes):
    clear_one_shot(session_id)
    record = {"scopes": sorted(set(scopes)), "expires_at": time.time() + TTL_SECONDS}
    write_record(store_path(session_id), record)
    return record


def remember_pending(session_id, payload, scope):
    record = {
        "scope": scope,
        "digest": operation_digest(payload),
        "state": "pending",
        "expires_at": time.time() + TTL_SECONDS,
    }
    write_record(one_shot_path(session_id), record)
    return record


def read_one_shot(session_id):
    path = one_shot_path(session_id)
    try:
        with open(path) as handle:
            record = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("expires_at", 0) < time.time():
        clear_one_shot(session_id)
        return None
    return record


def approve_pending(session_id):
    """Approve the blocked write. Return its scope, or None if nothing is waiting.

    MCP edits usually take several calls, so they get the 30-minute scope grant;
    every other scope is approved for the identical retry only.
    """
    record = read_one_shot(session_id)
    if not record or record.get("state") != "pending":
        return None
    if record.get("scope") == "mcp":
        grant(session_id, {"mcp"})
        return "mcp"
    record["state"] = "approved"
    record["expires_at"] = time.time() + ONE_SHOT_TTL_SECONDS
    write_record(one_shot_path(session_id), record)
    return record.get("scope")


def consume_approved(session_id, payload):
    path = one_shot_path(session_id)
    claim = path + "." + str(os.getpid()) + ".claim"
    try:
        os.replace(path, claim)
    except OSError:
        return False
    try:
        with open(claim) as handle:
            record = json.load(handle)
        return (
            isinstance(record, dict)
            and record.get("state") == "approved"
            and record.get("expires_at", 0) >= time.time()
            and record.get("digest") == operation_digest(payload)
        )
    except (OSError, ValueError):
        return False
    finally:
        try:
            os.remove(claim)
        except OSError:
            pass


def clear_one_shot(session_id):
    try:
        os.remove(one_shot_path(session_id))
        return True
    except OSError:
        return False


def revoke(session_id):
    scoped = False
    try:
        os.remove(store_path(session_id))
        scoped = True
    except OSError:
        pass
    return clear_one_shot(session_id) or scoped


def active_scopes(session_id):
    """Return the currently granted scopes, or an empty set.

    An expired record is removed on read so a stale grant cannot be resurrected
    by a clock change or a later partial read.
    """
    path = store_path(session_id)
    try:
        with open(path) as handle:
            record = json.load(handle)
    except (OSError, ValueError):
        return set()

    if not isinstance(record, dict) or record.get("expires_at", 0) < time.time():
        try:
            os.remove(path)
        except OSError:
            pass
        return set()

    scopes = record.get("scopes")
    return set(scopes) if isinstance(scopes, list) else set()


def permits(session_id, scope):
    granted = active_scopes(session_id)
    return ALL in granted or scope in granted
