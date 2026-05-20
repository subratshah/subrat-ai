---
description: Read a Jira story and update an existing PR description with its summary, context, and acceptance criteria as a checklist. Use when a PR exists but its description needs to reflect the Jira story.
argument-hint: "[PROJ-123] [pr-number]"
allowed-tools: [Bash, Read, Agent]
---

- Current branch: !`git branch --show-current`
- Current PR: !`gh pr view --json number,title,url,body 2>/dev/null | head -5`
- Git remote: !`git remote get-url origin 2>/dev/null`

Use the jira-to-pr agent to sync a Jira story into a PR description.

## When to use
- **This command** — PR already exists, description needs updating from Jira
- **`/pr:raise`** — you want to create a new PR with the full pipeline

## What it does

1. **Parse** — extracts Jira ticket and PR number from args; auto-detects from branch/current PR if missing
2. **Detect repo** — runs `git remote get-url origin` to extract org/repo for PR links; reads `jira_project_key` from `.claude/project-config.md`; if missing, asks "What is your Jira project key?" and saves it to config before continuing
3. **Fetch in parallel** — Jira story (summary, description, AC field) + current PR body
4. **Build description** — formats as: What / Why / Acceptance Criteria / Jira link
5. **Show diff** — presents current vs proposed body; waits for approval
6. **Update** — `gh pr edit --body` only after explicit confirmation

## Output format
```markdown
## What
<Jira summary>

## Why
<First paragraph of Jira description>

## Acceptance Criteria
- [ ] AC item 1
- [ ] AC item 2

## Jira
[PROJ-XXX](https://your-org.atlassian.net/browse/PROJ-XXX)
```

## Notes
- Never updates PR without explicit user approval
- Preserves any existing PR content not covered by the Jira story

Input: $ARGUMENTS
