---
name: pr-comments-fix
description: Preview and apply selected pull-request review fixes after approval.
---

# Pull-request comment fixes

Address unresolved review threads in an isolated worktree.

## Workflow

1. Resolve the PR; detect stack membership, fetch unresolved top-level threads, exclude bot noise, sort oldest first, and create one visible task per actionable thread plus verification and commit gates.
2. If GitHub access is unavailable, request exported threads for a draft-only pass; do not claim the set is complete.
3. Before editing, check whether the current session is already on the PR's head branch in the main worktree. If so, skip isolation and edit there directly. Otherwise, ask the user whether to switch into an isolated single-branch worktree per `../../references/worktree-flow.md` or work directly on the branch; blocked isolation (if the user chooses isolation and it can't be created) blocks mutation.
4. For each actionable thread in source order:
   - classify it; read the referenced file and neighboring tests;
   - preview one proposed fix and obtain explicit approval;
   - apply only that fix; run focused verification and `pr-ci-check` for affected modules;
   - show the per-thread diff and result; obtain separate approval; create one new commit.
5. Keep questions unresolved and distinct. For a stack, offer bottom-to-top handling and one top-of-stack verification pass; never process dependent branches in parallel.
6. Before any push or thread resolution, apply `../../references/push-gate.md`, show the destination and affected threads, and obtain separate approval.
7. After the push succeeds, draft a short reply for every addressed thread (e.g. "Fixed in <sha> — ..."), show all drafts together, and obtain a separate approval — distinct from the push-gate approval — before posting them.

## Rules

- Keep the worktree available for inspection (when one was created).
- Stop and report partial progress if a write or verification fails.
