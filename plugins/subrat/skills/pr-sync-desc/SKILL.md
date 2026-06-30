---
name: pr-sync-desc
description: >
  Read a Jira story and overwrite a PR description with its summary, context, and acceptance
  criteria formatted as a checklist. Use when a PR exists but its description is empty,
  stale, or missing Jira context — trigger on "update my PR description from Jira", "sync
  PR description", "add Jira AC to my PR", "my PR description is blank", "fill in the PR
  description", "link this PR to the Jira ticket", or "PR desc needs updating". Does NOT
  create a new PR — use /subrat:pr-raise for that.
allowed-tools: [Bash, Read, AskUserQuestion, mcp__plugin_atlassian_atlassian__getJiraIssue]
argument-hint: "[PROJ-123] [pr-number]"
---

- Current branch: !`git branch --show-current`
- Current PR: !`gh pr view --json number,title,url,body 2>/dev/null | head -5`
- Git remote: !`git remote get-url origin 2>/dev/null`

## When to Use

Use **this skill** (`/subrat:pr-sync-desc`) when a PR already exists but its description needs updating from a Jira story.

Use **`/subrat:pr-raise`** when you want to create a new PR from scratch with the full pipeline (lint, tests, API dump, staff review, Graphite submission).

## Steps

### 1. Parse arguments

From `$ARGUMENTS`, extract:
- **Jira ticket** — any token matching `[A-Z]+-\d+` (e.g. `PROJ-123`)
- **PR number** — any bare integer (e.g. `1125`)

If no PR number provided, auto-detect:
```bash
gh pr view --json number --jq '.number' 2>/dev/null
```

If no Jira ticket provided, try to infer from branch name:
```bash
git rev-parse --abbrev-ref HEAD
```
Look for a pattern like `PROJ-123` in the branch name.

If either is still missing after detection, ask the user: "I need both a Jira ticket and a PR number. Please provide them."

### 2. Detect repo + project key

Run `git remote get-url origin` to extract org/repo for PR links. Read `jira_project_key` and `jira_cloud_id` from `.claude/project-config.md`. If `jira_project_key` is missing, ask "What is your Jira project key?" and save it to config before continuing. Fall back to `your-org.atlassian.net` if `jira_cloud_id` is not set.

### 3. Fetch data in parallel

Run both simultaneously:

**a) Jira story:**
Use `mcp__plugin_atlassian_atlassian__getJiraIssue` with:
- `cloudId: <jira_cloud_id from config>`
- `issueIdOrKey: <ticket>`
- `responseContentFormat: "markdown"`

Extract:
- `summary` (title)
- `description` (body)
- `customfield_12533` (AC field — acceptance criteria)
- `status.name`
- `assignee.displayName`

**b) Current PR description:**
```bash
gh pr view <pr-number> --json body,title --jq '{title: .title, body: .body}'
```

### 4. Build proposed description

Format the new PR description as:

```markdown
## What
<Jira summary — one sentence>

## Why
<First paragraph of Jira description, or "See [TICKET](https://<jira_cloud_id>/browse/TICKET)">

## Acceptance Criteria
- [ ] <AC item 1>
- [ ] <AC item 2>
- [ ] <AC item 3>

## Jira
[<TICKET>](https://<jira_cloud_id>/browse/<TICKET>)
```

For the AC section:
- If `customfield_12533` is populated, parse it into checklist items
- If empty, extract bullet points from the Jira description
- If neither exists, use: `- [ ] See Jira story for acceptance criteria`

### 5. Show diff to user

Present:

```
Current PR title: <title>
Current PR body:
---
<existing body, first 20 lines>
---

Proposed new body:
---
<new body>
---

```

Then call **AskUserQuestion** with:
- Question: "Apply this PR description update?"
- Header: "Description action"
- Options (multiSelect: false):
  1. label: "Apply update", description: "Overwrite the current PR description with the proposed version"
  2. label: "Edit description first", description: "Open the proposed description for manual editing before applying"
  3. label: "Skip", description: "Leave the current PR description unchanged"

Wait for explicit user approval before making any changes.

### 6. Apply update

Once approved:
```bash
gh pr edit <pr-number> --body "<new body>"
```

Confirm success:
```bash
gh pr view <pr-number> --json body --jq '.body' | head -10
```

Print: `✓ PR #<number> description updated from <TICKET>`

## Rules

- Never push or update a PR description without showing the user the before/after diff first.

## Important

- Never update the PR without explicit user approval
- Preserve any existing content in the PR description not covered by the Jira story (testing notes, screenshots)
- If the PR already has a detailed description, present it alongside the Jira content and let the user decide what to keep
- `jira_cloud_id` comes from `.claude/project-config.md`; falls back to `your-org.atlassian.net`
- AC field is `customfield_12533`; story points is `customfield_10333`

Input: $ARGUMENTS
