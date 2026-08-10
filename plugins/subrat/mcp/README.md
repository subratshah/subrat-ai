# Shared MCP connections

One registry, one complete MCP hub, every agent host. `servers.json` is the single source of truth;
a small stdio bridge exposes the hub to Claude Code, Codex, Copilot CLI, and Cursor, so
the connection is defined once instead of four times.

This capability was introduced in the 3.1.2 release.

## Why a bridge

Hosts disagree on config format (JSON vs TOML). The bridge solves that: hosts only ever launch
`node bridge.mjs --server `, and the complete upstream MCP surface is forwarded.

## Two ways a connection reaches a host

The hub is **bridged**: the host launches the bridge, which holds the upstream connection.
Slack, Atlassian, and Datadog are **native** (`"delivery": "native"`): the registry still owns the
definition, but `apply` writes the vendor URL straight into host config.

Native delivery exists because those vendors pin OAuth redirect URIs to a registered client.
A localhost bridge is not one of those clients, so its callback is rejected outright:

```
redirect_uri did not match any configured URIs. Passed URI: http://localhost:48125/oauth/callback
```

Those servers therefore have to be spoken to by the host itself, which authorizes with its own
registered client. Hosts without native remote-OAuth support (Copilot CLI) use the
`` gateway instead, which authenticates through browser SSO via the corp
`mcp-remote` wrapper.

## Servers

| Entry              | Delivery | Reaches                                        |
|--------------------|----------|------------------------------------------------|
| `slack`            | native   | Official Slack MCP, full workspace access      |
| `atlassian`        | native   | Official Atlassian MCP, full Jira + Confluence |
| `github`           | bridge   | Official GitHub MCP, 47 tools                  |
| `datadog`          | native   | Official Datadog MCP (US1); host-owned OAuth   |
| ``           | bridge   | Complete MCP hub, including Office 365 (calendar, Teams transcripts, mail, SharePoint) |
| `memory`           | bridge   | Claude Mem search MCP for Cursor (stdio → local worker) |

Copilot CLI omits `github` because it ships its own GitHub MCP server.

## Files

| File                     | Committed       | Purpose                                                                     |
|--------------------------|-----------------|-----------------------------------------------------------------------------|
| `servers.json`           | yes             | Shared registry. No credentials, no personal or org identifiers.            |
| `servers.local.json`     | no (gitignored) | Machine-specific endpoints and paths, deep-merged over the registry.        |
| `bridge.mjs`             | yes             | Stdio MCP server that proxies the complete upstream MCP surface.            |
| `memory-launch.mjs`      | yes             | Locates and runs the installed Claude Mem `mcp-server.cjs`.                 |
| `../scripts/mcp_sync.py` | yes             | Projects the registry onto every host; audits and scrubs secrets.           |

## Usage

```sh
python3 scripts/mcp_sync.py status            # what is configured, and which hosts are stale
python3 scripts/mcp_sync.py apply --approved  # write the managed entries to every host
python3 scripts/mcp_sync.py audit             # find plaintext credentials in host config
python3 scripts/mcp_sync.py scrub --approved  # move them to the keychain and remove them
```

`apply` only touches entries prefixed `subrat-`, so unmanaged servers survive untouched, and every
write leaves a `.subrat-backup` alongside the original.

## Secrets

Nothing is stored in the registry or in host configuration. Values are referenced as `${NAME}` and
resolved by the bridge at run time, in order: environment variable, then `settings`, then the source
declared under `secrets`.

```json
"secrets": {
  "GITHUB_MCP_PAT": { "command": ["gh", "auth", "token"] }
}
```

Hub auth is **browser SSO**, not a user API key. Do not put a hub token in headers or the
keychain — the Hub rejects deprecated user keys with `MCP error -32001`.

## Hub SSO (via ``)

The bridged `` entry launches the corp `mcp-remote` wrapper, which opens SSO and
caches the session under `~/.mcp-auth`. Set both the hub URL and the package name in gitignored
`servers.local.json` (the package stays out of the committed registry):

```json
{
  "settings": {
  }
}
```

Then run `python3 scripts/mcp_sync.py apply --approved` and restart the agent session (or reload
MCP). Complete the browser SSO prompt when the host connects `subrat-`.

Follow the internal MCP Server User Guide (Confluence space `AI4Tech`, page `2702808191`) for
Cursor / Claude Code / Codex. If SSO fails, the troubleshooting section there pins a specific
`@corp/mcp-remote` version — put that pin in `_MCP_REMOTE` instead of `@latest`.

## Office 365 (via ``)

Office 365 tools are not a separate registry entry. They come through the same bridged ``
hub (`subrat-`) once Hub SSO is working. Tools appear as `office_365_*` (calendar, Teams
transcripts, mail, SharePoint, and related).

(search “office”). If a call says auth expired, run `aiproxy_auth_manager` with server
`office 365` and complete the OAuth URL it returns.

Example prompts once connected: “List my meetings today”, “Get the Teams transcript for …”.

## Memory (bridged `memory`, Cursor)

Memory search MCP is exposed to Cursor as `subrat-memory`. The bridge runs
`memory-launch.mjs`, which locates the installed `thedotmack/claude-mem` plugin’s
`scripts/mcp-server.cjs` (Claude or Codex plugin cache) and speaks stdio MCP.

Prerequisites: install Claude Mem and keep its local worker available (UI often
on `http://localhost:37702`). After `apply`, reload Cursor MCP; tools include `search`,
`timeline`, `get_observations`, and `session_start_context`.

Host list is Cursor-only so Claude Code / Codex keep using their native plugin MCP and do
not see a duplicate `subrat-memory` server.

## Datadog (native `datadog`)

Datadog is delivered natively as `subrat-datadog` (same OAuth pattern as Slack/Atlassian). The
shipped URL is the US1 endpoint:

`https://mcp.datadoghq.com/api/unstable/mcp-server/mcp`

After `apply`, restart the agent session and complete Datadog OAuth when the host prompts
(`mcp_auth` / browser login). The existing `dd-dashboard-check` skill uses whatever Datadog MCP
the host has available — prefer `subrat-datadog` and remove any duplicate unmanaged entry
(for example a leftover `datadog-<service>`) so the agent does not see two Datadog servers.

## Adding a connection

Add an entry under `servers`, then run `apply`. Bridged entries expose every upstream tool.

```json
"example": {
  "description": "What this connection is for.",
  "enabled": true,
  "transport": "oauth",
  "url": "${EXAMPLE_MCP_URL}",
  "mcpRemotePackage": "${EXAMPLE_MCP_REMOTE}",
  "mcpRemoteStore": true,
  "hosts": ["claude", "codex"]
}
```

`transport` is `http`, `stdio` (`command` plus `args` and `env`), or `oauth`, which delegates the
authorization-code flow to `mcp-remote` (or `mcpRemotePackage`) and caches tokens under
`~/.mcp-auth`. `oauth` only works where the vendor supports dynamic client registration; where it
does not, use `"delivery": "native"` and let the host authorize. Omit `hosts` to reach every host,
and set `enabled` to `false` to retire a connection without deleting its definition.
