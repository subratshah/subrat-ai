---
name: project-ask
description: Route engineering-management questions to the most relevant project workflow.
---

# Project question router

Choose one primary workflow. Name optional follow-ups; do not run them unless the user asks.

## Routing

- Current initiative health: `project-snapshot`
- Changes over time or maintained status: `project-status`
- Personal daily update: `daily-standup`
- Leadership report, accomplishments, backlog generation, impact analysis, release readiness, meeting actions, bug triage, knowledge search, or productivity metrics: use the matching installed capability.
- Pull-request or stack health: `pr-status` or `pr-branch-size`
- Feature stability: `dd-dashboard-check`
- Ticket decomposition: `plan-ticket`; offer `plan-lld` only after the ticket split is complete.
- Requirements to execution context: `plan-execution`

If more than one route fits, ask one focused question. Once routed, run only that workflow; do not also run a snapshot.

## Fallback

If the primary capability is unavailable, name the missing capability and return the closest safe partial result or manual evidence-based analysis. Mark required unavailable evidence; never claim the workflow ran.

## Rules

- Bare current-health questions route to `project-snapshot`.
- External writes remain drafts until approved.
- Never persist user-managed state (configuration, defaults, or memory) without a separate approval.
