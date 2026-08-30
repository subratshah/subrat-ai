# Shared MCP connections

`servers.json` is the source of truth for optional MCP connections across supported agent hosts.
`bridge.mjs` normalizes host configuration differences for bridged servers; native servers are
written directly into host configuration so the host owns OAuth.

## Runtime files

| File | Purpose |
| --- | --- |
| `servers.json` | Credential-free shared registry |
| `servers.local.json` | Gitignored machine-specific overlay |
| `bridge.mjs` | Stdio proxy for bridged upstream servers |
| `memory-launch.mjs` | Local memory MCP launcher |
| `../scripts/mcp_sync.py` | Status, apply, audit, and scrub utility |

## Connections

| Entry | Delivery |
| --- | --- |
| `slack` | Native host OAuth |
| `atlassian` | Native host OAuth |
| `github` | Bridge using `gh auth token` |
| `datadog` | Native host OAuth |
| `memory` | Bridge to an installed local memory worker |

Connections are disabled by default. Enable shared entries in `servers.json` or machine-specific
entries in `servers.local.json`, then apply them from the repository root:

```sh
python3 plugins/subrat/scripts/mcp_sync.py status
python3 plugins/subrat/scripts/mcp_sync.py apply --approved
python3 plugins/subrat/scripts/mcp_sync.py audit
python3 plugins/subrat/scripts/mcp_sync.py scrub --approved
```

Managed entries use the `subrat-` prefix. Apply preserves unmanaged servers and writes a
`.subrat-backup` before changing host configuration.

## Secrets

Do not put credentials in either registry. Reference `${NAME}` values instead. The bridge resolves
them from the environment, host settings, or a declared command source such as:

```json
{
  "secrets": {
    "GITHUB_MCP_PAT": { "command": ["gh", "auth", "token"] }
  }
}
```

Start a fresh agent session after applying changes and complete any host-native OAuth prompts.
