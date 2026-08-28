# Hooks

Three hooks.

`scripts/block_network_writes.py` runs on `PreToolUse` and denies outbound
network writes unless the operator authorised them.

`scripts/grant_network_writes.py` runs on `UserPromptSubmit`. A plain `yes`
approves the exact pending operation once; an `!allow-writes` directive creates
time-boxed, scoped consent. It never blocks — see "Authorising a write" below.

`scripts/style_reminder.py` runs on `UserPromptSubmit` and re-injects the
response-style contract from `AGENTS.user.md` as context on the turn it
applies to. Guidance read once at session start competes with a growing
context; long sessions are exactly where replies drift back into headings,
recaps and narration. It never blocks — see "Style reminder" below.

There is no telemetry here. No hook makes network calls of its own. The only
state written anywhere is the consent record described below, which lives in
the OS temp directory and expires on its own.

## Files

| File | Host | Read by |
| --- | --- | --- |
| `claude-hooks.json` | Claude Code | `.claude-plugin/plugin.json` |
| `codex-hooks.json` | Codex CLI | `.codex-plugin/plugin.json` |
| `copilot-hooks.json` | GitHub Copilot CLI | `.plugin/plugin.json` |

Each host gets its own file because the schemas differ: Claude and Codex use
`PreToolUse` with a `matcher` and a nested `hooks` array, while Copilot uses
camelCase `preToolUse` with a flat array and a `timeoutSec`. Codex resolves
`.codex-plugin/plugin.json` ahead of `.claude-plugin/plugin.json`, so it never
reads the Claude file.

## What is blocked

`git push`, `git send-email`, `gt submit`, mutating `gh` subcommands, `gh api`
with a write method or body, `curl`/`wget` with a mutating method or body,
`npm`/`cargo`/`gem`/`twine`/`poetry`/`mvn` publishes, `docker push`, `scp`/
`rsync`/`sftp` to a remote host, `aws s3` and `gsutil` writes, Copilot session
uploads, and MCP tools whose name reads as a write verb.

Gateway tools such as `execute_tool` are unwrapped first, so the inner tool
name is judged rather than the always-benign wrapper.

Local and read-only work is deliberately untouched: `git commit`, `fetch`,
`pull`, `gh pr view`, plain `curl`, builds and tests all pass through.

## Host status

| Host | Verified | Notes |
| --- | --- | --- |
| Claude Code | Yes — blocks live | Blocks even under `--permission-mode bypassPermissions` |
| GitHub Copilot CLI | Yes — blocks live | Verified on 1.0.80 |
| Codex CLI | Mechanism verified; needs one-time trust | See below |

Copilot's prompt event is `userPromptSubmitted`. The plausible-looking
`userPromptSubmit` is accepted without error and never fires — confirmed by
registering both names and observing only the longer one run.

Codex trusts each hook command by hash, recording it under `[hooks.state]` in
`~/.codex/config.toml`. A hook with no matching `trusted_hash` is skipped
silently, and `codex exec` cannot prompt, so a new or edited hook does nothing
until it is approved once in an interactive `codex` session. This was confirmed
by observing an already-trusted `PreToolUse` hook block a command in the same
`codex exec` invocation where this plugin's untrusted hook did not fire at all.

Editing the command in `codex-hooks.json` invalidates the hash and re-triggers
approval.

## Authorising a write

Three ways, differing in strength and in how much they unlock.

### Plain `yes`, one operation (usual case)

After the guard blocks a write, reply with exactly `yes` (case-insensitive).
Only an identical retry in the same session is allowed, and the approval is
consumed immediately. A different reply cancels the pending request; a different
operation remains blocked. Pending approvals expire after five minutes.

The pending record contains a SHA-256 digest of the tool name and input, never
the raw command or arguments. Inline attempts to set
`SUBRAT_ALLOW_NETWORK_WRITES=1` remain non-approvable.

### In a prompt, per scope

Type the directive anywhere in a normal prompt:

| Directive | Effect |
| --- | --- |
| `!allow-writes` | Every scope, 30 minutes |
| `!allow-writes:push` | Only `git push` |
| `!allow-writes:push,gh` | Both scopes |
| `!allow-writes:off` | Revoke now |

