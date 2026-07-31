---
name: plugin-force-update
description: Force-refresh the installed `subrat` plugin in Codex and Claude after a published update is not visible locally. Use only when the user explicitly asks to update or refresh the plugin installation; explanation-only questions must not trigger an update.
---

# Plugin Force Update

Refresh only the `subrat-ai` marketplace and installed `subrat` plugin in Codex and Claude. This
workflow changes local host state and always requires approval after previewing the exact actions.

Cursor and Gemini update automation is out of scope until their update commands are verified. Do
not attempt to update them or claim their installations were refreshed.

## Preflight and approval

Before changing local state:

1. Read the version from `plugins/subrat/.claude-plugin/plugin.json`.
2. Run `git ls-remote --heads origin main` and record the published `main` revision.
3. Inspect the current Codex and Claude installations with `codex plugin list` and
   `claude plugin list`.
4. Preview the exact commands, affected hosts, target manifest version, target remote revision, and
   any new-session requirement.
5. Ask for explicit approval. Do not run marketplace or plugin update commands until it is granted.

If the user asks what an update would do, provide the preview and stop. An explanation is not
authorization.

## Update

After approval, update each available host independently:

### Codex

```sh
codex plugin marketplace upgrade subrat-ai --json
codex plugin list
```

Verify the marketplace upgrade reports the preflight remote revision and the installed `subrat`
plugin reports the manifest version.

### Claude

```sh
claude plugin marketplace update subrat-ai
claude plugin update subrat@subrat-ai
claude plugin list
```

Verify the installed `subrat` plugin reports the manifest version. Preserve command output needed
to distinguish marketplace-update failure from installed-plugin-update failure.

## Result

Report:

- `completed` only when both supported hosts reach the expected version and the Codex marketplace
  reaches the expected revision;
- `partial` when one host succeeds and the other fails or remains unverifiable; or
- `blocked` when neither supported host can be updated or verified.

Name each host's result, observed version or revision, failure evidence, and any new-session
requirement. Do not claim the active session reloaded the plugin.

Do not delete cache directories, mutate the repository, refresh unrelated marketplaces, or edit
marketplace and host configuration files manually. Failure in one host does not undo or conceal a
successful update in the other.
