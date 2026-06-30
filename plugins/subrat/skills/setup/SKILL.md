---
name: setup
description: >
  Initialize .claude/project-config.md for the plugin suite. This skill should be used
  when the user says "set up this project", "configure plugins", "initialize project
  config", "run setup", "onboard me to this plugin", "what config does subrat need",
  "set up my Jira config", "configure my GitHub reviewer", "set up Slack standup", or
  when any skill reports that project-config.md is missing or a required field is unset.
  Also trigger on "reset config", "reconfigure", or when the user passes --reset. Walks
  through all config fields one by one with context on where each is used.
argument-hint: "[--reset]"
allowed-tools: [Bash, Write, Read, AskUserQuestion]
---

- Project root: !`git rev-parse --show-toplevel 2>/dev/null || pwd`
- Existing config: !`cat .claude/project-config.md 2>/dev/null || echo "not found"`
- Git remote: !`git remote get-url origin 2>/dev/null || echo "no remote"`

## Steps

### 1. Check existing config

If `.claude/project-config.md` already exists and `--reset` was NOT passed:
- Show the current values
- Say: "Config already exists. Run `/subrat:setup --reset` to reconfigure."
- Stop here.

### 2. Ask for each field individually

Ask one at a time using `AskUserQuestion`. For each, explain where it's used and give a hint on how to find it. Accept blank/skip for any field.

**Field 1 — Jira project key**
> "What is your Jira project key?
> _Used by: `/subrat:daily-standup`, `/subrat:pr-sync-desc` to build Jira links._
> _Hint: it's the prefix before the dash in your ticket numbers — e.g. if your tickets are KAMIKAZE-123, the key is `KAMIKAZE`._"

**Field 2 — Jira cloud ID**
> "What is your Jira cloud ID? (default: `your-org.atlassian.net`)
> _Used by: all `/subrat:plan-*` commands and any skill that calls Jira or Confluence._
> _Hint: it's the hostname of your Atlassian instance — e.g. `mycompany.atlassian.net`. Press Enter to accept the default._"

**Field 3 — Slack standup channel ID**
> "What is your Slack standup channel ID?
> _Used by: `/subrat:daily-standup` to find and post to your team's standup thread._
> _Hint: right-click the channel in Slack → View channel details → scroll to the bottom for the ID (starts with C)._"

**Field 4 — GitHub reviewer**
> "Who should be auto-added as reviewer on new PRs? (GitHub username)
> _Used by: `/subrat:pr-raise` to automatically add a reviewer after creating a PR._
> _Skip if you prefer to add reviewers manually._"

**Field 5 — Branch prefix**
> "What is your branch naming prefix? (optional)
> _Used by: `/subrat:pr-raise`, `/subrat:pr-branch-size` to infer branch conventions._
> _Example: `app-redesign-android/` or `feature/`. Skip if no consistent prefix._"

**Field 6 — Android Gradle path**
> "What is the path to your Android Gradle root? (default: repo root)
> _Used by: `/subrat:pr-ci-check`, `/subrat:pr-ci-fix`, `/subrat:pr-rebase`, `/subrat:pr-branch-size` to run `./gradlew` from the right directory._
> _Example: `platforms/android`. Press Enter to use the repo root._"

**Field 7 — Figma file key**
> "What is your Figma file key?
> _Used by: `/subrat:plan-parity` for Figma design parity checks._
> _Hint: open your Figma file — the key is in the URL: figma.com/design/<KEY>/..._
> _Skip if you don't use Figma parity checks._"

**Field 8 — iOS packages path**
> "What is the absolute path to your iOS packages directory?
> _Used by: `/subrat:plan-parity` for iOS implementation parity checks._
> _Example: /Users/you/Developer/projects/myapp/platforms/ios/packages/_
> _Skip if you don't have an iOS counterpart._"

**Field 9 — Legacy Android views path**
> "What is the relative path (from repo root) to your legacy Android views?
> _Used by: `/subrat:plan-parity` for legacy behavioral parity checks._
> _Example: platforms/android/feature/src/main/java/com/example/views/cells/_
> _Skip if you don't have legacy views to compare against._"

### 3. Write the file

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
> "Config saved to `.claude/project-config.md`. Any fields you skipped will be asked for the first time a command needs them."

## Rules

- Never overwrite an existing `.claude/project-config.md` without explicit user confirmation (unless `--reset` was passed).
- Write each field immediately after the user provides it — do not batch writes to the end.
- Never store secrets or credentials in project-config.md — values should be non-sensitive identifiers only (project keys, file keys, channel IDs).
