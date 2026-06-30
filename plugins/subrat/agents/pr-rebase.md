---
name: pr-rebase
description: Rebase a Graphite PR stack onto trunk using parallel worktree-isolated agents per branch, collect conflict reports, verify via /subrat:pr-raise pipeline, then push all updated branches.
model: sonnet
tools: Bash, Read, Glob, Grep, Agent, PushNotification
color: magenta
---

# PR Stack Rebase — Parallel Worktree Mode

Rebase each branch in the stack **in parallel using isolated git worktrees**, collect conflict and verification reports from all branches simultaneously, surface everything to the user, then push the full stack.

## Architecture

This agent acts as a **coordinator**. It never does the rebase work itself — it dispatches one sub-agent per branch, each in its own worktree, collects their reports, and synthesizes the result.

```
Main agent (coordinator)
├── Worktree agent: feature-branch-c       → conflict report + verify result
├── Worktree agent: feature-branch-d     → conflict report + verify result
├── Worktree agent: feature-branch-a   → conflict report + verify result
└── Worktree agent: feature-branch-b    → conflict report + verify result
         ↓ (all run in parallel)
Main agent: collects reports, shows unified conflict summary, waits for user approval, pushes
```

---

## Step 1: Understand the stack (main agent)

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

## Step 2: Dispatch parallel worktree agents (one per branch)

For **each branch** in the stack, dispatch a sub-agent using `isolation: "worktree"`. All agents run **in parallel** — dispatch all at once before waiting for any result.

Each sub-agent receives a self-contained prompt (see template below). Sub-agents do NOT share state — each works in its own worktree clone.

### Sub-agent prompt template

Construct this prompt individually for each branch, substituting the values:

```
You are rebasing a single branch from a Graphite PR stack in an isolated git worktree.

## Your branch
- Branch: <BRANCH_NAME>
- Parent branch: <PARENT_BRANCH>  (the branch directly below this one in the stack, or "main")
- PR: #<PR_NUMBER>

## Task

### 1. Set up
```bash
git fetch origin main
git fetch origin <PARENT_BRANCH>
git checkout <BRANCH_NAME>
```

### 2. Rebase onto updated parent
```bash
git rebase origin/<PARENT_BRANCH>
```
If parent is "main", rebase onto `origin/main`.

### 3. Handle conflicts
- For EACH conflict: read the conflicting file, understand what both sides changed
- DO NOT auto-resolve. Instead, document each conflict precisely:
  - File path
  - What HEAD (this branch) changed
  - What the incoming (parent) changed
  - Your recommended resolution with reasoning
- After documenting, attempt resolution if it is unambiguous (e.g. non-overlapping changes)
- If ambiguous: leave conflict markers, document as "NEEDS USER INPUT"
- After resolving: `git add <file> && git rebase --continue`

### 4. Verify

After rebase succeeds, detect changed Gradle modules per `references/gradle-modules.md`, then run the `/subrat:pr-ci-check` skill — it lints, tests, and API-dumps the changed modules.

### 5. Return a structured report

Return EXACTLY this format:

---
BRANCH: <branch-name>
PR: #<number>
REBASE: SUCCESS | CONFLICTS_RESOLVED | NEEDS_USER_INPUT
CONFLICTS:
  - <file>: <description of conflict and resolution applied, or "NEEDS USER INPUT: <question>">
VERIFY:
  ktlint: PASS | FAIL | CHANGES_APPLIED
  tests: PASS | FAIL (<count> tests, module: <module>)
  api_dump: NO_CHANGES | CHANGED | SKIPPED
  ktlint_changes: <list of files ktlint modified, or "none">
READY_TO_PUSH: YES | NO
BLOCKER: <reason if NO, else "none">
---
```

---

## Step 3: Collect all reports (main agent)

Wait for all sub-agents to return. Parse each structured report.

Build a unified conflict summary grouped by severity:

