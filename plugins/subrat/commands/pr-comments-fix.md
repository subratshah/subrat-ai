---
description: Fetch all unresolved review comments on a PR and fix them locally — one commit, with verification. Supports stacked PRs via Graphite.
argument-hint: "[pr-number|url]"
allowed-tools: [Bash, Read, Glob, Grep, Edit, Agent, Write, TodoWrite, EnterWorktree, ExitWorktree]
---

- Current branch: !`git branch --show-current`
- Current PR: !`gh pr view --json number,url 2>/dev/null`

Use the pr-comments-fix agent to fetch and fix unresolved PR review comments.

## What it does

1. **Fetch** — GraphQL query for unresolved, non-bot review threads; sorted oldest-first
2. **Detect Gradle modules** — parses `settings.gradle.kts` dynamically for module mapping
3. **Categorize** — bug fix / style+naming / enhancement / question (questions flagged to user)
4. **Apply fixes** — reads current file state first; fixes in source declaration order
5. **Verify** — parallel: ktlintFormat + unit tests + API dump (scoped to changed modules only)
6. **Confirm** — shows summary table + `git diff --stat`; waits for approval before committing
7. **Commit** — one commit with per-change bullet points
8. **Ask** — after committing, ask what to do next: push / resolve threads / both / neither
9. **Pre-push** — if pushing, run `/subrat:pr-pre-push` first; only proceed on explicit "yes"

## Stacked PR support
If `gt log` shows a stack, offers to address comments across all sibling PRs, restack, and submit in one go.

Input: $ARGUMENTS
