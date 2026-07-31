---
name: fleet
description: Run isolated ship and scout workstreams under a user-approved delivery gate.
---

# Fleet

Coordinate multiple isolated tasks under one delivery policy.

## Workflow

1. Split the request into disjoint `ship` (code-changing) and `scout` (read-only) tasks. Show identifier, kind, ownership, goal, and fleet gate; obtain approval before dispatching or acquiring worktrees.
2. Read the `local`, `branch`, or `pull-request` gate. Default an absent or invalid gate to `local` and state it.
3. Acquire one isolated worktree per task, delegate with exclusive ownership, and keep visible progress. Scouts remain read-only; ships may verify and create a local commit but never push.
4. Release each pooled worktree after completion or failure. Apply the selected gate to completed ships:
   - `local`: retain the worktree and report its path; do not push.
   - `branch`: show the proposed destination and pull-request details, obtain explicit approval through `../../references/push-gate.md`, then publish the branch and create a pull request.
   - `pull-request`: run the full `pr-raise` workflow, including its verification and push gates.
8. Report shipped outcomes, scout findings, failures, and declined gates.

## Fallback

If isolation or delegation is unavailable, report the missing capability and block concurrent mutation. Return any safe scout findings; do not run code-writing tasks concurrently in the main worktree.

## Rules

- Never dispatch before the split is approved.
- Never overlap ownership.
- Every task receives an isolated worktree.
- No branch or pull request is published without explicit approval.
