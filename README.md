# subrat-ai

Claude Code plugin suite for Android engineers — one plugin, all capabilities.

---

## Install

```bash
# HTTPS (recommended)
/plugin marketplace add https://github.com/<owner>/subrat-ai.git

# SSH
/plugin marketplace add git@github.com:_/subrat-ai.git
```

Then install the plugin and run setup:

```bash
/plugin install subrat@subrat-ai   # install the plugin
/subrat:setup                                  # creates .claude/project-config.md in your project
```

---

## Project Setup (required once per repo)

Copy the included template into your project:

```bash
cp project-config.template.md <your-project>/.claude/project-config.md
```

Fill in your values (GitHub org/repo are auto-detected from `git remote get-url origin`):

```markdown
# .claude/project-config.md

jira_project_key: YOUR-PROJECT-KEY          # e.g. KAMIKAZE
jira_cloud_id: your-org.atlassian.net         # default; override if different
slack_standup_channel_id: CXXXXXXXXXX       # Slack channel ID for standup thread
figma_file_key: XXXXXXXXXXXXXXX             # optional — from Figma URL
github_reviewer: your-github-username       # optional — auto-added to PRs
android_gradle_path: .                      # gradle root relative to repo root (default: repo root)

# optional — for parity checks
ios_path: /path/to/your/ios/packages/
android_path: path/to/legacy/android/views/
```

All skills prompt you to create this file on first run if it's missing.

---

## Command Reference

### PR Pipeline

| Command | What it does |
|---------|--------------|
| `/subrat:pr-raise` | Full PR pipeline: lint + test + API dump + staff review, then Graphite PR with Jira links |
| `/subrat:pr-review` | Android + pre-PR P0/P1/P2 review gate (uses Opus model) |
| `/subrat:pr-ci-check` | Run ktlint + lint + test + apiDump scoped to changed Gradle modules |
| `/subrat:pr-ci-fix` | Diagnose and fix red CI locally |
| `/subrat:pr-comments-fix` | Fetch and fix all unresolved review comments |
| `/subrat:pr-rebase` | Rebase a Graphite stack onto trunk |
| `/subrat:pr-pre-push` | Pre-push summary gate before raising a PR |
| `/subrat:pr-sync-desc` | Generate PR description from linked Jira ticket |
| `/subrat:pr-status` | Graphite stack health check |

### Planning

| Command | What it does |
|---------|--------------|
| `/subrat:plan-ticket` | Break down a Jira story into subtasks |
| `/subrat:plan-execution` | Build an execution plan from a ticket or spec |
| `/subrat:plan-lld` | Translate requirements into a low-level design |
| `/subrat:plan-spec` | Write a feature spec |
| `/subrat:plan-parity` | iOS / Android / Figma parity check |

### Daily

| Command | What it does |
|---------|--------------|
| `/subrat:daily-standup` | Generate standup from Jira, GitHub, Slack, and Confluence |
| `/subrat:daily-status` | Initiative status tracking |

### Testing

| Command | What it does |
|---------|--------------|
| `/subrat:test-improve` | Add or improve unit test coverage for changed code |

### Utilities

| Command | What it does |
|---------|--------------|
| `/subrat:help` | Command index |
| `/subrat:setup` | Create `.claude/project-config.md` in current project |
| `/subrat:plan-handoff` | Write a session handoff note |
| `/subrat:restore-backup` | Restore a previous session from backup |
| `/subrat:pr-branch-size` | Show diff stats for current branch |
| `/subrat:parallel-agents` | Orchestrate independent work across parallel background agents with live progress tracking |

---

## Architecture

Shared logic lives in `plugins/subrat/references/` and is referenced by skills/agents rather than duplicated:

- `gradle-modules.md` — Gradle module discovery patterns
- `project-config.md` — Config field definitions and defaults
- `four-source-search.md` — Jira + GitHub + Slack + Confluence search strategy
- `slack-formatting.md` — Slack message formatting conventions

---

## Notes

- Requires Graphite (`gt`) for stacked-PR commands — falls back to `gh` where possible.
- `/subrat:pr-review` uses the Opus model for deeper analysis.
- `your-org.atlassian.net` is the default Jira cloud — override via `jira_cloud_id` in `project-config.md`.
- GitHub org and repo are auto-detected from `git remote get-url origin`.
