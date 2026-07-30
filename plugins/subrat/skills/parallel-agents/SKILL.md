---
name: parallel-agents
description: Partition independent work across subagents with disjoint ownership and live progress.
---

# Parallel agents

Use this workflow when two or more useful workstreams can proceed independently.

## Partition

1. Separate independent tasks from dependencies; merge or serialize overlapping work.
2. Give every parallel task exclusive file, module, branch, PR, ticket, page, or external ownership. Never allow concurrent writers to one target.
3. Make each brief self-contained: goal, inputs, ownership, constraints, expected output, and validation.

## Dispatch and progress

1. Launch independent workstreams together when background delegation is available.
2. Keep visible state: `running`, `complete`, `failed`, or `blocked`; relay material results as they arrive.
3. Start dependent work only after its upstream result completes. Synthesize only after every dispatched stream reaches a terminal state.

## Fallback

If delegation is unavailable, preserve the partition and ownership plan, label execution sequential, and run in the shortest safe order. Never claim concurrency.

## Rules

- Validate independence before dispatch.
- Never overlap write ownership.
- Never omit visible progress for a multi-workstream run.
- Preserve each invoked skill's approval and mutation gates inside delegated work.
