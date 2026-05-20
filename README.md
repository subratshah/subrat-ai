# subrat-claude-plugins

Claude Code plugin suite for Android engineers. Granular plugins — install only what you need.

---

## Install

```bash
# HTTPS (recommended)
/plugin marketplace add https://github.com/<owner>/subrat-claude-plugins.git

# SSH (if you have GitHub SSH keys configured)
/plugin marketplace add git@github.com:_/subrat-claude-plugins.git
```

Then install and run setup first:

```bash
/plugin install subrat@subrat    # setup skill
/subrat:setup                    # creates .claude/project-config.md in your project
```

Then install whichever plugins you need:

```bash
/plugin install pr@subrat        # PR pipeline (requires android)
/plugin install android@subrat   # Android dev tools
/plugin install testing@subrat   # Test audit + coverage
/plugin install planning@subrat  # Feature spec + LLD
/plugin install daily@subrat     # Standup + project status
```

> **Note:** `pr` depends on `android` — install both if using the PR pipeline.

---

## Plugins

| Plugin | Install | Skills | Agents |
|--------|---------|--------|--------|
| **pr** | `/plugin install pr@subrat` | `pr-status`, `sync-jira-pr-desc`, `pre-push-summary` | `pr-raise`, `ci-check`, `ci-fix`, `pr-comments-fix`, `stack-rebase` |
| **android** | `/plugin install android@subrat` | `branch-size`, `parallelize` | `staff-engineer` |
| **testing** | `/plugin install testing@subrat` | — | `test-audit`, `test-coverage` |
| **planning** | `/plugin install planning@subrat` | `requirements-to-lld`, `feature-spec`, `create-ticket`, `create-execution-plan`, `cross-check-req`, `handoff`, `setup`, `restore-claude-backup` | — |
| **daily** | `/plugin install daily@subrat` | `standup`, `project-status` | — |

---

## Project Setup (required once per repo)

Copy the included template into your project:

```bash
cp project-config.template.md <your-project>/.claude/project-config.md
```

Then fill in your values. The file lives at `.claude/project-config.md` (same level as `CLAUDE.md`):

```markdown
# .claude/project-config.md

jira_project_key: YOUR-PROJECT-KEY          # e.g. KAMIKAZE
slack_standup_channel_id: CXXXXXXXXXX       # Slack channel ID for standup thread
figma_file_key: XXXXXXXXXXXXXXX             # optional — from Figma URL
github_reviewer: your-github-username       # optional — auto-added to PRs

# optional — for planning:cross-check-req parity checks
ios_path: /path/to/your/ios/packages/
android_path: path/to/legacy/android/views/
```

GitHub org and repo are auto-detected from `git remote get-url origin` — no config needed.
All skills prompt you to create this file on first run if it's missing.

---

## Notes

- Requires Graphite (`gt`) for stacked PR commands — falls back to `gh` where possible.
- `android:staff-engineer` uses Opus model.
- `your-org.atlassian.net` is hardcoded — this plugin suite is for internal use.
- GitHub org and repo are auto-detected from `git remote get-url origin`.
