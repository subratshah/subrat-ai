# Pooled worktree manager

A **pooled** alternative to `references/worktree-flow.md`'s one-shot pattern. Use this for
flows that make repeated or concurrent worktree requests within a single session — e.g. a
fleet orchestrator dispatching N crewmate agents — where paying full `EnterWorktree`
create/teardown cost on every request is wasteful.

`worktree-flow.md` is untouched: `pr-ci-fix` and `pr-comments-fix` keep calling
`EnterWorktree` → edit → `ExitWorktree` directly for their single, short-lived isolation
need. This mechanism is **opt-in** for new capabilities that need to acquire/release many
worktrees over a session and want idle ones reused instead of recreated.

## State file

A JSON array at `.claude/worktrees/.pool-state.json` (same directory existing worktrees
already live under). Each entry:

```json
{
  "path": ".claude/worktrees/pool-1",
  "status": "idle",
  "owner": null,
  "createdAt": "2026-07-09T10:00:00Z",
  "lastUsedAt": "2026-07-09T10:05:00Z"
}
```

- `status` is `"idle"` or `"in-use"`.
- `owner` is a free-form identifier for whoever currently holds the slot (e.g. a crewmate
  agent id); `null` when idle.
- The pool is **unbounded** — no fixed max size. It grows as needed, and entries only ever
  transition to `"idle"` (never deleted), so repeated runs get cheaper over time as more
  slots become available for reuse.

## pool-acquire(owner)

1. Read `.claude/worktrees/.pool-state.json`. If it doesn't exist, create it with `[]`.
2. Look for an entry with `status: "idle"`.
3. **If one is found, reuse it:**
   - `git -C <path> fetch origin`
   - `git -C <path> clean -fdx` to wipe untracked/ignored cruft.
   - `git -C <path> checkout <default-branch> && git -C <path> reset --hard origin/<default-branch>`
     to reset to latest trunk.
   - If any of the above fails (worktree state is unrecoverable), do **not** block — fall
     through to step 4 and create a fresh slot instead.
   - On success, update the entry: `status: "in-use"`, `owner: <owner>`, `lastUsedAt: now`.
   - Return `<path>`.
4. **If none idle (or reuse failed):** create a new slot — call
   `EnterWorktree(name="pool-<n>")` (or a plain `git worktree add` if operating outside the
   EnterWorktree helper), where `<n>` is the next unused pool index. Append a new entry with
   `status: "in-use"`, `owner: <owner>`, `createdAt: now`, `lastUsedAt: now`. Return the new
   path.
5. Write the updated state file back.

## pool-release(path)

1. Read the state file, find the entry matching `path`.
2. Set `status: "idle"`, `owner: null`, `lastUsedAt: now`.
3. Write the state file back.
4. Do **not** delete the worktree directory — leaving it in place is what makes it a pool;
   the next `pool-acquire` reuses it instead of paying worktree-create cost again.

## pool-status

A lightweight read-only check, meant to be callable from a status view later (e.g.
extending `pr-status`) — not wired up yet, just the read pattern:

1. Read `.claude/worktrees/.pool-state.json`.
2. Print one line per entry: `path`, `status`, `owner`, and age (`now - lastUsedAt`).
3. No mutation — this is a pure inspection step.

## Important

- Never delete a worktree directory as part of `pool-release` — only mark it `idle`.
- If a worktree's git state looks unrecoverable on `pool-acquire` (clean/checkout/reset
  fails), fall back to creating a brand-new slot rather than blocking the caller.
- The state file is the single source of truth for pool membership — always read-modify-write
  it inside acquire/release, don't infer state from the filesystem alone.
