---
name: pr-status
description: Report branch-stack health, verification state, reviews, and conflicts.
---

# Pull-request stack status

## Workflow

1. Resolve the current or requested branch and inspect its Graphite stack.
2. If Graphite is unavailable, use open pull requests grouped by base branch and state that the stack shape is inferred.
3. Fetch branch pull-request details concurrently: state, CI, review decision, mergeability, head, and base.
4. Show the stack bottom to top with branch, pull request, CI, reviews, and conflicts.
5. List concrete actions for failing checks, requested changes, missing pull requests, and conflicts.
6. If everything is green, say it is ready to merge bottom-up.

## Fallback

If GitHub or remote access is unavailable, report only locally verified branch shape and mark live PR fields unavailable. Never use remembered status.

## Rules

- Read-only: never push, rebase, merge, or edit.
- Include branches without pull requests.
- Report stale or missing references rather than guessing.
