# Delivery contract

Captain, Ship, and Fleet use this contract for approved local delivery. It defines capability
boundaries; `result-contract.md` remains the result-envelope owner.

## Delivery packet

The coordinator must provide one packet with:

- `routeId`, goal, source artifact references, and measurable acceptance criteria.
- Repository, base revision, owned paths, excluded paths, and allowed effects.
- Required checks, selected review lenses, isolation selection, and `repairBudget: 1`.
- Proposed local commit message and exact approved local mutation scope.

Reject a packet that omits an item, overlaps another active writer, authorizes an external write, or
does not identify a verifiable completion condition. A changed path, behavior, target, acceptance
criterion, commit intent, or external effect invalidates the approval and returns control to Captain.

## Ship

Ship owns one cohesive implementation task. It must:

1. Inspect the target and all callers needed to locate the root cause.
2. Verify the packet scope and current workspace ownership before editing.
3. Use the current workspace unless the packet requires Treehouse isolation.
4. Make the smallest in-scope change, including the smallest runnable regression check for
   non-trivial logic.
5. Run the packet's focused checks and the selected read-only review.
6. Apply at most one evidence-backed repair, then rerun affected checks and review.
7. Stop without staging or committing when a required check fails twice, evidence is insufficient,
   or the scope changes.
8. Show the final diff, stage only owned files, and create the approved new local commit.

Ship returns the result envelope with changed paths, verification evidence, review outcome, commit
identity when created, limitations, and remaining work. It never dispatches parallel mutating work,
pushes, opens a pull request, publishes, or communicates directly with the user.

## Fleet task graph

Fleet may run only when at least two useful tasks are independent. Each task has a stable ID, title,
description, dependencies, exclusive ownership, inputs, expected output, validation, and one owner.

States are `pending`, `running`, `done`, and `blocked`. Dispatch only a pending task whose
dependencies are done. A worker owns exactly one task. Merge or serialize tasks with overlapping
write ownership; never run them concurrently.

Fleet gives every mutating task an isolated Treehouse worktree and a Ship packet. Scouts remain
read-only. Fleet collects all terminal results, integrates completed Ship commits in dependency order,
runs combined verification, and may make one coordinated in-scope repair before returning one result
to Captain. If delegation or isolation is unavailable, preserve the task graph and run it sequentially
when that remains safe; otherwise return blocked.

## Coordinator boundaries

Captain selects the route, grants the exact local authority, validates evidence, and owns the final
response. Fleet owns only its internal task graph and Ship workers. Ship owns only one approved task.
No lower-level coordinator may reinterpret requirements, expand scope, approve a new effect, or hide a
failed task.
