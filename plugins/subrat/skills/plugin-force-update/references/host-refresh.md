# Host refresh contract

## Method selection

Before preflight or preview, determine the refresh method:

| Method | Use when | Result |
| --- | --- | --- |
| `remote plugin` | The installed marketplace plugin should be refreshed. | Use the host-specific cache refresh below. |
| `local repo` | The current checkout should be used without changing persistent plugin configuration. | Start Claude and Copilot with `--plugin-dir <repo>/plugins/subrat`; re-add Codex from the local marketplace snapshot; start fresh sessions. |
| `symlink directory` | Skills should run live from the checkout. | Run the approved `setup --local-hosts` link workflow for the Subrat skill directories; start fresh sessions. Do not refresh plugin caches. |

Honor an explicit method in the request. When none is named, ask the user to choose exactly one of
`remote plugin`, `local repo`, or `symlink directory`, then proceed to the method-specific
preflight. The existing remote-plugin requirements below apply only to `remote plugin`.

The setup-owned central skill catalog is a separate per-skill fan-out operation. It does not change the meanings of `remote plugin`, `local repo`, or `symlink directory`.

| Host | Install source | Refresh (no version bump needed) |
| --- | --- | --- |
| Cursor | working-tree symlink | New session only |
| Codex | copied cache snapshot | Remove, then re-add |
| Claude | versioned copied cache | Uninstall, then reinstall (same version) |
| Copilot | copied cache snapshot | Marketplace update, then plugin update (same version) |

Never bump `plugins/subrat/VERSION` to force a remote-plugin refresh, and never bump it unless the user
explicitly asks for a version bump. Every host above can be forced to a fresh cache at the
*current* version — bumping only changes the published version number, it is not a refresh
mechanism. `claude plugin update` and `codex plugin marketplace upgrade` are the exception: they
compare versions and no-op (or only repoint to an existing same-version cache dir) when the
version has not changed, so they cannot be used to force content in place.

Do not infer Codex liveness from `codex plugin list`: inspect its cache snapshot. An uninstalled
host is `setup --local-hosts`, not this workflow.

For `remote plugin`, before any change: read `plugins/subrat/VERSION`; run `git ls-remote --heads origin main`; inspect
`claude plugin list`, `codex plugin list`, and `copilot plugin list`; diff each host's
`mcp/servers.json`, `mcp/bridge.mjs`, and any launcher scripts (for example `memory-launch.mjs`)
against the working tree to determine actual staleness; preview exact commands and fresh-session
requirements; then obtain explicit approval.

For `remote plugin` on Claude, run `claude plugin uninstall subrat@subrat-ai` then `claude plugin install
subrat@subrat-ai`, and `claude plugin list`. This replaces the cached snapshot in place at the
same version (confirm by diffing `~/.claude/plugins/cache/subrat-ai/subrat/<version>/` against the
working tree). Do not bump `VERSION` for this — `claude plugin marketplace update` +
`claude plugin update` only repoints to an existing same-version cache dir without refreshing its
contents, so uninstall+install is the only in-place path. Confirm the cache contains expected
skills and restart Claude. Preserve output separating marketplace and installed-plugin failures.

For `remote plugin` on Codex, run `codex plugin remove subrat@subrat-ai` then `codex plugin add subrat@subrat-ai`,
and inspect `~/.codex/plugins/cache/subrat-ai/subrat/<version>/skills`. Do not run `codex plugin
marketplace upgrade subrat-ai`: that only works for Git marketplace snapshots. `codex plugin add`
alone (without a prior remove) also recreates the cache from the working tree, but remove-then-add
is the more reliable sequence when a stale directory already exists at the current version.

For `remote plugin` on Copilot, run `copilot plugin marketplace update subrat-ai` then `copilot plugin update subrat`,
and `copilot plugin list`. Unlike Claude, Copilot's `update` refreshes content in place even when
reported as "already at latest" (it prints the count of skills it re-synced) — no uninstall/
reinstall is needed. Copilot only receives MCP servers whose registry entry lists `copilot` in
`hosts` (or has no `hosts` restriction); confirm `~/.copilot/mcp-config.json` matches expectation
rather than assuming full server parity with Claude/Codex/Cursor.

For `remote plugin`, Cursor needs no update command; report it live and require a fresh session.

MCP servers are independent of all the skill-cache refreshes above: `python3
plugins/subrat/scripts/mcp_sync.py apply --approved` writes each host's MCP servers directly into
its own live config (`~/.claude.json`, `~/.cursor/mcp.json`, `~/.codex/config.toml`,
`~/.copilot/mcp-config.json`), not through the plugin skill cache. A host can have a fully stale
skill cache and still have current MCP tool access, and vice versa — check and report these two
surfaces separately. To confirm tool access, prefer inspecting already-connected sessions (for
example the Cursor MCP tool catalog) over a cold smoke test through `bridge.mjs`, since OAuth-backed
entries (``, and native `slack`/`atlassian`/`datadog`) need an interactive browser SSO step
the first time and will otherwise read as failed rather than merely unauthenticated.

Report each host as `completed`, `partial`, or `blocked`, with observed evidence and fresh-session
requirements. Never delete caches, mutate unrelated configuration, or manually edit host manifests.
