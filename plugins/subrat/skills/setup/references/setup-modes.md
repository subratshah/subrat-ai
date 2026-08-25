# Setup modes

## Global guidance (`--global-guidance`)

Use only macOS/Linux shells. The canonical sources are this plugin's `AGENTS.user.md` and
`references/agent-artifacts.md`; never copy them or link an entire host directory. Resolve the plugin root and run `status <plugin-root>`; preview
every native target and expected single-file link; then, after explicit approval, run `install
<plugin-root> <YYYY-MM-DD> --approved`. Restore only after showing the exact backup set with
`restore <plugin-root> <backup-id> --approved`. Replacements move to
`<target>.backup-YYYY-MM-DD` (then `-2`, `-3`); never overwrite a backup. Start fresh sessions to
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

It maintains the Cursor local-plugin and native skill links, and re-adds Codex from its marketplace snapshot. Claude and Copilot can launch one live session through
their native `--plugin-dir` flag. Codex has no live-link mode, so refresh its marketplace after
source changes and start a fresh session.

## Central skill catalog

Preview the catalog without changing any host directory:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh catalog-status plugins/subrat
```

After reviewing the preview and explicitly approving it:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh catalog-sync plugins/subrat --approved
```

The catalog sources enabled Claude plugin skills, canonical Subrat skills from a clean local `main` checkout, and existing standalone `~/.agents/skills` entries. It preserves that central directory and creates individual links into Claude, Codex, Copilot, and Cursor. It distributes only skills; plugin commands, hooks, MCP, and other capabilities remain host-specific.

## Project configuration

If `.agents/project-config.md` exists without `--reset`, show it and stop. Otherwise collect
non-sensitive identifiers once: Jira project key/cloud ID, Slack standup channel, GitHub reviewer,
branch prefix, Android Gradle and legacy-view paths, Figma file key, and iOS packages path. Validate
non-empty Android paths as repo-relative and iOS paths as absolute; ask to correct or skip invalid
values. Write only supplied values in `.agents/project-config.md` after validation. Never store
credentials or write partial answers.
