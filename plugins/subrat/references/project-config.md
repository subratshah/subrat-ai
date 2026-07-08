# Project config reference

Skills and agents read shared settings from `.claude/project-config.md` in the current repo
(same level as `CLAUDE.md`). Load it lazily — read only what a given task needs, and if a
required field is missing, ask the user once and append it before continuing.

## Fields

| Field | Used by | Notes |
|---|---|---|
| `jira_project_key` | daily-standup, plan-* | e.g. `KAMIKAZE` |
| `jira_cloud_id` | anything calling Jira/Confluence | defaults to `your-org.atlassian.net` |
| `slack_standup_channel_id` | daily-standup | Slack channel ID for the standup thread |
| `github_reviewer` | pr-raise | optional — auto-added as PR reviewer |
| `android_gradle_path` | pr-ci-check, pr-ci-fix, pr-rebase, pr-branch-size | dir to run `./gradlew` from; defaults to repo root |
| `figma_file_key` | plan-parity | optional — from the Figma URL |
| `ios_path`, `android_path` | plan-parity | optional — cross-platform parity paths |
| `initiative` | project-snapshot | the last initiative name / Jira epic key checked; sticky default for project-snapshot, updated whenever a different one is named |

GitHub org and repo are auto-detected from `git remote get-url origin` — never stored in config.

## Lazy-load + missing-field rule

1. Read `.claude/project-config.md` (it may not exist yet).
2. For each field the current task needs that is missing, ask the user one targeted question.
3. Append the answer under the appropriate section; create the file if absent.
4. For a full guided setup of every field, point the user to the `setup` skill.

This keeps each skill self-contained without re-documenting the whole config schema inline.
