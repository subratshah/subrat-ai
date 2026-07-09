# Worktree-isolated edit flow

Shared `EnterWorktree` → edit → `ExitWorktree` sequence for any flow that applies file edits
that need local verification before they're safe to land on the working branch. Referenced by
`pr-ci-fix` and `pr-comments-fix` (single-branch case), and by any per-branch rebase agent that
needs the same isolation applied independently to each branch in a stack.

## Single-branch flow

**Before applying any file edits:**

1. Resolve whatever identifier scopes this run (e.g. PR number, comment batch).
2. Call `EnterWorktree(name="<flow>-<identifier>")` — e.g. `name="ci-fix-1234"` or
   `name="pr-comments-fix-4217"`. This creates an isolated worktree so the main working branch
   stays clean if verification fails mid-fix. All subsequent Edit calls and file-modifying Bash
   commands happen inside this worktree.

**After all fixes are applied and local verification passes:**

3. Call `ExitWorktree(action="keep")`.
4. Report the worktree path to the user (as returned by `EnterWorktree`, e.g.
   `.claude/worktrees/<flow>-<identifier>`) so they can inspect it, `git checkout` there, and
   push manually if desired. The main branch remains untouched.

The sequence is always: **EnterWorktree → all Edits → ExitWorktree(keep)**. If verification
fails, keep the worktree open, fix the remaining issues, and re-verify before exiting — never
exit on a failing verification.

## Per-branch flow (stacks)

When the work spans multiple branches (e.g. rebasing every branch in a Graphite stack), apply
the same isolation **independently to each branch**, in parallel:

- Dispatch one sub-agent per branch, each with `isolation: "worktree"` (or an explicit
  `EnterWorktree(name="<flow>-<branch-name>")` at the start of its own steps).
- Each sub-agent's edits/rebase/verification happen only inside its own worktree — no shared
  state between branches, no branch can interfere with another or with the main repo.
- Each sub-agent exits its worktree (or the coordinator tears it down) once it has produced its
  structured report; the coordinator applies confirmed results back to the main repo branches
  only after collecting all reports and getting user approval (see `references/push-gate.md`
  for the push-confirmation step that follows).

This generalizes the single-branch flow above to N branches without changing the underlying
contract: isolate, edit, verify, then only fold back into the main repo/branch once verification
(and, where applicable, user approval) has passed.
