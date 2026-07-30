---
name: pr-comments-fix
description: Fetch unresolved review comments and apply selected fixes after approval.
---

# Pull-request comment fixes

Address unresolved review threads in an isolated worktree.

## Workflow

1. Resolve the pull request, detect stack membership, fetch unresolved top-level threads, exclude bot noise, and sort oldest first.
2. If GitHub access is unavailable, stop before claiming the comment set is complete and ask for exported threads if a draft-only pass is useful.
3. Categorize comments as bug, style, enhancement, or question.
4. Create a visible task for each actionable thread plus verification and commit gates.
5. Before editing, create an isolated worktree. Stop and ask if isolation is unavailable.
6. Read each referenced file and neighboring tests, then apply fixes in source order.
7. Run `pr-ci-check` on affected modules.
8. Present a table of thread, author, file, category, action, diff statistics, and questions. Wait for explicit approval before committing.
9. If approved, create one new commit summarizing addressed threads. Never amend.
10. For a stack, offer bottom-to-top handling and one top-of-stack verification pass.
11. Before any push or thread resolution, show the destination and affected threads and obtain separate explicit approval.

## Rules

- Never write to GitHub without confirmation.
- Never push, resolve threads, or commit automatically.
- Keep the worktree available for inspection.
- Stop and report partial progress if a write or verification fails.
