---
name: pr-raise
description: Verify a branch, run specialist review, and raise a pull request after approval.
---

# Raise pull request

## Workflow

1. Keep a visible phase plan: detect context, verify, review, summarize, approve, publish, update Jira.
2. Detect the current branch, Graphite parent, changed modules, commits, changed files, and Jira keys. Ask for the base when it cannot be determined; never assume.
3. Run `pr-ci-check` and a high-depth specialist review of only this branch's incremental diff concurrently when safe.
4. Route the review by changed-file stack and add test or analytics lenses when relevant. If delegation is unavailable, perform the same rubrics sequentially and state that fallback.
5. Stop on failed checks or critical findings. Formatting, API-generation, staging, or commit changes require their own preview and approval.
6. Present branch, base, commits, size, tickets, modules, check results, and review severity counts.
7. Run `pr-pre-push`, then the shared push gate. Continue only after explicit approval of the exact destination, title, body, and diff.
8. Create the pull request through Graphite. If Graphite is unavailable, offer the repository's supported GitHub flow; do not switch silently.
9. Preserve a Jira-linked title and body with summary, changes, and verified test plan. Do not add vendor-generated attribution.
10. Offer an optional reviewer. Never persist a new default reviewer without approval.
11. Show proposed Jira transitions and obtain confirmation before moving tickets to In Review.
12. Verify the created pull request and report its URL plus any Jira transitions.

## Fallback

If GitHub, Graphite, Jira, Git, or verification capability is unavailable, complete only the safe stages that remain useful, label partial results, and stop before the affected mutation.

## Rules

- Never push, create a pull request, add a reviewer, or transition Jira without explicit approval.
- Never amend an existing commit.
- Re-running must detect an existing pull request and avoid duplication.
