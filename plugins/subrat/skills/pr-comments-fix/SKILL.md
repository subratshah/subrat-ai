---
name: pr-comments-fix
description: Fetch unresolved pull-request review threads, preview each selected fix, and commit every approved fix separately after verification.
---

# Pull-request comment fixes

Address unresolved review threads in an isolated worktree.

## Workflow

1. Resolve the PR; detect stack membership, fetch unresolved top-level threads, exclude bot noise, sort oldest first, and create one visible task per actionable thread plus verification and commit gates.
2. If GitHub access is unavailable, request exported threads for a draft-only pass; do not claim the set is complete.
3. Before editing, create the isolated single-branch worktree required by `references/worktree-flow.md`; blocked isolation blocks mutation.
4. For each actionable thread in source order:
   - classify it; read the referenced file and neighboring tests;
   - preview one proposed fix and obtain explicit approval;
   - apply only that fix; run focused verification and `pr-ci-check` for affected modules;
   - show the per-thread diff and result; obtain separate approval; create one new commit.
5. Keep questions unresolved and distinct. For a stack, offer bottom-to-top handling and one top-of-stack verification pass; never process dependent branches in parallel.
6. Before any push or thread resolution, apply `references/push-gate.md`, show the destination and affected threads, and obtain separate approval.

## Rules

- Never write to GitHub without confirmation.
- Never edit, commit, push, or resolve threads without the relevant per-fix or final explicit approval.
- Keep the worktree available for inspection.
- Stop and report partial progress if a write or verification fails.
