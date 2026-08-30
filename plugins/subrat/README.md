# subrat plugin

Agent-agnostic engineering workflows with one canonical skill body per capability.

## Use

Invoke `captain` when you want the smallest safe workflow selected for an outcome, or invoke a
skill under `skills/` directly. Each `skills/<name>/SKILL.md` is the canonical implementation;
its adjacent `references/`, `scripts/`, and `assets/` are loaded only when that workflow needs them.

## Discovery

- Claude: `.claude-plugin/plugin.json`
- Codex: `.codex-plugin/plugin.json`
- Cursor: `.cursor-plugin/plugin.json`
- GitHub Copilot: `.plugin/plugin.json`
- Filesystem-based hosts: discover `skills/*/SKILL.md`

No host adapter copies or wraps skill bodies. Optional specialist review lenses remain under the
skills that consume them. Missing external capabilities follow
[`references/tool-fallbacks.md`](references/tool-fallbacks.md).

## Setup

From the repository root:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
plugins/subrat/skills/setup/scripts/setup-guidance.sh local-hosts plugins/subrat YYYY-MM-DD --approved
```

Start a fresh host session after installation or refresh. `AGENTS.user.md` is installed guidance
used by setup and the response-style hook.

## MCP connections

The shared registry is [`mcp/servers.json`](mcp/servers.json). Inspect or apply it with:

```sh
python3 plugins/subrat/scripts/mcp_sync.py status
python3 plugins/subrat/scripts/mcp_sync.py apply --approved
```

Machine-specific endpoints and identifiers belong in the gitignored `mcp/servers.local.json`.
See [`mcp/README.md`](mcp/README.md) for supported connections and secret handling.

## Runtime requirements

Individual skills declare their own project and tool prerequisites. The plugin runtime requires
Python 3 for hooks and utilities, Node.js for JavaScript-backed workflows and the MCP bridge, and
a POSIX shell for setup and artifact scripts.
