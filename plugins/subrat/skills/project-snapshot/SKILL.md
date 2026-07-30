---
name: project-snapshot
description: Give a point-in-time delivery-health briefing for one initiative.
---

# Project snapshot

## Workflow

1. Use the initiative named by the user. Otherwise use the last configured initiative; ask when none exists.
2. Ask before persisting a newly selected initiative when changing project configuration.
3. Gather current Jira, GitHub, Slack, and Confluence evidence concurrently using `references/four-source-search.md`, then synthesize exactly one initiative.
4. When delegation is available, use a delivery-management specialist; otherwise perform the same source gathering and synthesis directly.
5. Present a concise briefing with executive summary, workstreams, blockers, risks, decisions, and recommended next actions.

## Fallback

If a source is unavailable, continue with the others, label the missing source and freshness risk, and follow `references/tool-fallbacks.md`. If every source is unavailable, ask for exported evidence instead of producing a health verdict.

## Rules

- This is point-in-time and does not maintain history.
- External actions remain drafts until explicitly approved.
- Never call a write-capable operation as part of the snapshot.
