# Worktree-isolated edit flow

Use this flow for edits that need local verification before they can affect the working branch.
It is referenced by `pr-ci-fix`, `pr-comments-fix`, and per-branch rebase work.

## Single branch

| Step | Action |
|---|---|
| Scope | Resolve an identifier, such as a PR number or comment batch. |
| Isolate | Call `EnterWorktree(name="<flow>-<identifier>")`. All edits and file-modifying commands run there. |
| Verify | Run local verification in the worktree. On failure, keep it open, fix, and re-verify. |
| Keep | Only after verification passes, call `ExitWorktree(action="keep")` and report the worktree path. |

The main branch remains untouched. Never exit a failing worktree.

## Per-branch flow (stacks)

When work spans a stack, repeat the single-branch contract independently for every branch.

| Phase | Rule |
|---|---|
| Dispatch | One isolated worktree per branch, in parallel. |
| Work | Each sub-agent edits, rebases, and verifies only its own worktree. |
| Report | Return structured results; no branch changes are applied to the main repo yet. |
| Fold back | The coordinator collects results and gets user approval before applying confirmed changes. Use `references/push-gate.md` before any push. |

No worktree shares mutable branch state with another.
