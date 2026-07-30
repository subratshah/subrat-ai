---
name: btw
description: Run an explicit aside in a non-blocking sidecar while the primary task continues.
---

# BTW sidecar

Treat a clear aside as a separate workstream while the primary task continues.

## Workflow

1. Preserve the active task and summarize only the context the aside needs.
2. Classify the aside as read-only research, analysis, or isolated implementation.
3. Delegate exactly one background workstream when background delegation is available.
4. Give it disjoint ownership. An implementation aside must use an isolated worktree and remain uncommitted; research and analysis remain read-only.
5. Continue the primary task immediately. Surface sidecar progress without replacing the primary plan.
6. When it finishes, report up to five material findings, uncertainty, artifacts, and any worktree path.
7. Ask before incorporating findings or changes into the primary task.

## Fallback

If background delegation or isolation is unavailable, say so and keep the aside queued; do not pause or silently replace the primary task.

## Rules

- Trigger only for a genuine aside.
- Never dispatch more than one sidecar for one aside.
- Never commit, push, write externally, or merge sidecar changes automatically.
