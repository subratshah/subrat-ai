---
name: project-status
description: Track a team initiative or feature over time by aggregating Jira, Confluence, Slack, and GitHub into a cumulative state file with delta reports, plus a companion execution-plan file (roadmap + priority-grouped TODOs). Use when the user says "check status on [project]", "update me on [initiative]", "what's changed with [feature]", "how's [project] going", "pull the latest updates", "aggregate status", "initiative update", or is running recurring status checks on a named project. Distinct from daily-standup (personal Done/Doing/Blockers) — this tracks a team project or feature over time and accumulates history across multiple checks.
allowed-tools: [Bash, Glob, Grep, Read, Write, Edit, mcp__plugin_atlassian_atlassian__search, mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql, mcp__plugin_slack_slack__slack_search_public]
argument-hint: "[initiative-name]"
---

- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md"`

## Goal

Aggregate updates about a work initiative across Jira, Confluence, Slack, and GitHub. Produce three outputs: a delta report (what changed since last check), a cumulative **state file** (program-level status/history), and a companion **plan file** (engineering-level roadmap + TODOs). The two files have a strict dedup boundary — see Step 4 and 5.

A project may track several initiatives concurrently — each gets its own state file and plan file, never shared generic ones.

## Step 1: Determine Initiative, Slug & Read State

