---
name: btw
description: Run a small, explicit read or write task in the background while the primary task continues. Use when the user says "BTW" or asks for a non-blocking aside that must not take over or interrupt the current task.
---

# BTW background task

Run one small, independent task in the background without interrupting the primary task.

## Workflow

1. Preserve the primary task and identify one small, independent aside.
2. Run it in the current worktree. Read-only work may inspect relevant files; write work must use paths disjoint from the primary task.
3. Delegate exactly one background workstream when available, then continue the primary task immediately.
4. Do not interrupt, replace, or take control of the primary task.
5. Report the result, changed paths, validation, and any limitation when it completes.

## Fallback

If background delegation is unavailable, say so and keep the aside queued; do not pause or replace the primary task.

## Rules

- Keep the aside small and bounded. Split or reject work that overlaps with the primary task.
- Never commit, push, write externally, or merge changes automatically.
