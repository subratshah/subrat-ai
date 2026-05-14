---
description: Generate your daily standup from Jira, GitHub, Slack, and Confluence. Shows a formatted draft — then offers to post it to your standup channel or copy it for you to paste.
argument-hint: "[--post] [--dry-run]"
allowed-tools: [Bash, Read, Task]
category: daily-workflow
tags: [standup, daily, status, jira, github, slack, confluence]
keywords: [daily standup, status update, team communication, progress report]
workflow_stage: daily-reporting
integrations: [jira, github, slack, confluence]
output_options: [post, copy, preview]
interactive: true
---

- Today: !`date "+%A %B %-d, %Y"`
- Current branch: !`git branch --show-current 2>/dev/null || echo "not a git repo"`
- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md"`

Use the standup skill to generate today's standup.

## Output flow

1. Run the standup skill — it pulls from Jira, GitHub, Slack, and Confluence
2. Show the formatted draft clearly in the conversation
3. Ask the user:
   > "Here's your standup. What would you like to do?"
   > - **Post it** — I'll send it to your standup channel thread
   > - **Copy it** — I'll format it for easy copying (plain text, no markdown)

## Flags
- `--post` — skip the prompt and post directly after generating
- `--dry-run` — generate only, do not offer to post

## Plain text format (for copying)

When the user picks "Copy it", reformat the standup as plain text with no markdown symbols:

```
Done:
• PROJ-123: Summary (PR #42 — merged)

Doing:
• PROJ-124: Summary (PR #43 — in review)

Blockers:
• None
```

Input: $ARGUMENTS
