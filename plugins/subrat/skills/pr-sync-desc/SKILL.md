---
name: pr-sync-desc
description: Draft a work-item-backed pull-request description and update it only after approval.
---

# Synchronize pull-request description

## Workflow

1. Resolve the Jira key and pull request from the request, branch, and current repository. Ask when either remains ambiguous.
2. Fetch the Jira summary, description, acceptance criteria, status, and assignee alongside the current pull-request title and body.
3. If Jira or GitHub access is unavailable, request exported content and produce a draft only; never claim an update.
4. Draft What, Why, Acceptance Criteria, and Jira sections while preserving existing testing notes, screenshots, and other content not owned by Jira.
5. Show the current body and complete proposed body.
6. Offer apply, revise, or skip. Wait for explicit approval.
7. Apply the exact approved body, then re-read it to verify success.

## Rules

- Never update a pull request without before/after review and approval.
- If the source changes after approval, show a new proposal.
- Never erase valuable existing content silently.
