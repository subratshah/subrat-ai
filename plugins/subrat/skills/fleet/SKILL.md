---
name: fleet
description: Run two or more independent Ship and scout workstreams under a user-approved delivery gate, then integrate and verify their combined local result.
---

# Fleet

Coordinate a dependency-aware set of independent tasks under one delivery policy. Read
`../../references/delivery-contract.md` before dispatching.

## Workflow

1. Require at least two useful tasks that can proceed without another task's concrete output. Merge or
   serialize sequential and overlapping work; return Ship to Captain for one cohesive task.
2. Define each task's stable ID, goal, dependencies, exclusive ownership, inputs, expected output,
   validation, and Ship or scout kind. Show the graph and exact Fleet gate before dispatching.
3. Read the `local`, `branch`, or `pull-request` gate. Default an absent or invalid gate to `local` and state it.
4. Use the `parallel-agents` contract internally: start only dependency-ready tasks, give every worker
   exactly one task, and keep `pending`, `running`, `done`, and `blocked` progress visible.
5. Acquire one isolated Treehouse worktree per mutating Ship task. Scouts remain read-only. Each Ship
   receives the approved delivery packet, verifies its own scope, and may create a local commit but
   never push.
6. Collect terminal results, integrate completed Ship commits in dependency order, run combined
   verification, and make no more than one coordinated evidence-backed repair. Keep blocked and
   conflicting work visible; do not claim a combined result passed without direct evidence.
7. Release each pooled worktree after completion or failure. Apply the selected gate to completed ships:
   - `local`: retain the worktree and report its path; do not push.
   - `branch`: show the proposed destination and pull-request details, obtain explicit approval through `../../references/push-gate.md`, then publish the branch and create a pull request.
   - `pull-request`: run the full `pr-raise` workflow, including its verification and push gates.
8. Report integrated outcomes, scout findings, terminal task state, combined verification, failures,
   and declined gates to Captain.

## Fallback

If isolation or delegation is unavailable, preserve the dependency graph and run it sequentially only
when the approved packet remains safe. Otherwise block concurrent mutation. Return any safe scout
findings; never run code-writing tasks concurrently in the main worktree.

## Rules

- Never dispatch before the task graph is approved.
- Never overlap ownership or treat a sequential dependency as parallel work.
- Every mutating task receives an isolated worktree and a Ship packet.
- Do not expose internal Ship workers as peer Captain route nodes.
- No branch or pull request is published without explicit approval.
