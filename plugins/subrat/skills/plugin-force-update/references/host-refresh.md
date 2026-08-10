# Host refresh contract

| Host | Install source | Refresh |
| --- | --- | --- |
| Cursor | working-tree symlink | New session only |
| Codex | copied cache snapshot | Re-add; no version bump |
| Claude | versioned copied cache | Bump version, then update |

host is `setup --local-hosts`, not this workflow.

Before any change: read `plugins/subrat/VERSION`; run `git ls-remote --heads origin main`; inspect
preview exact commands and fresh-session requirements; then obtain explicit approval.

For Claude, bump `VERSION`, run `python3 plugins/subrat/scripts/plugin_maintenance.py version --write`
and `check`, then run `claude plugin marketplace update subrat-ai`, `claude plugin update
subrat@subrat-ai`, and `claude plugin list`. Confirm the cache contains expected skills and restart
Claude. Preserve output separating marketplace and installed-plugin failures.

For Codex, run `codex plugin add subrat@subrat-ai` then `codex plugin list`, and inspect
`~/.codex/plugins/cache/subrat-ai/subrat/<version>/skills`. Do not run `codex plugin marketplace
command; report them live and require a fresh session.

Report each host as `completed`, `partial`, or `blocked`, with observed evidence and fresh-session
requirements. Never delete caches, mutate unrelated configuration, or manually edit host manifests.
