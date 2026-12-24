#!/usr/bin/env python3
"""UserPromptSubmit hook: record one-shot or scoped network-write consent.

Why this exists
---------------
The network-write guard's only escape hatch used to be an environment variable
that had to be exported *before* launching the CLI. That is safe but coarse: it
grants everything for the whole session and needs a restart to change.

This hook reads the human's prompt. The prompt is the one channel in a session
that is unambiguously authored by the operator rather than the model, which
makes it a reasonable place to accept a grant.

Approvals
---------
    yes / ok / go ahead ...    approve the blocked write: MCP writes for 30
                               minutes, any other scope for that one retry
    !allow-writes              grant every scope for 30 minutes
    !allow-writes:push,gh      grant only those scopes
    !allow-writes:off          revoke immediately

Scopes are attached with a colon rather than a space so the directive has an
unambiguous end. With space separation, `!allow-writes puush` is impossible to
tell apart from a bare directive followed by prose, and guessing wrong would
widen the grant to everything. With the colon form an unrecognised scope grants
nothing and says so.

The hook always exits 0. It never blocks a prompt; the worst case is that no
consent is recorded and the guard keeps refusing.
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _consent  # noqa: E402

DIRECTIVE = re.compile(r"!allow-writes(?::([A-Za-z,\-]+))?", re.IGNORECASE)
OFF_WORDS = {"off", "none", "revoke", "stop"}

APPROVAL = re.compile(
    r"\s*(?:yes|yep|yeah|ok|okay|sure|approved?|allow|confirm(?:ed)?|proceed|go ahead|do it)\b"
    r"(?![^.!?\n]*\?)",  # "ok what does this do?" is a question, not consent
    re.IGNORECASE,
)
REFUSAL = re.compile(r"\b(?:no|not|don['\u2019]?t|never|stop|wait|cancel|hold on)\b", re.IGNORECASE)


def read_payload():
    try:
        raw = sys.stdin.read()
    except Exception:
        return {}
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def prompt_of(payload):
    for key in ("prompt", "user_prompt", "userPrompt", "message"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def parse(prompt):
    """Return (action, scopes) where action is 'grant', 'revoke' or None."""
    match = DIRECTIVE.search(prompt)
    if not match:
        return None, set()

    if match.group(1) is None:
        return "grant", {_consent.ALL}

    words = [word.strip().lower() for word in match.group(1).split(",") if word.strip()]
    if not words:
        return "grant", {_consent.ALL}
    if any(word in OFF_WORDS for word in words):
        return "revoke", set()
    if _consent.ALL in words:
        return "grant", {_consent.ALL}

    named = {word for word in words if word in _consent.SCOPES}
    if not named:
        return "unknown", set(words)
    return "grant", named


def main():
    payload = read_payload()
    prompt = prompt_of(payload)
    session = _consent.session_of(payload)

    action, scopes = parse(prompt)
    if action is None and APPROVAL.match(prompt) and not REFUSAL.search(prompt):
        scope = _consent.approve_pending(session)
        if scope == "mcp":
            print("Approved. MCP writes are allowed for 30 minutes.")
        elif scope:
            print("Approved one network write. The identical retry is allowed once.")
        return 0

    if action is None:
        _consent.clear_one_shot(session)
        return 0

    _consent.clear_one_shot(session)
    if action == "unknown":
        note = (
            "Ignored !allow-writes: no recognised scope in "
            + ", ".join(sorted(scopes))
            + ". Valid scopes: "
            + ", ".join(_consent.SCOPES)
            + "."
        )
    elif action == "revoke":
        _consent.revoke(session)
        note = "Network-write consent revoked."
    else:
        _consent.grant(session, scopes)
        listed = "all network writes" if _consent.ALL in scopes else ", ".join(sorted(scopes))
        minutes = _consent.TTL_SECONDS // 60
        note = f"Network-write consent granted for {listed} ({minutes} minutes)."

    # Surfaced to the model so it knows the grant landed, and to the operator so
    # a grant is never silent.
    print(note)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # An approval hook must never wedge a prompt.
        sys.exit(0)
