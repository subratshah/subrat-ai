---
name: treehouse
description: Acquire, release, and reuse pooled worktrees for isolated concurrent tasks.
---

# Treehouse

Maintain reusable Git worktrees in `.claude/worktrees/` with pool state stored in `.claude/worktrees/.pool-state.json`.

Use `../../references/worktree-flow.md` for the edit, verification, and preservation contract after a worktree is acquired.

## Naming

- Name worktree directories `trunk-1`, `trunk-2`, and so on. Never use the worktree slot name as its Git branch name.
- Require every acquire caller to provide a three- or four-word summary of the assigned work. Normalize it to a lowercase hyphenated branch name, such as `audit-commit-categorization`.
- If that branch name already exists, append a numeric suffix without changing the summary words, such as `audit-commit-categorization-2`.
- Record both the worktree path and selected branch in pool state.

## Acquire

1. Read the pool state, creating an empty state only when none exists.
2. Prefer an idle worktree. Before reuse, verify that it belongs to the pool, has no user-owned work, and can be refreshed safely to the remote default branch.
3. Destructive cleanup or history reset requires confirmation unless the slot is positively identified as pool-owned and disposable.
4. Create or switch the selected worktree to the normalized summary branch from the remote default branch.
5. If reuse fails, create a fresh isolated worktree at the next unused `trunk-N` path on that summary branch.
6. Mark the selected entry in use with owner, branch, and timestamps, write state atomically, and return its path.

## Release

Find the exact pool entry, mark it idle, clear its owner, update its timestamp, and write state atomically. Keep the worktree directory for reuse.

## Status

Read only. Report each path, state, owner, and age without changing the pool.

## Fallback

If Git worktree support or safe state locking is unavailable, do not reuse a slot. Report the limitation and let the caller choose whether to create ordinary isolated work another way.

## Rules

- Pool state is the source of truth; never infer ownership from directory names alone.
- Never delete a worktree during release.
- Never destroy unverified user work.
- Serialize state-file updates so concurrent acquisitions cannot claim the same slot.
