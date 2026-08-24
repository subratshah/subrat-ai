# Setup modes

Setup owns only initial Subrat plugin discovery, native guidance, and project configuration. Ongoing
cross-host skill catalog management belongs to `plugin-force-update` mode `skill catalog`.

## Global guidance (`--global-guidance`)

Use only macOS/Linux shells. The canonical sources are this plugin's `AGENTS.user.md` and
`references/agent-artifacts.md`; never copy them or link an entire host directory. Resolve the plugin
root and run `status <plugin-root>`; preview every native target and expected single-file link; then,
after explicit approval, run `install <plugin-root> <YYYY-MM-DD> --approved`. Restore only after
showing the exact backup set with `restore <plugin-root> <backup-id> --approved`. Replacements move
to `<target>.backup-YYYY-MM-DD` (then `-2`, `-3`); never overwrite a backup. Start fresh sessions to
verify.

## Local hosts (`--local-hosts`)

Preview with:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
```

After approval:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh local-hosts plugins/subrat YYYY-MM-DD --approved
```

This is initial Subrat plugin discovery only. It links `~/.agents/marketplaces/subrat-ai` to the local
repository, verifies that Claude's registered `subrat-ai` marketplace is that directory rather than a
GitHub source, and installs/reinstalls user-scoped `subrat@subrat-ai` from it. It also maintains the
Cursor local-plugin link and re-adds Codex from the local marketplace snapshot. Refuse to replace a
Claude marketplace registered from another source. Claude and Copilot can launch a live development
session through their native `--plugin-dir` flag. Cached plugin installations need an explicit refresh
after source changes, followed by a fresh session.

`--local-hosts` does not create, remove, repair, or reconcile entries under `~/.agents/skills` or any
host's native `skills/` directory. The former `symlink directory` wording is legacy shorthand for
Subrat plugin discovery through the Cursor local-plugin link; it does not own the central skill
catalog. Route skill fan-out, topology migration, repair, and rollback requests to
`plugin-force-update` mode `skill catalog`. There are no catalog actions in `setup-guidance.sh`.

## Project configuration

If `.agents/project-config.md` exists without `--reset`, show it and stop. Otherwise collect
non-sensitive identifiers once: Jira project key/cloud ID, Slack standup channel, GitHub reviewer,
branch prefix, Android Gradle and legacy-view paths, Figma file key, and iOS packages path. Validate
non-empty Android paths as repo-relative and iOS paths as absolute; ask to correct or skip invalid
values. Write only supplied values in `.agents/project-config.md` after validation. Never store
credentials or write partial answers.
