# Hooks

The plugin ships three runtime hooks:

- `scripts/block_network_writes.py` blocks outbound writes without operator consent.
- `scripts/grant_network_writes.py` records one-shot or scoped consent from user prompts.
- `scripts/style_reminder.py` re-injects the response-style rules from `AGENTS.user.md`.

Claude, Codex, and Cursor load `hooks.json`; GitHub Copilot loads `copilot-hooks.json`.

## Network-write consent

After a write is blocked, start your reply with a plain approval such as `yes`, `ok`, or `go ahead`.
A blocked MCP write is then allowed for 30 minutes along with other MCP writes; any other blocked
write is allowed once. A reply that also contains a refusal word such as `not` or `wait` approves
nothing. For a scoped, 30-minute grant at any time, use one of these prompt directives:

```text
!allow-writes
!allow-writes:push
!allow-writes:push,gh
!allow-writes:off
```

Available scopes are `push`, `stack`, `gh`, `http`, `email`, `publish`, `docker`, `copy`, `cloud`,
`session`, and `mcp`. Consent is keyed by session, stored in the OS temporary directory, and expires
automatically. To allow writes for an entire host session, launch it with
`SUBRAT_ALLOW_NETWORK_WRITES=1`.

The guard blocks network-mutating Git, GitHub CLI, HTTP, package publishing, container, remote-copy,
cloud-storage, session-upload, and MCP operations. Local work and read-only network operations remain
available. Unexpected hook errors fail open so a hook defect cannot wedge the host session.

## Style reminder

`style_reminder.py` reads the `## Response style` section of `AGENTS.user.md` and emits concise
additional context on each prompt. Set `SUBRAT_DISABLE_STYLE_REMINDER=1` to disable it or
`SUBRAT_GUIDANCE_PATH` to read an alternate guidance file.

The hooks make no network calls and emit no telemetry.
