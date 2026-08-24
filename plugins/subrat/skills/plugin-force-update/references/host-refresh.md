# Host refresh contract

## Method selection

Before preflight or preview, determine the refresh method:

| Method | Use when | Result |
| --- | --- | --- |
| `remote plugin` | The installed marketplace plugin should be refreshed. | Use the host-specific cache refresh below. |
| `local repo` | The current checkout should be used without changing persistent plugin configuration. | Start Claude and Copilot with `--plugin-dir <repo>/plugins/subrat`; re-add Codex from the local marketplace snapshot; start fresh sessions. |
| `symlink directory` | Legacy Subrat plugin discovery should run live from the checkout. | Run approved `setup --local-hosts` for the Cursor local-plugin link and Codex local-marketplace installation; use native `--plugin-dir` for Claude/Copilot; start fresh sessions. It creates no per-skill catalog links and does not refresh remote plugin caches. |

Honor an explicit mode in the request. When none is named, ask the user to choose exactly one of
`remote plugin`, `local repo`, `symlink directory`, or `skill catalog`, then proceed to the
mode-specific preflight. The existing remote-plugin requirements below apply only to `remote plugin`.

After selecting `remote plugin`, `local repo`, or `symlink directory`, resolve host scope before
preflight. If Claude is selected or no host is named, ask whether to sync every compatible
Claude-installed plugin, including Subrat, into Codex and Copilot. Yes enables the cross-host sync
below; no keeps the requested Subrat-only refresh. An explicit request for all compatible Claude
plugins is already a yes. Run mutations only for the selected hosts. Cursor may still be reported as
a live working-tree link when relevant, but needs no refresh command. `skill catalog` instead uses its
fixed topology and approval contract below.

`skill catalog` is a fourth user-facing mode owned by this workflow. It does not change the meanings
of `remote plugin`, `local repo`, or legacy `symlink directory`. Internal catalog commands and the
automatically selected bootstrap, reconcile, repair, or rollback operation are not user-facing modes.

## Skill catalog

### Invocation, preview, and approval

When the user selects `skill catalog`, inspect state without mutation and automatically preview:

- `bootstrap` when no managed catalog transaction exists;
- `reconcile` when authoritative sources or enabled state changed;
- `repair` when managed links, the manifest, or required topology drifted;
- `rollback` only when the user explicitly asks to restore a recorded transaction.

Do not ask the user to select one of those internal operations. The preview must enumerate source
successes and failures, every managed link creation/update/removal, whole-directory migration,
conflict, backup path, blocked operation, rollback restoration, result classification, and
fresh-session requirement. Report source-skill counts separately from host-link counts: resolve
every symlink to its canonical target, count a whole-directory host link as one topology edge rather
than one entry per child skill, and count broken links separately from successful managed links.
Serialize the complete plan deterministically and display its SHA-256
fingerprint. Ask for exactly:

```text
approve <fingerprint>
```

Apply only after that exact response. Reload all inventory, source fingerprints, manifest state, and
target state before mutation. If the resulting plan fingerprint differs, discard approval, show the
new preview, and ask again. A request only to inspect or preview never mutates host state.

### Authoritative sources

Source exactly:

1. Skills from enabled entries in `claude plugin list --json`, resolved from their actual already-local
   plugin directories. Disabled entries are not sources. Do not inspect Codex, Copilot, Cursor, or Zed
   plugin inventories.
2. Subrat skills from `plugins/subrat/skills/` in the already-local Subrat checkout backing the local
   directory marketplace. Require a clean checkout on `main`; inspect `origin/main` only to report
   freshness, but treat clean local `main` as authoritative even when it is ahead of or otherwise
   differs from origin. Never push, switch, merge, rebase, reset, clean, or otherwise modify it.
   Exclude cached Subrat plugin installations from Claude-source discovery.
3. Real, user-owned direct child directories under `~/.agents/skills` that contain `SKILL.md`.
   Symlinks, files, and manifest-owned entries are not standalone sources. When recorded source
   provenance (source identity, resolved source path, or content fingerprint — never modification
   time, directory name, or frontmatter alone) proves a directory duplicates a skill already sourced
   from an enabled official Claude plugin, prefer the enabled plugin as the source and preserve the
   directory unmanaged rather than importing it. When provenance cannot prove duplication, keep
   treating the directory as an ordinary standalone source.

Keep the full Subrat plugin enabled in Claude from its already-local directory marketplace. Catalog
apply distributes skills only; refreshing that local plugin cache remains the existing
`remote plugin` behavior elsewhere in this contract. Preferring an enabled plugin over a proven
duplicate never disables, uninstalls, or otherwise touches that plugin's enabled state.

Name every managed plugin skill `<plugin>:<skill>`, including `subrat:<skill>`. Add marketplace
identity to the plugin portion only when plugin IDs collide. Standalone directories keep their plain
names. Do not copy skill bodies, generate wrappers, or rewrite frontmatter. Consequently, host UIs may
show both plugin and catalog entries or the source frontmatter name; wrapper/frontmatter UI
deduplication is a deferred known limitation.

### Required topology

`~/.agents/skills` remains a real central directory containing real standalone directories and one
managed symlink per imported enabled-plugin or canonical Subrat skill.