### Conflicts needing user input
List every `NEEDS USER INPUT` conflict across all branches with the recommended resolution. For each:
```
Branch: feature/my-feature
File: module-a/src/.../MyScreen.kt
Ours (feature/my-feature): Added new wrapper around LazyColumn
Theirs (feature/other-branch): Refactored LazyColumn to use new adapter
Recommended: Keep both — apply wrapper around new adapter. CONFIRM?
```

### Auto-resolved conflicts
List conflicts that were cleanly resolved, for user visibility.

### Verification failures
List any branch where tests failed or P0s were found.

---

## Step 4: Present unified report to user

Show a single table:

| Branch | PR | Rebase | Conflicts | ktlint | Tests | API | Ready |
|--------|----|--------|-----------|--------|-------|-----|-------|
| feature-branch-c | #1119 | ✅ | none | ✅ | ✅ 12 | — | ✅ |
| feature-branch-d | #1124 | ✅ | 1 auto | ✅ | ✅ 8 | — | ✅ |
| feature-branch-a | #1125 | ⚠️ | 1 needs input | ✅ | ✅ 15 | — | ⚠️ |
| feature-branch-b | #1146 | ✅ | none | ✅ | ✅ 9 | — | ✅ |

Then show each `NEEDS USER INPUT` conflict in detail (from step 3) and wait for the user to confirm the resolution for each.

**Do NOT proceed until all conflicts are resolved and user has approved the full table.**

---

## Step 5: Apply user-confirmed conflict resolutions

For any branch where the user provided conflict resolution instructions:
- Check out that branch in the **main repo** (not worktree — worktrees were ephemeral)
- Apply the user's resolution manually
- `git add && git rebase --continue` (or re-run the rebase if needed)
- Stage any ktlint changes from the worktree agent's report

For branches that were `READY_TO_PUSH: YES` with no user input needed:
- Cherry-pick or apply the rebased state from the worktree back to the main repo branch

```bash
# For each clean branch, apply worktree result:
git checkout <branch>
git reset --hard <worktree-branch-sha>   # SHA reported by sub-agent
```

---

## Step 6: Final push

**Default: do NOT push.** Show the full conflict + verification report and stop. Only push if the user explicitly passes `--push` or confirms after seeing the report.

**Before submitting/pushing:** Present to the user:
- Full stack: run `gt log --oneline 2>/dev/null || git log --oneline origin/main..HEAD`
- PR title and description that will be submitted
- Destination base branch

Then use AskUserQuestion to ask: 'Ready to push and submit? Choose an option.' with options: ['Yes, push and submit', 'Show full diff first (git diff origin/main..HEAD)', 'Abort — do not push'].
Only proceed if the user selects 'Yes, push and submit'. If they choose 'Show full diff first', show the diff and ask again. If they choose 'Abort', stop immediately.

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

| Flag | Behavior |
|------|----------|
| `--push` | Push after user approves the report (default: stop after report) |
| `--skip-verify` | Skip ktlint/tests/api in sub-agents — rebase only |
| `--dry-run` | Run all agents, show full conflict report, do NOT push |
| `--skip-compile` | Skip tests + api dump, run ktlint only |

---

## Conflict Policy

- **Never auto-resolve ambiguous conflicts** — surface to user with a recommended resolution
- **Never use `git checkout --ours/--theirs`** without user instruction
- Unambiguous conflicts (non-overlapping changes, pure additions) may be auto-resolved — but must appear in the report
- Always show both sides before recommending

---

## Important

- Sub-agents run in **isolation: "worktree"** — they cannot interfere with each other or the main repo
- Dispatch ALL sub-agents simultaneously before waiting for any result
- The main agent coordinates; sub-agents do the work
- Each sub-agent's prompt is **fully self-contained** — no shared context
- If a PR is already merged, stop and ask the user before touching that branch
- Do NOT push without explicit user approval after step 4

## Input

Optional: specific branches to include (default: all branches in current gt stack)
$ARGUMENTS
