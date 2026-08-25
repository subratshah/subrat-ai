---
name: parallel-agents
description: Partition independent work across subagents with disjoint ownership and live progress.
---

# Parallel agents

Use this workflow when two or more useful workstreams can proceed independently. When Fleet invokes
this workflow internally, Fleet owns user communication and the already-approved mutation gate.

## Partition

1. Assign each task a stable task ID and dependencies; dispatch only a pending task whose dependencies
   are complete. Merge or serialize overlapping work.
2. Give every parallel task exclusive file, module, branch, PR, ticket, page, or external ownership. Never allow concurrent writers to one target.
3. Make each brief self-contained: goal, inputs, ownership, constraints, expected output, validation,
   and exactly one task owner.

## Dispatch and progress

1. Keep dependency-blocked work dormant and visible as `pending` in the durable plan. Do not spawn
   placeholder agents to simulate future task cards.
2. When dependency-ready work is spawned, make it a visible active task whose label begins with its
   stable task ID.
3. Launch ready workstreams together only after assigning each one exclusive mutable ownership.
4. Relay material results as they arrive, using `running`, `done`, or `blocked` for active state.
5. Start dependent work only after its upstream result is done. Synthesize only after every dispatched stream reaches a terminal state.

## Fallback

If delegation is unavailable, preserve the partition and ownership plan, label execution sequential, and run in the shortest safe order. Never claim concurrency.

## Rules

- Validate independence before dispatch.
- Never overlap write ownership.
- Never omit visible progress for a multi-workstream run.
- Preserve each invoked skill's approval and mutation gates inside delegated work.
- When called by Fleet with an exact approved delivery packet, do not seek a duplicate user approval
  or communicate outside Fleet's coordinator boundary.
