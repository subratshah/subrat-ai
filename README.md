# subrat-ai

Agent-agnostic engineering workflows for planning, pull requests, delivery, review, and testing.

## Install

Install the `subrat` plugin through a supported host marketplace, then start a new session.
For a local checkout:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
plugins/subrat/skills/setup/scripts/setup-guidance.sh local-hosts plugins/subrat YYYY-MM-DD --approved
```

| Host | Manifest | Local use |
| --- | --- | --- |
| Claude | `plugins/subrat/.claude-plugin/plugin.json` | `claude --plugin-dir plugins/subrat` |
| Codex | `plugins/subrat/.codex-plugin/plugin.json` | Run `local-hosts` after source changes |
| Copilot | `plugins/subrat/.plugin/plugin.json` | `copilot --plugin-dir plugins/subrat` |
| Cursor | `plugins/subrat/.cursor-plugin/plugin.json` | Run `local-hosts` |

Zed discovers skills from `~/.agents/skills`; `local-hosts` maintains those links.

## Runtime surface

- `plugins/subrat/skills/` — canonical workflows and their runtime assets
- `plugins/subrat/references/` — shared workflow contracts
- `plugins/subrat/hooks/` — network-write consent and response-style hooks
- `plugins/subrat/mcp/` — shared MCP registry and bridge
- `plugins/subrat/scripts/mcp_sync.py` — host MCP configuration utility
- `plugins/subrat/VERSION` — plugin version

Use `captain` for outcome-based routing or invoke a known skill directly. See
[`plugins/subrat/README.md`](plugins/subrat/README.md) for runtime details.
