# subrat-ai

Agent-agnostic engineering workflows for pull requests, planning, delivery tracking, review, and testing.

`plugins/subrat/skills/` contains the one canonical implementation of each workflow. Host manifests provide discovery only; they never copy skill content. Optional specialist profiles are lenses, not runtime capabilities.

## Start here

- Install the `subrat` plugin through your host's marketplace format, then begin a new session.
- Run `setup` once per project to create project configuration or install approved plugin-owned guidance and discovery links.
- Browse the full workflow catalog, capability requirements, and invocation guidance in [the plugin README](plugins/subrat/README.md).

## Use it with your agent

For a local checkout, bootstrap all supported local routes without first discovering the `setup` skill:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
plugins/subrat/skills/setup/scripts/setup-guidance.sh local-hosts plugins/subrat YYYY-MM-DD --approved
```

| Host | Manifest | Live local use | Published installation |
| --- | --- | --- | --- |
| Claude | `.claude-plugin/plugin.json` | `claude --plugin-dir plugins/subrat` | Add the `subrat-ai` marketplace, install `subrat`, then start a new session. |
| Codex | `.codex-plugin/plugin.json` | Re-run `local-hosts` after changes; Codex refreshes its local marketplace snapshot. | Add the marketplace, then `codex plugin add subrat@subrat-ai`. |
| Copilot | `.plugin/plugin.json` | `copilot --plugin-dir plugins/subrat` | `copilot plugin marketplace add https://github.com/<owner>/subrat-ai`, then `copilot plugin install subrat@subrat-ai`. |
| Cursor | `.cursor-plugin/plugin.json` | Run `local-hosts` to link the plugin and its skills into `~/.cursor/skills`. | Add the repository marketplace and install `subrat` through Cursor. |

Zed Agent discovers `~/.agents/skills`; `local-hosts` maintains live links there for every Subrat skill.

Use `captain` for outcome-based routing or invoke a known skill directly. Local development always
uses the canonical `plugins/subrat/` tree; avoid copied loose-skill installs because they can shadow
the plugin and become stale.

## Repository layout

- `plugins/subrat/skills/` — canonical workflows
- `plugins/subrat/skills/*/references/` — optional specialist review lenses
- `plugins/subrat/references/` — shared contracts and fallbacks
- `plugins/subrat/evals/` — trigger and behavior fixtures
- `plugins/subrat/scripts/plugin_maintenance.py` — filesystem discovery checks and generated docs
- `plugins/subrat/scripts/plugin_maintenance.py` — static consistency checks and generated catalog maintenance
- `plugins/subrat/mcp/` — shared MCP registry and complete upstream bridge for all supported hosts

## Development

```bash
python3 plugins/subrat/scripts/plugin_maintenance.py check
python3 plugins/subrat/scripts/plugin_maintenance.py docs --write
```

`plugins/subrat/VERSION` is authoritative. Public renames and removals require a migration note in the root `CHANGELOG.md`.

## Release history

Release notes for every published milestone live in [CHANGELOG.md](../../CHANGELOG.md).

## Shared MCP

The MCP registry is projected to Claude, Codex, Copilot, and Cursor with one complete
`subrat-` hub connection. It forwards every operation advertised by the upstream server;
Slack and Atlassian remain native host connections because their OAuth redirect URIs cannot use the
local bridge. See [the MCP README](plugins/subrat/mcp/README.md) for setup, secrets, status, and
host synchronization.
