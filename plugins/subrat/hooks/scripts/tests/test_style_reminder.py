"""Behavioural tests for the response-style reminder hook.

Each case runs the script as a subprocess, the way a host invokes it, so the
exit code and stdout contract are covered rather than just the pure functions.

The governing risk is not a wrong reminder, it is a hook that discards a user
prompt. `UserPromptSubmit` treats a non-zero exit as "drop this prompt", so
every failure path is asserted to exit 0.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "style_reminder.py"
GUIDANCE = Path(__file__).resolve().parents[3] / "AGENTS.user.md"


def run(payload=None, guidance=None, disable=None):
    env = dict(os.environ)
    env.pop("SUBRAT_GUIDANCE_PATH", None)
    env.pop("SUBRAT_DISABLE_STYLE_REMINDER", None)
    if guidance is not None:
        env["SUBRAT_GUIDANCE_PATH"] = str(guidance)
    if disable is not None:
        env["SUBRAT_DISABLE_STYLE_REMINDER"] = disable
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload if payload is not None else {"prompt": "hi"}),
        capture_output=True,
        text=True,
        env=env,
    )


def context_of(result):
    return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def test_never_blocks_the_prompt():
    """Exit 0 is mandatory: a non-zero exit would discard the user's message."""
    assert run().returncode == 0


def test_injects_rules_from_the_real_guidance_file():
    context = context_of(run())
    assert "Bullets always" in context
    assert "headings in chat" in context


def test_emits_both_host_dialects():
    """Claude and Codex read hookSpecificOutput; Copilot reads the flat key."""
    payload = json.loads(run().stdout)
    assert payload["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert payload["additionalContext"] == payload["hookSpecificOutput"]["additionalContext"]


def test_skips_rules_that_do_not_govern_this_reply(tmp_path):
    """Exempt/Maintenance/Host-override lines are paid for on every turn and
    govern artifacts or future edits, not the reply being composed."""
    guidance = tmp_path / "AGENTS.user.md"
    guidance.write_text(
        "## Response style\n\n"
        "- Bullets always.\n"
        "- **Exempt** - plan files and commit messages.\n"
        "- **Maintenance** - edit this section when corrected.\n"
        "\n## Next section\n\n- Not a style rule.\n",
        encoding="utf-8",
    )
    context = context_of(run(guidance=guidance))
    assert "Bullets always." in context
    assert "Exempt" not in context
    assert "Maintenance" not in context


def test_stops_at_the_next_heading(tmp_path):
    guidance = tmp_path / "AGENTS.user.md"
    guidance.write_text(
        "## Response style\n\n- Style rule.\n\n## Guardrails\n\n- Unrelated rule.\n",
        encoding="utf-8",
    )
    context = context_of(run(guidance=guidance))
    assert "Style rule." in context
    assert "Unrelated rule." not in context


@pytest.mark.parametrize(
    "body",
    [
        "# Some other document\n\n- No style section here.\n",
        "",
        "## Response style\n\nProse with no bullets at all.\n",
    ],
)
def test_falls_back_when_the_section_is_missing_or_empty(tmp_path, body):
    guidance = tmp_path / "AGENTS.user.md"
    guidance.write_text(body, encoding="utf-8")
    result = run(guidance=guidance)
    assert result.returncode == 0
    assert "Bullets, not prose" in context_of(result)


def test_falls_back_when_the_file_is_absent(tmp_path):
    result = run(guidance=tmp_path / "missing.md")
    assert result.returncode == 0
    assert "Bullets, not prose" in context_of(result)


def test_opt_out_emits_nothing():
    result = run(disable="1")
    assert result.returncode == 0
    assert result.stdout.strip() == ""


def test_malformed_payload_is_survivable():
    """The reminder does not depend on payload contents, but a host sending
    something unexpected must still not cost the user their prompt."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input="not json at all",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0


def test_guidance_file_still_has_the_section():
    """Guards the coupling: renaming the section in AGENTS.user.md would
    silently downgrade every session to the fallback text."""
    assert "## Response style" in GUIDANCE.read_text(encoding="utf-8")
