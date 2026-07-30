---
name: daily-standup
description: Draft a daily standup from work items, code reviews, messages, and knowledge activity.
---

# Daily standup

## Setup

Resolve repository identity and required project fields. Use provided configuration for this run; preview and separately approve any persisted project-configuration update.

## Workflow

1. Resolve Jira, GitHub, and Slack identities; use a three-calendar-day lookback unless overridden.
2. Fetch assigned Jira work, authored/reviewed PRs, substantive Slack activity, and contributed Confluence pages concurrently using `references/four-source-search.md`.
3. Label unavailable sources and continue with safe partial evidence. Deduplicate by Jira key, PR number, then substantive Slack-only work; assign each item once to Done, Doing, or Blockers using newest evidence.
4. Present a concise Slack-ready draft and optional plain text. Posting requires a previewed channel/thread and explicit content-and-destination approval; apply `references/slack-formatting.md`.

## Scheduling

When requested, preview weekday schedule, timezone, destination, expiry, and job identifier. Create or remove it only after approval. If scheduling is unavailable, return the intended schedule without claiming creation.

## Rules

- Never post without valid approval for content and destination.
- Never report work not found in current sources.
- If all sources are empty, say so.
- A scheduled future write must retain the same destination and safety constraints.
