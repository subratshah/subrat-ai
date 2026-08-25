# Project config reference

Skills and optional lenses read shared settings from `.agents/project-config.md` in the current repo
(same level as `CLAUDE.md`). Load only the fields needed for the current task.

## Fields

| Field | Used by | Notes |
|---|---|---|
| `jira_project_key` | daily-standup, plan-* | e.g. `KAMIKAZE` |
| `jira_cloud_id` | anything calling Jira/Confluence | defaults to `your-org.atlassian.net` |
| `slack_standup_channel_id` | daily-standup | Slack channel ID for the standup thread |
| `github_reviewer` | pr-raise | optional — auto-added as PR reviewer |
| `android_gradle_path` | pr-ci-check, pr-ci-fix, pr-rebase, pr-branch-size | dir to run `./gradlew` from; defaults to repo root |
| `figma_file_key` | plan-platform-parity | optional — from the Figma URL |
| `ios_path`, `android_path` | plan-platform-parity | optional — cross-platform parity paths |

GitHub org and repo are auto-detected from `git remote get-url origin` — never stored in config.
Initiative identity and source scope belong in each tracker's
`.agents/MM-DD_<slug>/config.md`; there is no sticky global initiative default.

## Missing-field decision

1. Read `.agents/project-config.md` if it exists.
2. Ask one targeted question for each required missing field.
3. Apply the answer using this table:

| Field status | May write project config? | Action |
|---|---|---|
| Required | Yes, and the user authorizes the write | Append the value; create the file only if needed. |
| Required | No (read-only workflow or no write approval) | Use the answer for this run only; do not create or modify the file. |
| Optional | Either | Continue without it unless the user supplies it. |

For guided setup of all fields, use the `setup` skill. This keeps read-only workflows read-only
without duplicating the schema in every skill.
