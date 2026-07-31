---
name: pr-rebase
description: Restack a branch stack onto trunk with explicit conflict and push gates.
---

# Sequential stack restack

Restack bottom to top in one isolated worktree because each child depends on its parent's newly rewritten tip.

## Workflow

1. Verify Graphite availability and confirm the current branch belongs to a multi-branch stack. Offer a separate single-branch rebase when it does not.
2. Fetch trunk and record the ordered branches, parent relationships, pull-request numbers, and every pre-rebase tip before changing history.
3. Create one isolated restack worktree following `../../references/worktree-flow.md`. Stop and ask if safe isolation is unavailable.
4. Rebase the bottom branch onto current trunk.
5. For each child, replay only its own commits onto the parent's newly rebased tip using the recorded old parent tip as the cut point.
6. A blocked parent blocks every child above it. Record those branches as blocked rather than continuing on stale bases.
7. For each conflict, show both sides and a recommended resolution. Resolve unambiguous additions only when policy allows; obtain explicit instructions for ambiguity.
8. After all conflicts are approved and resolved, run `pr-ci-check` per branch unless verification was explicitly skipped.
9. Report old and new tips, conflicts, checks, changed-file totals, commits, and readiness for every branch.
10. Keep the isolated worktree for inspection. Never reset the user's main checkout.
11. Default to no push. If push was requested, show the full report and run `../../references/push-gate.md` before force-updating the stack.

## Fallback

If Graphite, Git, remote access, or worktree isolation is unavailable, stop before rewriting history and identify the smallest setup action needed under `../../references/tool-fallbacks.md`.

## Rules

- Never rebase children in parallel.
- Never use blanket ours/theirs conflict resolution.
- Never discard main-worktree changes.
- Never push rewritten history without approval after verification.
