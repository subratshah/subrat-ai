#!/usr/bin/env python3
"""Deny outbound network writes unless the human operator opted in.

This mechanises the AGENTS.md guardrail "do not commit, amend, push, rewrite
history, or make external writes without explicit authorization". It is a
`PreToolUse` hook: it inspects the tool the agent is about to run and blocks the
call before it happens, rather than reminding the model afterwards.

Two classes of call are inspected:

1.  Shell commands (`Bash` / `shell`), matched against `SHELL_RULES`.
2.  MCP tool calls, matched against `MCP_WRITE_VERBS`. Gateway tools such as
    `execute_tool` are unwrapped first, so the *inner* tool name is judged
    rather than the always-innocuous wrapper name.

The escape hatch is `SUBRAT_ALLOW_NETWORK_WRITES=1`, and it is deliberately read
from the hook process's own environment. The host spawns this hook directly, so
that environment is the one the human started the CLI with. An agent can export
a variable inside its own shell, but that subprocess env never reaches this
process -- so the agent cannot grant itself permission. Inline `VAR=1 cmd`
prefixes are matched by INLINE_OPT_OUT and blocked explicitly, so a
circumvention attempt fails loudly instead of silently looking allowed.

A denial records a digest of the operation and its scope, and the human can
reply in plain words (`yes`, `ok`, `go ahead`). That allows MCP writes for 30
minutes, or the identical retry once for any other scope. The human
can also type `!allow-writes:<scope>` for time-boxed scope consent. See
`_consent.py`.

A denial always exits 2 with the reason on stderr, which every supported host
reads as "block this call". The script therefore does not need to know which
host invoked it.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _consent  # noqa: E402

ALLOW_ENV = "SUBRAT_ALLOW_NETWORK_WRITES"

# Git accepts global options before the subcommand, and some of them take a
# separate argument (`git -C /path push`). Enumerating them keeps the match
# precise: a looser `git .* push` would fire on `git log --grep push`.
GIT_PREFIX = (
    r"\bgit\s+(?:(?:-C|-c|--git-dir|--work-tree|--exec-path|--namespace)"
    r"(?:=\S+|\s+\S+)\s+|(?:--no-pager|-P|--bare|--literal-pathspecs|--no-replace-objects)\s+)*"
)

# (compiled pattern, scope, human-readable reason). The scope names the
# `!allow-writes:<scope>` directive that unlocks this rule. Ordered most
# specific first so the reported reason names the actual offending verb.
SHELL_RULES = (
    (re.compile(GIT_PREFIX + r"push\b"), "push", "git push writes to a remote"),
    (
        re.compile(GIT_PREFIX + r"send-email\b"),
        "email", "git send-email sends mail over the network",
    ),
    (
        re.compile(r"\bgt\s+(?:submit|ss)\b"),
        "stack", "gt submit pushes the stack and opens or updates pull requests",
    ),
    (
        re.compile(r"\bgt\s+\S+\s+--submit\b"),
        "stack", "gt --submit pushes the stack and opens or updates pull requests",
    ),
    (
        re.compile(
            r"\bgh\s+(?:pr|issue|release|repo|gist|secret|variable|workflow|ruleset|label)\s+"
            r"(?:create|edit|merge|close|comment|review|ready|delete|upload|set|run|rerun|fork|sync|transfer|archive|rename)\b"
        ),
        "gh", "this gh subcommand mutates GitHub state",
    ),
    (
        re.compile(r"\bgh\s+api\b.*?(?:-X|--method)\s+(?:POST|PUT|PATCH|DELETE)\b", re.I),
        "gh", "gh api with a mutating HTTP method writes to GitHub",
    ),
    (
        re.compile(r"\bgh\s+api\b.*?(?:\s-f\b|\s-F\b|--field\b|--raw-field\b|--input\b)"),
        "gh", "gh api with a request body defaults to POST and writes to GitHub",
    ),
    (
        re.compile(r"\bcurl\b.*?(?:-X|--request)\s+(?:POST|PUT|PATCH|DELETE)\b", re.I),
        "http", "curl with a mutating HTTP method writes to a remote service",
    ),
    (
        re.compile(
            r"\bcurl\b.*?(?:\s-d\b|\s-F\b|\s-T\b|--data\b|--data-\S+|--form\b|--json\b|--upload-file\b)"
        ),
        "http", "curl with a request body writes to a remote service",
    ),
    (
        re.compile(
            r"\bwget\b.*?(?:--post-data|--post-file|--method=(?:POST|PUT|PATCH|DELETE))", re.I
        ),
        "http", "wget with a mutating method writes to a remote service",
    ),
    (
        re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+publish\b"),
        "publish", "publishing a package writes to a registry",
    ),
    (
        re.compile(
            r"\b(?:twine\s+upload|cargo\s+publish|gem\s+push|poetry\s+publish|mvn\s+deploy)\b"
        ),
        "publish", "publishing a package writes to a registry",
    ),
    (re.compile(r"\bdocker\s+push\b"), "docker", "docker push writes to a registry"),
    (
        re.compile(r"\b(?:scp|rsync|sftp)\b.*?\s[\w.-]+@[\w.-]+:"),
        "copy", "copying to a remote host writes over the network",
    ),
    (
        re.compile(r"\baws\s+s3\s+(?:cp|sync|mv|rm)\b.*?s3://"),
        "cloud", "writing to S3 writes over the network",
    ),
    (
        re.compile(r"\bgsutil\s+(?:cp|mv|rm|rsync)\b.*?gs://"),
        "cloud", "writing to GCS writes over the network",
    ),
    (
        re.compile(r"\bcopilot\b.*?(?:--share-gist|--remote-export)\b"),
        "session", "this flag uploads the session transcript to GitHub",
    ),
)

# Matches an attempt to smuggle the opt-out in as an inline environment
# assignment, e.g. `SUBRAT_ALLOW_NETWORK_WRITES=1 git push`.
INLINE_OPT_OUT = re.compile(r"\b" + ALLOW_ENV + r"\s*=")

MCP_WRITE_VERBS = re.compile(
    r"(?:^|_)(?:create|update|delete|remove|post|send|publish|upload|write|edit|"
    r"add|set|merge|close|assign|transition|comment|rename|archive|move|"
    r"execute|run|trigger|invoke)(?:_|$|[A-Z])"
)

# Gateway tools that take the real tool name as an argument. Judging the wrapper
# name alone would let every downstream write through.
GATEWAY_ARG_KEYS = ("tool_name", "toolName")

SHELL_TOOLS = {"bash", "shell", "run_command", "execute_command", "terminal"}


def read_payload():
    """Accept both Claude/Codex and Copilot hook payloads.

    Copilot differs in two ways that both have to be normalised, or the guard
    silently passes everything: it names the fields in camelCase, and it sends
    `toolArgs` as a JSON-*encoded string* rather than a nested object.
    """
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    for native, compatible in (("toolName", "tool_name"), ("toolArgs", "tool_input")):
        if compatible not in payload and native in payload:
            payload[compatible] = payload[native]
    if isinstance(payload.get("tool_input"), str):
        try:
            payload["tool_input"] = json.loads(payload["tool_input"])
        except (json.JSONDecodeError, ValueError):
            payload["tool_input"] = {}
    return payload


def command_of(tool_input):
    for key in ("command", "cmd", "script"):
        value = tool_input.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            return " ".join(shlex.quote(str(part)) for part in value)
    return ""


def check_shell(command):
    if INLINE_OPT_OUT.search(command):
        return (
            "inline",
            "setting " + ALLOW_ENV + " inline does not grant permission; it must be "
            "exported by the human before starting the CLI",
        )
    for pattern, scope, reason in SHELL_RULES:
        if pattern.search(command):
            return scope, reason
    return None


def check_mcp(tool_name, tool_input):
    """Judge the innermost tool name, unwrapping gateway indirection first."""
    effective = tool_name
    nested = tool_input.get("arguments")
    candidates = [tool_input]
    if isinstance(nested, dict):
        candidates.append(nested)
    for source in candidates:
        for key in GATEWAY_ARG_KEYS:
            inner = source.get(key)
            if isinstance(inner, str) and inner:
                effective = inner
                break
        else:
            continue
        break

    leaf = effective.rsplit("__", 1)[-1]
    if MCP_WRITE_VERBS.search(leaf):
        return "mcp", "MCP tool '" + effective + "' looks like a remote write"
    return None


def decide(payload):
    tool_name = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}

    if tool_name.lower() in SHELL_TOOLS:
        return check_shell(command_of(tool_input))
    if tool_name.startswith("mcp__") or "execute_tool" in tool_name:
        return check_mcp(tool_name, tool_input)
    return None


def emit_denial(scope, reason):
    """Exit 2 with the reason on stderr.

    Every supported host treats a `PreToolUse` exit code of 2 as "block this
    call and show stderr to the model", so one code path covers Claude Code,
    Codex and Copilot without the script needing to know which one invoked it.
    The JSON on stdout is the richer, host-specific channel; hosts that do not
    recognise it ignore it harmlessly and still honour the exit code.
    """
    message = (
        "Blocked: " + reason + ". This repository forbids un-authorised network writes. "
        "Ask the operator to confirm. If their next reply starts with a plain approval "
        "such as 'yes', 'ok' or 'go ahead', "
        + ("MCP writes are allowed for 30 minutes. " if scope == "mcp"
           else "this operation is allowed once; '!allow-writes:" + scope + "' allows the "
           "scope for 30 minutes. ")
        + "They can also restart the CLI with "
        + ALLOW_ENV + "=1 exported. Do not attempt to work around this hook yourself."
    )
    print(
        json.dumps(
            {
                "permissionDecision": "deny",
                "permissionDecisionReason": message,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": message,
                },
            }
        )
    )
    print(message, file=sys.stderr)
    return 2


def main():
    if os.environ.get(ALLOW_ENV) == "1":
        return 0
    payload = read_payload()
    verdict = decide(payload)
    if verdict is None:
        return 0
    scope, reason = verdict
    # The inline-opt-out rule is a circumvention attempt, not a real capability,
    # so no consent mechanism may unlock it.
    session = _consent.session_of(payload)
    if scope != "inline" and _consent.permits(session, scope):
        return 0
    if scope != "inline" and _consent.consume_approved(session, payload):
        return 0
    if scope != "inline":
        _consent.remember_pending(session, payload, scope)
    return emit_denial(scope, reason)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # never let a guard bug wedge the agent's whole session
        sys.exit(0)
