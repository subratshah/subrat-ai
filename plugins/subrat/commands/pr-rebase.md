---
description: Rebase a Graphite PR stack onto trunk using parallel worktree-isolated sub-agents per branch. Surfaces all conflicts for user review before touching the main repo. Does NOT push unless you pass --push.
argument-hint: "[--push] [--dry-run] [--skip-verify]"
allowed-tools: [Bash, Read, Glob, Grep, Edit, Agent, AskUserQuestion, PushNotification]
---

- Current stack: !`gt log --oneline 2>/dev/null || echo "Graphite not available"`
- Current branch: !`git branch --show-current`

# PR Stack Rebase — Parallel Worktree Mode

Rebase each branch in the stack **in parallel using isolated git worktrees**, collect conflict
reports from all branches simultaneously, surface everything to the user, verify each branch,
then push the full stack.

## Architecture

This command coordinates directly — it never does the rebase work itself. It dispatches one
`rebase-branch` sub-agent per branch, each in its own worktree, collects their reports, runs
verification per branch, and synthesizes the result.

```
This command (coordinator)
├── rebase-branch agent: feature-branch-c   → conflict report
├── rebase-branch agent: feature-branch-d   → conflict report
├── rebase-branch agent: feature-branch-a   → conflict report
└── rebase-branch agent: feature-branch-b   → conflict report
         ↓ (all run in parallel)
This command: collects reports, shows unified conflict summary, waits for user approval,
              runs /subrat:pr-ci-check per branch, pushes
```

---

## Step 1: Understand the stack

```bash
gt ls                       # full stack shape, ordered bottom → top
git branch --show-current   # confirm current branch
git fetch origin main       # update trunk ref
```

**First, confirm this branch is actually part of a Graphite stack.** Check `gt ls` / `gt log --short` output: the current branch must be Graphite-tracked and have a parent and/or children in the stack. If it is untracked or stands alone (no stack), this is not a stack rebase — stop and tell the user, offering a plain single-branch rebase onto trunk instead:
```bash
git fetch origin main && git rebase origin/main
```
Only continue with the parallel worktree flow below when the branch is part of a multi-branch Graphite stack.

Extract the ordered list of branches and their parent relationships. Record:
- Branches in order: `[branch-0, branch-1, branch-2, ...]` (bottom → top)
- Each branch's parent (branch below it, or `main` for the bottom)
- Each branch's associated PR number (`gh pr list --json headRefName,number`)

---

## Step 2: Dispatch `rebase-branch` in parallel (one per branch)

For **each branch** in the stack, dispatch the `rebase-branch` agent — see
`references/worktree-flow.md` (per-branch flow) for the isolation contract. All agents run **in
parallel**: dispatch all at once before waiting for any result.

Give each dispatch:
- `BRANCH_NAME`
- `PARENT_BRANCH` (the branch directly below it in the stack, or `main`)
- `PR_NUMBER`

Each `rebase-branch` agent rebases its branch onto its parent inside an isolated worktree,
documents/attempts-resolution of conflicts, keeps the worktree alive, and returns a structured
report (see `agents/rebase-branch.md` for the exact format: `BRANCH`, `PR`, `WORKTREE_PATH`,
`HEAD_SHA`, `REBASE`, `CONFLICTS`, `BLOCKER`).

If `--skip-verify` or `--skip-compile` is passed, note it — it affects Step 4, not this dispatch.

---

## Step 3: Collect all reports

Wait for all sub-agents to return. Parse each structured report.

Build a unified conflict summary grouped by severity:

### Conflicts needing user input
List every `NEEDS_USER_INPUT` conflict across all branches with the recommended resolution. For each:
```
Branch: feature/my-feature
File: module-a/src/.../MyScreen.kt
Ours (feature/my-feature): Added new wrapper around LazyColumn
Theirs (feature/other-branch): Refactored LazyColumn to use new adapter
Recommended: Keep both — apply wrapper around new adapter. CONFIRM?
```

### Auto-resolved conflicts
List conflicts that were cleanly resolved, for user visibility.

Present a rebase-only table:

| Branch | PR | Rebase | Conflicts |
|--------|----|--------|-----------|
| feature-branch-c | #1119 | ✅ | none |
| feature-branch-d | #1124 | ✅ | 1 auto |
| feature-branch-a | #1125 | ⚠️ | 1 needs input |
| feature-branch-b | #1146 | ✅ | none |

Then show each `NEEDS_USER_INPUT` conflict in detail and wait for the user to confirm the
resolution for each via `AskUserQuestion`.

**Do NOT proceed to verification until all conflicts are resolved and the user has approved.**

For any branch where the user provided conflict resolution instructions, apply them inside that
branch's worktree (the `WORKTREE_PATH` from its report) and continue the rebase there:
```bash
git add <file> && git rebase --continue
```

