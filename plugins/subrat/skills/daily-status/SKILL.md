---
name: daily-status
description: >
  Track a team initiative or feature over time by aggregating Jira, Confluence, Slack, and
  GitHub into a cumulative state file with delta reports. Use when the user says "check
  status on [project]", "update me on [initiative]", "what's changed with [feature]",
  "how's [project] going", "pull the latest updates", "aggregate status", "initiative
  update", or is running recurring status checks on a named project. Distinct from
  daily-standup (personal Done/Doing/Blockers) — this tracks a team project or feature
  over time and accumulates history across multiple checks.
allowed-tools: [Bash, Glob, Grep, Read, Write, Edit, mcp__plugin_atlassian_atlassian__search, mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql, mcp__plugin_slack_slack__slack_search_public]
argument-hint: "[initiative-name]"
---

- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md"`

## Goal

Aggregate updates about a work initiative across Jira, Confluence, Slack, and GitHub. Produce two outputs: a delta report (what changed since last check) and a cumulative state file that grows over time.

## Step 1: Determine Initiative & Read State

1. If the user provided an initiative name in the prompt, use it.
2. Otherwise, read `.claude/status-updates/state.md` in the current project directory for the `initiative` field under Metadata.
3. If no state file exists, respond asking: "What initiative should I track?"
4. From the state file, extract `last_checked` timestamp and the current Summary section.
5. If first run (no state file), search the last 7 days.

## Step 2: Search All Sources in Parallel

Fetch from all four sources in parallel as described in `references/four-source-search.md`.

The status-specific queries to use (all scoped to content after `last_checked`):

### Jira
<!-- Note: This skill uses Rovo Search (semantic search) instead of JQL/CQL for Jira and Confluence, because initiative-tracking benefits from cross-entity semantic matching rather than structured key-based queries. See references/four-source-search.md for the standard pattern. -->
- Use `mcp__plugin_atlassian_atlassian__search` with initiative keywords (Rovo Search, not JQL)
- Look for: ticket status changes, new tickets, assignee changes, blockers, sprint updates

### Confluence
<!-- Note: This skill uses Rovo Search (semantic search) instead of JQL/CQL for Jira and Confluence, because initiative-tracking benefits from cross-entity semantic matching rather than structured key-based queries. See references/four-source-search.md for the standard pattern. -->
- Use `mcp__plugin_atlassian_atlassian__search` with initiative keywords, filter to pages
- Look for: new/updated specs, design docs, meeting notes, decision records

### Slack
- Use `mcp__plugin_slack_slack__slack_search_public` with `"<keywords>" after:<last_checked_date>`
- Try multiple keyword variations
- Look for: key discussions, decisions, action items, announcements
- Include channel name and link for each finding

### GitHub
- Use `gh pr list --search "<keywords>"` and `gh issue list --search "<keywords>"` via Bash
- Filter by labels, title keywords, or branch names matching the initiative
- Also check `gh pr list --state merged` for recently merged PRs
- Look for: PRs opened/merged/updated, issues opened/closed, review comments

## Step 3: Present Delta Updates to User

Format the delta report per `references/slack-formatting.md`. After all searches complete, compile and present:

```
## Updates: <initiative name>
**Period:** <last_checked> to now

**Jira:**
• <ticket status changes, new tickets, blockers>
• (or "No new Jira activity")

**Confluence:**
• <new/updated pages with brief descriptions>
• (or "No new Confluence activity")

**Slack:**
• <key discussions with channel links>
• (or "No new Slack activity")

**GitHub:**
• <PRs, issues, reviews>
• (or "No new GitHub activity")
```

## Step 4: Update State File

Read the existing state file at `.claude/status-updates/state.md` in the current project directory, then update it:

**A. Update the Summary section** (cumulative — merge, don't replace):
- Update **Status** based on latest information
- Append new items to **Key Decisions**
- Update **Open Blockers** (add new, remove resolved)
- Update **Key People** if new contributors appeared
- Update **Milestones** (move completed, add new)
- Update **Open Items** list

**B. Prepend a new Changelog entry** (newest first, never remove old entries):

```
### <date> (<time>)
**Jira:** <summary of changes>
**Confluence:** <summary of changes>
**Slack:** <summary of changes>
**GitHub:** <summary of changes>
```

**C. Update Metadata:**
- Set `last_checked` to current ISO 8601 timestamp
- Increment `check_count`

Write the updated file to `.claude/status-updates/state.md` in the current project directory.

### State File Format

```markdown
# Initiative: <name>

## Summary
- **Status:** <overall status>
- **Key Decisions:** <running list>
- **Open Blockers:** <current blockers>
- **Key People:** <who's involved and doing what>
- **Milestones:** <completed and upcoming>

## Open Items
<Running list of unresolved items, PRs awaiting review, etc.>

---
## Metadata
- initiative: <name>
- last_checked: <ISO 8601 timestamp>
- check_count: <number>

---
## Changelog

### <date> (<time>)
**Jira:** <summary>
**Confluence:** <summary>
**Slack:** <summary>
**GitHub:** <summary>
```

## Rules

- Run the 4 source searches in parallel (they are independent — serializing wastes time).
- The Summary section is cumulative — merge new information into the existing content; do not replace it.
- The Changelog is append-only, newest first — do not remove old entries.
- If a source has no updates, note "No activity" in the changelog entry.
- Use the user's timezone for timestamps.
- Keep entries concise; link to specific tickets, PRs, and channels when possible.
- If `.claude/status-updates/` does not exist in the current project, create it.

Input: $ARGUMENTS