1. If the user provided an initiative name in the prompt, use it. Derive `<slug>` from it: kebab-case the name; but if the name contains a short code in parentheses (a branch name, project key, or repo slug — e.g. `View/Edit FI Beta (view-edit-fi-cons)`), use that parenthetical code as `<slug>` instead of kebab-casing the full name, since it's shorter and more meaningful.
2. Otherwise, glob `.claude/status/*-state.md` in the current project directory:
   - **Zero matches** → check for state files under either older directory name — `.claude/status-updates/` (original convention: `state.md`, pre-per-initiative) or `.claude/project-status/` (intermediate name before the final rename to `.claude/status/`). If found under either, read the `initiative` field from each, move the file(s) into `.claude/status/` (deriving `<slug>` per step 1 for any still named plain `state.md`), and continue as normal. If nothing is found under any of the three directories, respond asking: "What initiative should I track?"
   - **One match** → use it; read its `initiative` field to confirm the name, and its `<slug>` from the filename.
   - **Multiple matches** → list the initiatives (from each file's `initiative` field) and ask the user which one to check.
3. From the resolved state file, extract `last_checked` and the current Summary section.
4. Resolve the companion plan file path: `.claude/plans/<slug>-plan.md`, using the same `<slug>` as the state file.
   - If `.claude/plans/<slug>-solution.md` exists instead (older naming), rename it to `-plan.md` and update any internal self-references before continuing.
   - If neither exists, it will be created fresh in Step 5 (first run for this initiative).
5. If first run for this slug (no state file exists yet), search the last 7 days.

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

## Step 4: Update Plan File

Read (or, on first run, create) the plan file at `.claude/plans/<slug>-plan.md` in the current project directory. This file is the **engineering execution plan** — roadmap, phases, and a priority-grouped TODO checklist — and is the sole owner of engineering-level detail. It is created in full on the first run, not scaffolded incrementally.

**A. Context & Source references** (write once on first run, refresh links as new sources appear):
- Short **Context/Goal** paragraph: what's being built and why (from PRD/HLD/Confluence).
- **Source references** list: PRD/HLD/design docs (Confluence), the primary PR(s), the primary Slack thread(s), the Jira epic — each linked. Include a cross-link to the state file for program-level status.

**B. Roadmap / Phases** (cumulative — merge, don't replace):
- Derive phases/milestones from the Jira epic + child tickets and any known deadlines.
- Mark phases done/in-progress/upcoming as tickets and PRs move.

**C. Execution Plan — TODO checklist, grouped P0/P1/P2** (cumulative — merge, don't replace):
- Source new items from: PR self-flagged items (author's own review notes), PR review comments (bot or human), CI failures, HLD/PRD open items.
- Use `- [ ]` / `- [x]` checkboxes. Check off items confirmed done; add newly discovered items; never delete a checked-off item (history of what was fixed).
- Include file:line references where the source material (a PR diff, a review comment) points at specific code — but this step composes from what the four sources surface, it does not perform a fresh code review.

**D. Verification** (write once, refresh if the build/test process changes):
- How to build, lint, test, and verify the change end-to-end.

Write the updated file to `.claude/plans/<slug>-plan.md` in the current project directory. If `.claude/plans/` does not exist, create it.

### Plan File Format

```markdown
# <Initiative name> — Execution Plan

## Source references
- **Program-level status**: `.claude/status/<slug>-state.md` (decisions, blockers, deadline, people, timeline) — this plan file covers engineering detail only.
- **PRD/HLD**: <Confluence links>
- **PR(s)**: <link>
- **Primary Slack thread(s)**: <link>

## Context
<What's being built, the chosen approach, why>

## Roadmap / Phases
<Phases/milestones derived from the Jira epic + children, marked done/in-progress/upcoming>

## Execution Plan
- [ ] P0 — <item> (<source: PR comment / Slack / CI>)
- [ ] P1 — <item>
- [ ] P2 — <item>

## Verification
<Build/lint/test/verify steps>
```

## Step 5: Update State File

Read the existing state file at `.claude/status/<slug>-state.md` in the current project directory, then update it:

**A. Update the Summary section** (cumulative — merge, don't replace):
- Update **Status** based on latest information
- Append new items to **Key Decisions**
- Update **Open Blockers** (add new, remove resolved)
- Update **Key People** if new contributors appeared
- Update **Timeline/Milestones** (move completed, add new)
- Update the **Open Items** table — this table is **program-level only**: it tracks cross-team blockers, deadlines, and design/process items. Engineering action items (PR review comments, CI failures, code-level TODOs) belong exclusively in the plan file's Execution Plan checklist (Step 4C) — represent them here, if at all, as a **single pointer row** linking to the plan file, never enumerated. This is the dedup boundary between the two files; do not restate plan-file detail here.

**B. Prepend a new Changelog entry** (newest first, never remove old entries — single file, no archive split):

```
### <date> (<time>)
**Jira:** <summary of changes>
**Confluence:** <summary of changes>
**Slack:** <summary of changes>
**GitHub:** <summary of changes>
```

**C. Update the frontmatter:**
- Set `last_checked` to current ISO 8601 timestamp
- Increment `check_count`
- Update `status` if it changed (`planning` | `in_progress` | `blocked` | `at_risk` | `done`)
- Set `jira_epic` / `production_deadline` / `primary_slack_channels` if newly discovered

Write the updated file to `.claude/status/<slug>-state.md` in the current project directory.

### State File Format

```markdown
---
initiative: <name>
slug: <slug>
status: <planning | in_progress | blocked | at_risk | done>
last_checked: <ISO 8601 timestamp>
check_count: <number>
jira_epic: <epic key, if known>
production_deadline: <date, if known>
primary_slack_channels:
  - <channel ID>
---

# Initiative: <name>

## Summary
- **Status:** <overall status>
- **Key Decisions:** <running list>
- **Open Blockers:** <current blockers>
- **Key People:** <who's involved and doing what>

## Timeline
<Chronological milestones, kickoff to present>

## Open Items
| # | Item | Owner | Status | Source | Opened |
|---|------|-------|--------|--------|--------|
| 1 | <item> | <owner> | open | <link> | <date> |

Mark a row's Status `resolved` when it's no longer open — do not delete the row; the table is a running record of everything that's been tracked, not just what's currently open. Program-level items only — for engineering action items, add a single pointer row linking to `.claude/plans/<slug>-plan.md` instead of enumerating them here.

## References
<Confluence / Jira / GitHub / Slack sources cited above>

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
- The Changelog is append-only, newest first, single file — do not remove old entries and do not split into an archive file.
- If a source has no updates, note "No activity" in the changelog entry.
- Use the user's timezone for timestamps.
- Each initiative gets its own **pair** of files: `.claude/status/<slug>-state.md` (program status) and `.claude/plans/<slug>-plan.md` (engineering plan) — never write to a generic `state.md` or `plan.md`, since a project may track multiple initiatives concurrently.
- Open Items are a table, not bullets — set a row's Status to `resolved` (don't delete the row) when it's no longer open, so history of what was tracked is preserved.
- **Dedup boundary is load-bearing, not stylistic.** The state file owns program-level status (deadlines, cross-team blockers, people, decisions); the plan file owns engineering-level detail (PR fix status, code-level TODOs, roadmap). The same fact should not be independently maintained in both — the state file's Open Items table references the plan file via a single pointer row instead of restating engineering detail, so a refresh only has one place to update it.
- The plan file is authored **in full on the first run** — Context, Source references, Roadmap, and the P0/P1/P2 Execution Plan checklist — not scaffolded incrementally; subsequent runs refresh it (check off completed items, add newly discovered ones, advance roadmap phases).
- Both files cross-link reciprocally: the plan file's Source references point to the state file for program status; the state file's intro note and Open Items pointer point to the plan file for engineering detail.
- **Keep it concise.** A normal check is a short delta, not an archive:
  - Cite only the single most load-bearing source per Timeline/Summary point — one link, not three.
  - Cap References to roughly 5-8 items per category (Confluence/Jira/Slack/GitHub) — the docs/threads that materially explain current status, not everything ever mentioned.
  - Keep each Open Items / Summary bullet to one line (~20 words), matching the terseness convention in `references/slack-formatting.md`.
  - A full historical backfill (re-deriving the whole Timeline back to kickoff, citing every related thread) is an **explicit opt-in** the user must ask for by name — don't do it by default on a routine check.
- If `.claude/status/` or `.claude/plans/` does not exist in the current project, create it.

Input: $ARGUMENTS