---

## Step 4: Verify each branch

Unless `--skip-verify` was passed, for **each branch**, `cd` into its `WORKTREE_PATH` and run
`/subrat:pr-ci-check` there (pass `--skip-compile` through if the user passed it) to lint, test,
and API-dump the changed Gradle modules. Collect per-branch:

```
ktlint: PASS | FAIL | CHANGES_APPLIED
tests: PASS | FAIL (<count> tests, module: <module>)
api_dump: NO_CHANGES | CHANGED | SKIPPED
ktlint_changes: <list of files ktlint modified, or "none">
READY_TO_PUSH: YES | NO
BLOCKER: <reason if NO, else "none">
```

If `--skip-verify` was passed, mark every branch's verify columns `SKIPPED` and `READY_TO_PUSH: YES`
(subject to rebase/conflict status).

Present the full unified table:

| Branch | PR | Rebase | Conflicts | ktlint | Tests | API | Ready |
|--------|----|--------|-----------|--------|-------|-----|-------|
| feature-branch-c | #1119 | ✅ | none | ✅ | ✅ 12 | — | ✅ |
| feature-branch-d | #1124 | ✅ | 1 auto | ✅ | ✅ 8 | — | ✅ |
| feature-branch-a | #1125 | ⚠️ | 1 resolved | ✅ | ✅ 15 | — | ✅ |
| feature-branch-b | #1146 | ✅ | none | ✅ | ✅ 9 | — | ✅ |

List any verification failures separately, with root cause.

---

## Step 5: Fold worktrees back into the main repo

For each branch with `READY_TO_PUSH: YES`, apply its rebased state from the worktree back onto the
main repo branch:

```bash
git checkout <branch>
git reset --hard <worktree-branch-head-sha>   # HEAD_SHA reported by rebase-branch, or updated after conflict-resolution/verify fixes
```

For branches with `READY_TO_PUSH: NO`, leave them as-is and report the blocker — do not fold them
back.

---

## Step 6: Final push

**Default: do NOT push.** Show the full conflict + verification report and stop. Only push if the
user explicitly passed `--push` or confirms after seeing the report.

Follow the mandatory confirmation gate in `references/push-gate.md` before any `gt submit`.

```bash
gt submit --no-interactive --force
```

`--force` is required — rebasing rewrites history on all branches.

---

## Step 7: Report

Always show this summary at the end, regardless of whether push happened:

### Stack Summary

| Branch | PR | Files Changed | Insertions | Deletions | Total Lines | Commits |
|--------|----|--------------|------------|-----------|-------------|---------|
| feature-branch-c | #1119 | 8 | +340 | -28 | 368 | 3 |
| feature-branch-d | #1124 | 5 | +210 | -14 | 224 | 2 |
| feature-branch-a | #1125 | 11 | +580 | -95 | 675 | 4 |
| feature-branch-b | #1146 | 14 | +899 | -232 | 1131 | 2 |
| **Total** | | **38** | **+2029** | **-369** | **2398** | **11** |

Generate this by running for each branch:
```bash
git diff --stat <parent-branch>...<branch> | tail -1
git log --oneline <parent-branch>..<branch> | wc -l
```

Also include:
- Conflict summary: auto-resolved vs user-resolved vs pending
- Verification results: ktlint, tests, API dump per branch
- Push status: pushed (with PR URLs) or pending `--push`

Once you have computed the final counts (N clean branches, M branches with conflicts), call `PushNotification` before presenting the table to the user:
- If all branches are conflict-free: `message="Rebase done — N branches clean, ready to push"`, `status="proactive"`
- If any branches have unresolved conflicts: `message="Rebase done — N branches clean, M conflicts need resolution"`, `status="proactive"`

---

## Flags
- `--push` — push full stack after approval
- `--dry-run` — run all agents, show report, do NOT push
- `--skip-verify` — rebase only, skip lint/tests/api
- `--skip-compile` — skip tests + API dump, ktlint only

## Conflict Policy

- **Never auto-resolve ambiguous conflicts** — surface to user with a recommended resolution
- **Never use `git checkout --ours/--theirs`** without user instruction
- Unambiguous conflicts (non-overlapping changes, pure additions) may be auto-resolved — but must
  appear in the report
- Always show both sides before recommending

## Important

- `rebase-branch` agents run in isolated worktrees — they cannot interfere with each other or the
  main repo
- Dispatch ALL `rebase-branch` agents simultaneously before waiting for any result
- Each `rebase-branch` prompt is **fully self-contained** — no shared context
- If a PR is already merged, stop and ask the user before touching that branch
- Do NOT push without explicit user approval after Step 4/6

Input: $ARGUMENTS
