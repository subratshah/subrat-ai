---
name: project-status
description: Maintain an initiative status history, delta report, and engineering plan.
---

# Project status

Maintain one program-status file and one engineering-plan file per initiative.

## Resolve initiative

1. Use the requested initiative or select from existing `.agents/status/*-state.md` files.
2. Derive a stable kebab-case slug, preferring an explicit short code.
3. Migrate recognized older status or plan locations only after showing the move.
4. Read the last-checked timestamp and existing cumulative state; use a seven-day lookback on first run.

## Gather and synthesize

1. Search Jira, Confluence, Slack, and GitHub concurrently for changes since the last check using `../../references/four-source-search.md`.
2. If a source is unavailable, retain its last known-good information and mark it stale. A successful empty result means no activity.
3. Present a source-grouped delta before writing files.
4. Update the engineering plan as an `md-artifact` **Plan** (`.agents/MM-DD_<initiative>/MM-DD_plan_<slug>.md`) with context, source references, phases, priority-grouped engineering tasks, and verification. Follow `../md-artifact/references/invoke-from-other-skills.md`.
5. Update `.agents/status/<slug>-state.md` with program status, decisions, blockers, people, milestones, and newest-first changelog.
6. Keep the load-bearing boundary: engineering detail belongs only in the plan; status points to it rather than duplicating it.
7. Show the proposed file changes and obtain approval before writing.

## Rules

- Merge cumulative sections; never erase history.
- Mark resolved rows instead of deleting them.
- Cross-link the state and plan files.
- Keep routine refreshes concise; historical backfills require explicit request.
- Never replace good cached facts with failed or partial fetches.
- If external access or file writing is unavailable, return the delta and proposed updates without claiming persistence.
