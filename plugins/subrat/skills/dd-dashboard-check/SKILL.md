---
name: dd-dashboard-check
description: Compare Datadog dashboard health for the current 24 hours against a default seven-day baseline from 14 to 7 days ago, then draft a shareable health card.
---

# Datadog dashboard health

## Workflow

1. Resolve dashboard URL/ID, baseline, and optional Slack destination. Default current to `now-24h`–`now` and baseline to `now-14d`–`now-7d`; reuse a stored default only when readable and unambiguous.
2. Verify Datadog access. If unavailable, identify the missing capability and return no invented metrics.
3. Read groups, comparable query-value widgets, filters, queries, formulas, and thresholds. Fetch each comparable widget's current and baseline values concurrently using the matching RUM, metric, or trace capability.
4. Skip and label unsupported complex formulas; never approximate. Apply thresholds, calculate absolute/relative deltas, and classify trends.
5. Present grouped metrics and a short verdict. Offer full report or ramp readout; preview destination and content, then obtain approval before Slack posting. If Slack is unavailable, return copy-ready text.
6. A new default dashboard is user-managed state: preview it and obtain separate approval before persisting.

## Rules

- Distinguish existing unhealthy-but-flat metrics from new regressions.
- Never let one widget failure invalidate successfully computed widgets.
- Never post or persist preferences without approval.
- Always label missing sources and skipped formulas.
