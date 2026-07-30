---
name: setup
description: Initialize .claude/project-config.md for the plugin suite, or link a user's existing global Claude and Codex guidance files. Use when the user asks to set up or reconfigure a project, onboard to the plugin, configure Jira, GitHub reviewer, Slack standup, or global Claude/Codex instructions, or when another skill reports that project-config.md is missing or incomplete.
---

## Steps

### Global guidance mode (`--global-guidance`)

This mode is independent of `.claude/project-config.md`. Do not stop because project config already exists, and do not create or modify project config while handling global guidance.

The helper supports macOS and Linux shells only. On other operating systems, explain that this flow is unavailable rather than attempting a compatibility workaround.

The plugin's own `AGENTS.md` is never a source or target for this flow. Only link the installer's existing global files:

- Claude source: `~/.claude/CLAUDE.md`
- Codex source: `~/.codex/AGENTS.md`

Resolve `scripts/setup-guidance.sh` relative to this `SKILL.md`; do not assume a host-specific plugin-root environment variable.

1. Ask which existing file is canonical: Claude's `~/.claude/CLAUDE.md` or Codex's `~/.codex/AGENTS.md`.
2. Run `bash "<setup-skill-dir>/scripts/setup-guidance.sh" status <claude|codex>` and show the source and target status. The selected source must be an existing regular file, or a symlink resolving to one. If it is absent, dangling, a directory, a special file, or resolves through the target, explain that no safe link can be created and stop.
3. If the target is absent, show the exact symlink to be created and ask for explicit approval. Only after approval, run `bash "<setup-skill-dir>/scripts/setup-guidance.sh" create <claude|codex> --approved`.
4. If the target is already a symlink resolving to the selected source, report success without replacing or backing it up. Its stored link text can be either absolute or relative.
5. If the target is a regular file or a different symlink, show its type and, for a symlink, its destination. Do not replace it by default. Ask whether the user explicitly approves a timestamped backup and replacement. Refuse to replace a directory or special file.
6. Only after approval, generate a local timestamp in `YYYYMMDDHHMMSS` format and run `bash "<setup-skill-dir>/scripts/setup-guidance.sh" replace <claude|codex> <timestamp> --approved`. Report the backup path returned by the helper.
7. Confirm the helper's `verified=` output and tell the user to start fresh Claude Code and Codex sessions.

If `~/.codex/AGENTS.override.md` exists, surface the helper's warning: it takes precedence over `~/.codex/AGENTS.md`, so the newly linked guidance will not be used until that override is removed or updated.

Do not configure Cursor, Zed, or Gemini in this flow. Their support here is discovery-only and remains deferred beyond plugin discovery.

Do not run `create` or `replace` before the relevant explicit approval. Do not copy instruction contents, write either source file, or use the plugin's `AGENTS.md`.

### 1. Check existing config

If `.claude/project-config.md` already exists and `--reset` was NOT passed:
- Show the current values
- Say: "Config already exists. Ask me to reset or reconfigure it to continue."
- Stop here.

### 2. Ask for each field individually

Ask one question at a time. For each, explain where it is used and give a hint on how to find it. Accept blank or skip for any field.

**Field 1 — Jira project key**
> "What is your Jira project key?
> _Used by: `daily-standup` and `pr-sync-desc` to build Jira links._
> _Hint: it's the prefix before the dash in your ticket numbers — e.g. if your tickets are KAMIKAZE-123, the key is `KAMIKAZE`._"

**Field 2 — Jira cloud ID**
> "What is your Jira cloud ID? (default: `your-org.atlassian.net`)
> _Used by: all `plan-*` skills and any skill that calls Jira or Confluence._
> _Hint: it's the hostname of your Atlassian instance — e.g. `mycompany.atlassian.net`. Press Enter to accept the default._"

**Field 3 — Slack standup channel ID**
> "What is your Slack standup channel ID?
> _Used by: `daily-standup` to find and post to your team's standup thread._
> _Hint: right-click the channel in Slack → View channel details → scroll to the bottom for the ID (starts with C)._"

**Field 4 — GitHub reviewer**
> "Who should be auto-added as reviewer on new PRs? (GitHub username)
> _Used by: `pr-raise` to automatically add a reviewer after creating a PR._
> _Skip if you prefer to add reviewers manually._"

**Field 5 — Branch prefix**
> "What is your branch naming prefix? (optional)
> _Used by: `pr-raise` and `pr-branch-size` to infer branch conventions._
> _Example: `app-redesign-android/` or `feature/`. Skip if no consistent prefix._"

**Field 6 — Android Gradle path**
> "What is the path to your Android Gradle root? (default: repo root)
> _Used by: `pr-ci-check`, `pr-ci-fix`, `pr-rebase`, and `pr-branch-size` to run `./gradlew` from the right directory._
> _Example: `platforms/android`. Press Enter to use the repo root._"

**Field 7 — Figma file key**
> "What is your Figma file key?
> _Used by: `plan-parity` for Figma design parity checks._
> _Hint: open your Figma file — the key is in the URL: figma.com/design/<KEY>/..._
> _Skip if you don't use Figma parity checks._"

**Field 8 — iOS packages path**
> "What is the absolute path to your iOS packages directory?
> _Used by: `plan-parity` for iOS implementation parity checks._
> _Example: /Users/you/Developer/projects/myapp/platforms/ios/packages/_
> _Skip if you don't have an iOS counterpart._"

**Field 9 — Legacy Android views path**
> "What is the relative path (from repo root) to your legacy Android views?
> _Used by: `plan-parity` for legacy behavioral parity checks._
> _Example: platforms/android/feature/src/main/java/com/example/views/cells/_
> _Skip if you don't have legacy views to compare against._"

### 3. Validate and write the file

Collect all answers first. Before writing, validate non-empty optional paths: Android and legacy Android paths must be relative to the repository root; the iOS path must be absolute. Ask the user to correct invalid values or skip them. Then create the file once with all provided non-sensitive values.

Create `.claude/project-config.md` with all provided values. Omit any fields the user skipped:

```markdown
# subrat plugin config — auto-managed, edit directly to update values
jira_project_key: <value>
jira_cloud_id: <value or your-org.atlassian.net>
slack_standup_channel_id: <value>
github_reviewer: <value>
android_gradle_path: <value or repo root>
figma_file_key: <value>
ios_path: <value>
android_path: <value>
```

### 4. Confirm

Show the written file and say:
> "Config saved to `.claude/project-config.md`. Any fields you skipped will be asked for the first time a skill needs them."

## Rules

- Never overwrite an existing `.claude/project-config.md` without explicit user confirmation (unless `--reset` was passed).
- For project configuration, collect and validate answers before writing the file once; do not write partial values after each question.
- Never store secrets or credentials in project-config.md — values should be non-sensitive identifiers only (project keys, file keys, channel IDs).
