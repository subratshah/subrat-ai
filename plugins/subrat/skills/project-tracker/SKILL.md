---
name: project-tracker
description: Build a browsable HTML command center for one initiative from live sources.
---

# Project tracker

Build a self-contained six-page dashboard for one initiative from a structured snapshot.

## Workflow

1. Resolve the initiative and stable slug from the request or existing tracker configuration.
2. Read `.claude/<slug>/config.md` and `.claude/<slug>/.cache/snapshot.json` when present. Use `references/four-source-search.md` for source and de-duplication behavior, while retaining the tracker-specific Jira-key PR filter.
3. If configuration is missing, show the required Jira, GitHub, Slack, Confluence, people, and keyword inputs. Create `config.md` only after explicit approval.
4. Version-check configured sources concurrently and fetch only changed content. On first run, fetch all sources.
5. Treat unavailable sources differently from successful empty results: preserve last known-good records for failures and record no activity for empty success.
6. Normalize data to stable ticket, pull-request, open-item, decision, risk, meeting, memory, source, and configuration identifiers. Never renumber existing identifiers.
7. Diff the prior snapshot, merge successful results with retained cache, and write `.claude/<slug>/.cache/snapshot.json` atomically after approval.
8. Synthesize only durable facts and meeting recaps; never store raw message dumps.
9. Render `status.html`, `tasks.html`, `open-items.html`, `memory.html`, `meetings.html`, and `config.html` under `.claude/<slug>/docs/` from the snapshot only, using the checked-in assets and mapping reference.
10. Escape dynamic text, permit only safe HTTPS external links, and verify JSON parsing, all pages, internal links, unresolved tokens, and link safety.
11. Report the dashboard path, source freshness, and one-line delta.

## Fallback

If Jira, GitHub, Slack, or Confluence is unavailable, preserve cached records and mark them stale according to `references/tool-fallbacks.md`. If file or browser access is unavailable, return a proposed snapshot or dashboard path without claiming generation. Missing required configuration blocks refresh until supplied or approved.

## Rules

- The snapshot is the sole structured source and this skill is its sole writer.
- Rendering never fetches live data.
- Refresh only changed sources.
- Keep one tracker directory per initiative.
- Never overwrite good cached data with failed results.
- Configuration, snapshot, and rendered dashboard are requested artifacts: preview their paths and changes, then obtain approval before creating or replacing them. Do not update unrelated user-managed project state.
