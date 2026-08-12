---
name: parallel-agents
description: Partition independent work across subagents with disjoint ownership and live progress. Use when two or more parts of a request can proceed independently, when a task needs several separate investigations or edits, or when delegating work would keep heavy searching and file reading out of the main context.
---

# Parallel agents

Run each independent workstream in its own subagent so its searching, reading, and tool output stay
out of the coordinator, which keeps only the plan, visible state, and returned results. When Fleet
invokes this workflow, Fleet owns user communication and the approved mutation gate.

## Partition

1. Give each task a stable ID and dependencies; dispatch only when its dependencies are done. Merge or
   serialize overlapping work.
2. Give each task exclusive file, module, branch, PR, ticket, page, or external ownership. Never allow
   concurrent writers to one target.
3. Make each brief self-contained — goal, inputs, ownership, constraints, expected output, validation,
   one owner. A subagent has no shared history, so restate facts instead of citing the conversation.

## Delegate

1. Delegate every dispatched workstream, including read-only investigation. Work in the coordinator
   only for a trivial edit or when delegation is unavailable.
2. Match each worker to the cheapest tier that can finish its task, and say why: a lightweight
   explore or lookup agent for bounded search, retrieval, and verbose test, build, or lint runs; a
   mid tier for routine implementation; the strongest tier only for architecture, subtle debugging,
   cross-cutting refactors, or security and correctness review. Escalate after a `partial` or
   `blocked` reasoning result rather than over-provisioning every stream.
3. Require a compact result — status, summary, sourced evidence, artifacts, limitations, suggested
   next — per `../../references/result-contract.md`, with `../../references/agent-contract.md` for
   read-only lenses. Never have a worker echo file contents, full command output, or transcripts.
4. Keep raw investigation in the worker; re-read in the coordinator only to verify a claim or make an
   integrating edit.
5. Refine through follow-up messages when the host can message a live agent session; otherwise
   dispatch a fresh brief carrying the prior result forward.

## Dispatch and progress

1. Launch dependency-ready streams together, then continue independent coordinator work instead of
   polling. Do not spawn placeholder agents to simulate future task cards.
2. Keep `pending`, `running`, `done`, or `blocked` visible; relay material results as they arrive.
   Label active work with its stable task ID.
3. Pass an upstream worker's returned result forward verbatim, never a reconstruction.
4. Synthesize only after every stream is terminal. Synthesis, approval, and user communication stay
   with the coordinator.

## Fallback

If delegation, a tier, or live-session messaging is unavailable, name the gap per
`../../references/tool-fallbacks.md` and use the closest available option. Without delegation, keep
the partition, label execution sequential, report the shared context, and never claim concurrency.

## Rules

- Validate independence before dispatch; never overlap write ownership.
- Never redo a delegated worker's investigation in the coordinator.
- Never omit visible progress for a multi-workstream run.
- Preserve each invoked skill's approval and mutation gates inside delegated work.
- Workers never collect approval, message the user, or dispatch their own workstreams.
- Under Fleet's approved delivery packet, seek no duplicate approval and communicate only through Fleet.
