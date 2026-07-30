---
name: project-ask
description: Route engineering-management questions to the most relevant project workflow.
---

# Project question router

Choose exactly one workflow.

## Routing

- Current initiative health: `project-snapshot`
- Changes over time or maintained status: `project-status`
- Personal daily update: `daily-standup`
- Leadership report, accomplishments, backlog generation, impact analysis, release readiness, meeting actions, bug triage, knowledge search, or productivity metrics: use the matching installed capability.
- Pull-request or stack health: `pr-status` or `pr-branch-size`
- Feature stability: `dd-dashboard-check`
- Ticket decomposition: `plan-ticket`, optionally followed by `plan-lld`
- Requirements to execution context: `plan-execution`

If more than one route fits, ask one focused question. Once routed, do not also run a snapshot.

## Fallback

If the best external or plugin capability is unavailable, name it and offer the closest installed read-only workflow or a manual evidence-based analysis. Never pretend an unavailable workflow ran.

## Rules

- Bare current-health questions route to `project-snapshot`.
- Any proposed Jira, Slack, GitHub, or Confluence write remains a draft until approved.
