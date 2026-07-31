---
name: setup
description: Set up project identifiers in `.claude/project-config.md` or, with `--global-guidance`, link existing Claude and Codex global guidance. Use for plugin onboarding, reconfiguration, Jira, GitHub reviewer, Slack standup, or missing project configuration.
---

## Modes

| Request | Action |
|---|---|
| `--global-guidance` | Link one existing Claude/Codex guidance file to the other. Do not touch project config. |
| Setup or reconfigure a project | Collect non-sensitive project identifiers and write project config once after validation. |
| Neither | Explain the two modes and ask which is needed. |

### Global guidance mode (`--global-guidance`)

Use only macOS/Linux shells. The only valid sources are `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`; never promote repository-local guidance to global scope or configure Cursor, Zed, or Gemini.

1. **Choose:** ask which existing file is canonical.
2. **Preflight:** resolve `scripts/setup-guidance.sh` relative to this file; run `status <claude|codex>`. The source must resolve to a regular file and must not resolve through its target.
3. **Preview:** if the target is absent, show the exact link. If already equivalent (absolute or relative), report success. If different, show its type/destination; directories and special files are never replaceable.
4. **Apply:** after explicit approval only, run `create <claude|codex> --approved`, or `replace <claude|codex> <YYYYMMDDHHMMSS> --approved` after approved backup.
5. **Verify:** report `verified=` and any `AGENTS.override.md` warning; start fresh sessions.

Never copy either file's contents or run create/replace before the applicable approval.

### 1. Check existing config

If `.claude/project-config.md` already exists and `--reset` was NOT passed:
- Show the current values
- Say: "Config already exists. Ask me to reset or reconfigure it to continue."
- Stop here.

### 2. Collect fields

Ask one field at a time; accept blank/skip. Use this table for context and validation.

| Field | Used by | Default or format |
|---|---|---|
| Jira project key | `daily-standup`, `pr-sync-desc` | Ticket prefix, e.g. `KAMIKAZE` |
| Jira cloud ID | Jira/Confluence workflows | Hostname; use the default from `../../references/project-config.md` when omitted |
| Slack standup channel ID | `daily-standup` | Slack channel ID, usually `C…` |
| GitHub reviewer | `pr-raise` | Username; optional |
| Branch prefix | PR workflows | e.g. `feature/`; optional |
| Android Gradle path | Android PR workflows | Repo-relative; defaults to repo root |
| Figma file key | `plan-parity` | Key from `figma.com/design/<KEY>`; optional |
| iOS packages path | `plan-parity` | Absolute path; optional |
| Legacy Android views path | `plan-parity` | Repo-relative path; optional |

### 3. Validate and write the file

Collect all answers, then validate non-empty paths: Android and legacy Android paths are repo-relative; iOS is absolute. Ask the user to correct or skip invalid values. Create the file once with provided non-sensitive values.

Create `.claude/project-config.md` with all provided values. Omit any fields the user skipped:

```markdown
# subrat plugin config — auto-managed, edit directly to update values
jira_project_key: <value>
jira_cloud_id: <value or project-config default>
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