- Zed reads `~/.agents/skills` directly.
- `~/.codex/skills`, `~/.copilot/skills`, and `~/.cursor/skills` are whole-directory symlinks to
  `~/.agents/skills`; do not fan out individual entries into those hosts.
- `~/.claude/skills` remains a real directory. Fan out only standalone central skills into it as
  individual links because enabled Claude plugins already expose their own plugin skills.

Store the ownership manifest outside `~/.agents/skills`. Record managed source identity and
fingerprint, every target, plan fingerprint, transaction ID, and backup set. Never replace the
central directory or Claude skills directory with a whole-directory link.

The skill catalog neither inspects nor mutates direct host MCP configuration, and MCP server counts,
health, or refresh results never appear in catalog skill or link reporting; MCP state is governed
separately by the `remote plugin` MCP guidance below and by `mcp_sync.py`.

### Reconciliation and preservation

Create, update, or remove only manifest-owned paths. When the Claude inventory succeeds and a plugin
is confirmed disabled or removed, preview removal of its managed central entries before applying.
When inventory or a plugin source fails, preserve that source's previous managed entries and report
the failure; absence caused by failure is not deletion.

Outside the approved first-bootstrap transaction, never overwrite, move, delete, hide, or claim
ownership of unmanaged files, directories, or symlinks. First bootstrap is the explicit exception for
legacy links: inventory and back up every pre-existing symlink directly under `~/.agents/skills`,
remove those links transactionally, and rebuild only authoritative managed links; preserve every real
directory and non-symlink file in the central catalog. If bootstrap fails, restore the removed links
exactly. If an unmanaged Codex, Copilot, or Cursor skills directory cannot be included in the
transactional backup, leave that host unchanged and report the entire migration blocked. Continue
independent safe work after a source failure and report `completed`, `partial`, `skipped`, or `blocked`
with observed evidence.

An unowned real standalone directory or a legacy per-skill Claude link that falls outside the
first-bootstrap exception above is never removed, moved, or replaced by a `skill catalog` apply.
Handle it only through a separate, explicitly requested cleanup: preview the exact paths, obtain
explicit approval, record non-overwriting backups, and be able to restore every affected path. That
cleanup is independent of — and does not require — the `skill catalog` mode or its script.

### Transactional migration and rollback

Bootstrap and repair may migrate an older per-skill topology. Before mutation, allocate a transaction
ID and non-overwriting backup path for every managed manifest or host path to be replaced. Stage new
links and manifests as sibling temporary paths, verify source and target fingerprints, and commit the
transaction atomically where the filesystem permits. If any required step fails, restore every path
touched by that transaction and retain the previous manifest.

Record every committed transaction and its exact backup set. Rollback is available only when the user
explicitly requests it. Preview rollback as a fingerprinted plan and require the same exact approval
form. Restore one recorded transaction without overwriting newer unmanaged state; if exact restoration
is unsafe, block the entire rollback rather than applying a partial restoration.

Start fresh Claude, Codex, Copilot, Cursor, and Zed sessions after a successful topology change.

## Cross-host Claude plugin sync

When enabled, use `claude plugin list --json` as the installed-plugin inventory and `claude plugin
marketplace list` as its source inventory. Include `subrat@subrat-ai` even if its Claude entry is
missing. For every candidate, inspect the marketplace and plugin manifests and classify each target
host as `install`, `refresh`, or `skip incompatible`. Compatibility means the target CLI accepts the
marketplace and plugin schema and the declared component paths exist; missing host-specific tools or
unsupported hooks, MCP, LSP, agents, commands, or skills make the affected capability partial, not
silently equivalent.

Before mutation, show one compact preview per plugin and target host, including marketplace additions,
install or refresh commands, partial capabilities, skips, and fresh-session requirements; then obtain
explicit approval for that exact set. Never install every plugin from a marketplace—only candidates
present in the Claude inventory plus Subrat. Never remove target-only plugins, replace a marketplace
registered from a different source, edit third-party manifests, or claim parity from installation
success alone.

After approval, register each missing marketplace from the same Claude source. In Codex, install a
missing plugin with `codex plugin add <plugin>@<marketplace>`; force-refresh an installed plugin with
`codex plugin remove <plugin>@<marketplace>` followed by the same add command. In Copilot, install a
missing plugin with `copilot plugin install <plugin>@<marketplace>`; refresh an installed plugin with
`copilot plugin marketplace update <marketplace>` followed by `copilot plugin update <plugin>`.
Continue past a single incompatible or failed plugin, retry no command more than once, and report each
plugin-host pair as `completed`, `partial`, `skipped`, or `blocked` with observed evidence.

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
Claude and the selected target hosts with `claude plugin list`, `codex plugin list`, or `copilot plugin list`; diff each selected host's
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
the first time and will otherwise read as failed rather than merely unauthenticated. Treat process
initialization, file presence, and a successful configuration write as wiring evidence only; verify
usable MCP access by confirming the expected tool is exposed and, when feasible, making an
authorized real tool request, reporting authentication or backend failures separately.

Report each host as `completed`, `partial`, or `blocked`, with observed evidence and fresh-session
requirements. Never delete caches, mutate unrelated configuration, or manually edit host manifests.
