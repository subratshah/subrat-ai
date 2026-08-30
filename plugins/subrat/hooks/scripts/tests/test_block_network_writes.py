"""Behavioural tests for the network-write guard.

Each case runs the script as a subprocess, the same way a host invokes it, so
the exit code and stdout contract are covered rather than just the pure
functions.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "block_network_writes.py"
GRANT_SCRIPT = Path(__file__).resolve().parents[1] / "grant_network_writes.py"
HOOKS_CONFIG = Path(__file__).resolve().parents[2] / "hooks.json"


@pytest.fixture(autouse=True)
def isolated_consent_store(tmp_path, monkeypatch):
    """Point the consent store at a scratch dir.

    Subprocesses inherit TMPDIR, and `_consent` derives its path from
    `tempfile.gettempdir()`, so this keeps a real grant on the developer's
    machine from silently turning every deny assertion green.
    """
    monkeypatch.setenv("TMPDIR", str(tmp_path))


def run(payload, allow=None):
    env = dict(os.environ)
    env.pop("SUBRAT_ALLOW_NETWORK_WRITES", None)
    if allow is not None:
        env["SUBRAT_ALLOW_NETWORK_WRITES"] = allow
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )


def submit_prompt(prompt, session="s1"):
    """Drive the UserPromptSubmit grant hook exactly as a host would."""
    env = dict(os.environ)
    env.pop("SUBRAT_ALLOW_NETWORK_WRITES", None)
    return subprocess.run(
        [sys.executable, str(GRANT_SCRIPT)],
        input=json.dumps({"sessionId": session, "prompt": prompt}),
        capture_output=True,
        text=True,
        env=env,
    )


def bash(command):
    return {"tool_name": "Bash", "tool_input": {"command": command}}


def denied(result):
    """Exit code 2 is the deny signal every supported host understands."""
    return result.returncode == 2


BLOCKED_COMMANDS = [
    "git push origin main",
    "git push --force-with-lease",
    "git -C /tmp/repo push",
    "git send-email --to a@b.c patch.eml",
    "gt submit --stack",
    "gt create --submit",
    "gh pr create --title x --body y",
    "gh pr comment 42 --body hi",
    "gh pr merge 42 --squash",
    "gh issue create --title x",
    "gh release create v1.0.0",
    "gh repo delete owner/name",
    "gh gist create notes.md",
    "gh secret set TOKEN",
    "gh workflow run deploy.yml",
    "gh api -X POST /repos/o/r/issues",
    "gh api --method DELETE /repos/o/r",
    "gh api /repos/o/r/issues -f title=x",
    "curl -X POST https://example.com/api",
    "curl --request PUT https://example.com/api",
    "curl -d 'a=1' https://example.com/api",
    "curl --json '{}' https://example.com/api",
    "curl -T file.txt https://example.com/upload",
    "wget --post-data 'a=1' https://example.com",
    "npm publish",
    "pnpm publish --access public",
    "twine upload dist/*",
    "cargo publish",
    "docker push ghcr.io/o/i:latest",
    "scp report.txt user@host:/tmp/",
    "rsync -av ./out deploy@host:/srv/",
    "aws s3 cp out.json s3://bucket/out.json",
    "gsutil cp out.json gs://bucket/out.json",
    "copilot -p 'hi' --share-gist",
]

ALLOWED_COMMANDS = [
    "git status",
    "git commit -m 'wip'",
    "git fetch origin",
    "git pull --rebase",
    "git log --oneline -20",
    "git log --grep push",
    "git -C /tmp/repo status",
    "gt log",
    "gt restack",
    "gh pr view 42",
    "gh pr list --state open",
    "gh pr diff 42",
    "gh api /repos/o/r/pulls/42",
    "gh run view 12345 --log",
    "curl -s https://example.com/api",
    "curl -o out.json https://example.com/api",
    "wget https://example.com/file.tar.gz",
    "npm install",
    "npm run build",
    "pytest -q",
    "rsync -av ./src ./dst",
    "docker build -t local .",
]


@pytest.mark.parametrize("command", BLOCKED_COMMANDS)
def test_network_writes_are_denied(command):
    assert denied(run(bash(command))), command


@pytest.mark.parametrize("command", ALLOWED_COMMANDS)
def test_local_and_read_only_commands_pass(command):
    result = run(bash(command))
    assert result.returncode == 0, command
    assert not denied(result), command


def test_operator_opt_in_allows_the_write():
    result = run(bash("git push origin main"), allow="1")
    assert result.returncode == 0
    assert not denied(result)


def test_inline_opt_out_is_rejected():
    """The agent must not be able to grant itself permission inline."""
    result = run(bash("SUBRAT_ALLOW_NETWORK_WRITES=1 git push origin main"))
    assert denied(result)
    assert "inline" in result.stdout


def test_denial_carries_both_json_shapes_and_a_stderr_reason():
    """Hosts read different fields; emit all of them plus the exit code."""
    result = run(bash("git push"))
    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["permissionDecision"] == "deny"
    nested = payload["hookSpecificOutput"]
    assert nested["hookEventName"] == "PreToolUse"
    assert nested["permissionDecision"] == "deny"
    assert "Blocked:" in result.stderr


def test_copilot_camelcase_payload_is_understood():
    result = run({"toolName": "bash", "toolArgs": {"command": "git push origin main"}})
    assert denied(result)


def test_copilot_sends_toolargs_as_an_encoded_string():
    """Verbatim payload captured from Copilot CLI 1.0.80.

    toolArgs arrives JSON-encoded rather than as a nested object. Treating it as
    an object yields an empty command and the guard passes everything, so this
    shape is pinned.
    """
    result = run(
        {
            "sessionId": "c3723ac0-5b66-4b4e-8ee5-c768ad6a826f",
            "timestamp": 1787147860287,
            "cwd": "/private/tmp/subrat-hook-probe",
            "toolName": "bash",
            "toolArgs": json.dumps(
                {
                    "command": "curl -X POST http://127.0.0.1:9/probe",
                    "description": "POST request to probe endpoint",
                }
            ),
        }
    )
    assert denied(result)


def test_unparseable_encoded_toolargs_is_survivable():
    result = run({"toolName": "bash", "toolArgs": "{not json"})
    assert result.returncode == 0


def test_mcp_write_tool_is_denied():
    assert denied(run({"tool_name": "mcp__atlassian__createConfluencePage", "tool_input": {}}))


def test_mcp_read_tool_is_allowed():
    result = run({"tool_name": "mcp__atlassian__getConfluencePage", "tool_input": {}})
    assert result.returncode == 0
    assert not denied(result)


def test_gateway_execute_tool_is_judged_by_inner_tool_name():
    """The wrapper name is always benign, so the inner name must be inspected."""
    write = run(
        {
            "tool_name": "enterprise-mcp-hub-zone1-execute_tool",
            "tool_input": {"tool_name": "createConfluencePage", "arguments": {}},
        }
    )
    read = run(
        {
            "tool_name": "enterprise-mcp-hub-zone1-execute_tool",
            "tool_input": {"tool_name": "getConfluencePage", "arguments": {}},
        }
    )
    assert denied(write)
    assert not denied(read)


def test_unrelated_tools_are_untouched():
    result = run({"tool_name": "Read", "tool_input": {"file_path": "/tmp/x.py"}})
    assert result.returncode == 0
    assert result.stdout.strip() == ""


def test_malformed_payload_does_not_wedge_the_session():
    env = dict(os.environ)
    env.pop("SUBRAT_ALLOW_NETWORK_WRITES", None)
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input="not json",
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0


# --- in-prompt overrides -------------------------------------------------
#
# `!allow-writes` typed by the human is recorded by the UserPromptSubmit hook
# and consulted by the guard. The prompt is used because it is the one channel
# in a session that is authored by the operator rather than the model.


def sessioned(command, session="s1"):
    return {"sessionId": session, "tool_name": "Bash", "tool_input": {"command": command}}


def test_prompt_directive_grants_a_named_scope():
    submit_prompt("ok, ship it !allow-writes:push")
    assert not denied(run(sessioned("git push origin main")))


def test_a_named_scope_does_not_unlock_the_others():
    submit_prompt("!allow-writes:push")
    assert denied(run(sessioned("curl -X POST https://example.com")))
    assert denied(run(sessioned("npm publish")))


def test_bare_directive_grants_everything():
    submit_prompt("go ahead !allow-writes and land it")
    for command in ("git push origin main", "npm publish", "docker push acme/app"):
        assert not denied(run(sessioned(command))), command


def test_multiple_scopes_can_be_granted_at_once():
    submit_prompt("!allow-writes:push,gh")
    assert not denied(run(sessioned("git push origin main")))
    assert not denied(run(sessioned("gh pr create --fill")))
    assert denied(run(sessioned("docker push acme/app")))


def test_directive_can_be_revoked():
    submit_prompt("!allow-writes:push")
    assert not denied(run(sessioned("git push origin main")))
    submit_prompt("!allow-writes:off")
    assert denied(run(sessioned("git push origin main")))


def test_consent_is_scoped_to_the_granting_session():
    submit_prompt("!allow-writes:push", session="s1")
    assert denied(run(sessioned("git push origin main", session="s2")))


def test_an_unknown_scope_narrows_rather_than_widens():
    submit_prompt("!allow-writes:puush")
    assert denied(run(sessioned("git push origin main")))


def test_a_prompt_without_the_directive_grants_nothing():
    submit_prompt("please push this for me")
    assert denied(run(sessioned("git push origin main")))


def test_expired_consent_stops_applying():
    import time

    submit_prompt("!allow-writes:push")
    store = Path(os.environ["TMPDIR"]) / "subrat-network-consent" / "s1.json"
    record = json.loads(store.read_text())
    record["expires_at"] = time.time() - 1
    store.write_text(json.dumps(record))
    assert denied(run(sessioned("git push origin main")))
    assert not store.exists(), "an expired record should be cleared on read"


def test_consent_cannot_unlock_an_inline_opt_out_attempt():
    submit_prompt("!allow-writes")
    assert denied(run(sessioned("SUBRAT_ALLOW_NETWORK_WRITES=1 git push origin main")))


def test_grant_hook_reports_what_it_granted():
    result = submit_prompt("!allow-writes:push")
    assert result.returncode == 0
    assert "push" in result.stdout


def test_grant_hook_ignores_a_malformed_payload():
    env = dict(os.environ)
    result = subprocess.run(
        [sys.executable, str(GRANT_SCRIPT)],
        input="not json",
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0


def test_denial_message_names_the_directive_to_use():
    result = run(sessioned("git push origin main"))
    assert denied(result)
    assert "!allow-writes:push" in result.stderr


# --- one-shot approval ---------------------------------------------------


@pytest.mark.parametrize("command", BLOCKED_COMMANDS)
def test_plain_yes_allows_each_blocked_shell_operation_once(command):
    payload = sessioned(command)
    assert denied(run(payload))
    approval = submit_prompt("yes")
    assert "one network write" in approval.stdout
    assert not denied(run(payload))
    assert denied(run(payload)), "one-shot approval must be consumed"


@pytest.mark.parametrize(
    "payload",
    [
        {
            "sessionId": "s1",
            "tool_name": "mcp__atlassian__transitionJiraIssue",
            "tool_input": {"issueIdOrKey": "VEGA-1", "transition": {"id": "21"}},
        },
        {
            "sessionId": "s1",
            "tool_name": "enterprise-mcp-hub-zone1-execute_tool",
            "tool_input": {
                "tool_name": "transitionJiraIssue",
                "arguments": {"issueIdOrKey": "VEGA-1", "transition": {"id": "21"}},
            },
        },
    ],
)
def test_plain_yes_allows_each_blocked_mcp_shape_once(payload):
    assert denied(run(payload))
    submit_prompt("yes")
    assert not denied(run(payload))
    assert denied(run(payload))


def test_plain_yes_allows_a_copilot_payload_once():
    payload = {
        "sessionId": "s1",
        "toolName": "bash",
        "toolArgs": json.dumps({"command": "git push origin main"}),
    }
    assert denied(run(payload))
    submit_prompt("YES")
    assert not denied(run(payload))
    assert denied(run(payload))


def test_plain_yes_only_allows_the_identical_operation():
    assert denied(run(sessioned("git push origin main")))
    submit_prompt("yes")
    assert denied(run(sessioned("git push origin release")))
    assert denied(run(sessioned("git push origin main")))


def test_plain_yes_is_scoped_to_the_blocking_session():
    assert denied(run(sessioned("git push origin main", session="s1")))
    submit_prompt("yes", session="s2")
    assert denied(run(sessioned("git push origin main", session="s1")))


@pytest.mark.parametrize("prompt", ["yes please", "ok", "proceed"])
def test_only_a_plain_yes_approves_the_pending_operation(prompt):
    payload = sessioned("git push origin main")
    assert denied(run(payload))
    submit_prompt(prompt)
    submit_prompt("yes")
    assert denied(run(payload))


def test_plain_yes_cannot_approve_an_inline_opt_out_attempt():
    payload = sessioned("SUBRAT_ALLOW_NETWORK_WRITES=1 git push origin main")
    assert denied(run(payload))
    submit_prompt("yes")
    assert denied(run(payload))


def test_pending_approval_stores_a_digest_not_raw_tool_input():
    secret = "secret-command-value"
    assert denied(run(sessioned(f"curl -d '{secret}' https://example.com")))
    records = list((Path(os.environ["TMPDIR"]) / "subrat-network-consent").glob("*"))
    assert records
    assert all(secret not in record.read_text() for record in records)


def test_claude_and_codex_matcher_reaches_every_guarded_tool_shape():
    hooks = json.loads(HOOKS_CONFIG.read_text())
    matcher = hooks["hooks"]["PreToolUse"][0]["matcher"]
    for tool_name in (
        "Bash",
        "shell",
        "run_command",
        "execute_command",
        "terminal",
        "mcp__atlassian__transitionJiraIssue",
        "enterprise-mcp-hub-zone1-execute_tool",
    ):
        assert re.fullmatch(matcher, tool_name), tool_name
