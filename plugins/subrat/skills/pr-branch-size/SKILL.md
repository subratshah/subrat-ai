---
name: pr-branch-size
description: Show branch diff statistics and flag pull requests that are difficult to review.
---

# Branch size

## Workflow

1. Resolve the base from the request, Graphite parent, remote default branch, or `main`, using `../../references/stack-classification.md` for a stacked branch.
2. Inspect the overall diff, line totals, and changed files grouped by Gradle module according to `../../references/gradle-modules.md`, concurrently when possible.
3. Show branch, base, file count, insertions, deletions, module counts, and a bounded changed-file list.
4. Flag more than 500 changed lines as large and more than 20 files as broad. Otherwise state that the size is reasonable.

## Fallback

If Git or base resolution is unavailable, report the missing evidence and do not estimate size from memory.

## Rules

- Read-only.
- Do not recommend squashing or dropping commits unless asked.
- Keep thresholds advisory; content risk may justify a different conclusion.