Scopes: `push`, `stack`, `gh`, `http`, `email`, `publish`, `docker`, `copy`,
`cloud`, `session`, `mcp`. A denial names the scope that would unlock it, so
the message tells you exactly what to type.

Scopes attach with a colon, not a space, so the directive has an unambiguous
end. With space separation `!allow-writes push it now` cannot be told apart
from a bare directive followed by prose, and guessing wrong would widen the
grant to everything. With the colon form an unrecognised scope grants nothing
and says so.

Consent is keyed by session id, expires after 30 minutes, and is stored in the
OS temp directory — never in the repository. An expired record is deleted when
read, so a stale grant cannot be revived by a clock change.

The prompt is used because it is the one channel in a session authored by the
operator rather than the model. This relaxes a guard against an *over-eager*
agent; it is not a defence against a deliberately adversarial one, which could
write the consent file directly. For that, use the environment variable.

### Environment variable, whole session (strong control)

```sh
SUBRAT_ALLOW_NETWORK_WRITES=1 claude
```

The variable is read from the hook process's own environment, which the host
inherits from the human's shell. An agent exporting it inside its own shell
does not affect that environment, and an inline `SUBRAT_ALLOW_NETWORK_WRITES=1
git push` is matched and blocked explicitly, so a bypass attempt fails loudly
rather than appearing to succeed. No consent scope can unlock that rule — an
attempted bypass stays a bypass.

## Denial contract

A denial exits 2 with the reason on stderr, which every supported host reads as
"block this call". Both the flat and nested JSON decision shapes are also
printed on stdout for hosts that consume the richer channel; hosts that do not
recognise them ignore them and still honour the exit code.

Any unexpected error exits 0. A guard bug should never wedge a session.

## Tests

```sh
python3 -m pytest plugins/subrat/hooks/scripts/tests -q
```
The suite runs the script as a subprocess, the way a host invokes it, and
covers the blocked and allowed command tables, one-shot approval for every
blocked shell rule and MCP shape, the opt-out, inline-bypass rejection, both
payload dialects, matcher coverage, and MCP gateway unwrapping.

`test_copilot_sends_toolargs_as_an_encoded_string` pins a verbatim payload
captured from Copilot CLI 1.0.80, where `toolArgs` arrives JSON-*encoded*
rather than as a nested object. Parsing it as an object silently yields an
empty command and the guard passes everything, so that shape is regression
tested.

## Changing the rules

Add a `(pattern, scope, reason)` triple to `SHELL_RULES` and a case to the
`BLOCKED_COMMANDS` or `ALLOWED_COMMANDS` table in the tests. The scope is the
name an operator types after `!allow-writes:`; reuse an existing one where it
fits, or add it to `SCOPES` in `scripts/_consent.py`. Keep patterns
narrow — `GIT_PREFIX` enumerates git's global options precisely so that a
looser `git .* push` does not fire on `git log --grep push`.

Codex trusts hook commands by hash, so editing a command in `codex-hooks.json`
re-prompts users for approval on their next session.

## Style reminder

`scripts/style_reminder.py` answers `UserPromptSubmit` with the response-style
rules as `additionalContext`, so they arrive beside the prompt they govern.

The text is derived from the `## Response style` section of
`plugins/subrat/AGENTS.user.md` at run time, which stays the single source of
truth — editing that section changes what every host is told, with no second
copy to drift. Only each rule's lead sentence is sent, because the injection
is paid for on every turn: roughly 280 tokens rather than 540. A reminder that
is itself a wall of text argues against its own content.

If the section is missing, empty, or unreadable, a built-in one-line fallback
is sent instead of nothing.

| Guard | Behaviour |
| --- | --- |
| Exit code | Always 0. `UserPromptSubmit` treats non-zero as "discard this prompt", so a bug here would eat the user's message |
| Opt-out | `SUBRAT_DISABLE_STYLE_REMINDER=1` emits nothing |
| Path override | `SUBRAT_GUIDANCE_PATH` points at an alternate guidance file, used by the tests |

Claude and Codex read `hookSpecificOutput.additionalContext`; Copilot reads a
flat `additionalContext`. Both keys are emitted in one object, so no host
detection is needed.

Copilot CLI's own system prompt asks for progress narration before tool
batches, which contradicts these rules and outranks them. The guidance answers
that with a "Host overrides" clause rather than the hook trying to win.
