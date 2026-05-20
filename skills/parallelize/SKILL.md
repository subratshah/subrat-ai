---
name: parallelize
description: >
  Use when the user asks Claude to parallelize work, speed up a multi-part task, or maximize
  throughput across independent workstreams. Also trigger proactively when given 3+ clearly
  independent tasks that have no ordering dependency between them.
version: 1.0.0
argument-hint: "[task description or paste your task list]"
allowed-tools: [Read, Bash, Glob, Grep, Agent]
category: orchestration
tags: [parallel, agents, orchestration, throughput, workstreams, concurrent]
keywords: [parallelize, parallel agents, orchestrate, concurrent, multi-agent, workstreams, speed up, simultaneously]
workflow_stage: execution
interactive: false
---

## Goal

Break a multi-part task into independent workstreams, dispatch them as parallel agents, then
synthesize the results. This is the general-purpose orchestrator — use it any time multiple
things can be done concurrently.

## Phase 1 — Decompose

Read the task or task list carefully and classify each subtask:

- **Independent**: no shared state, no output-feeds-input dependency → **parallel bucket**
- **Sequential**: one result feeds the next → **sequential chain** (note order)

Build a mental dependency graph. Announce the buckets to the user before dispatching.

## Phase 2 — Assign Models

Apply the model rules from CLAUDE.md per workstream:

| Workstream type | Model |
|---|---|
| Read-only research, file searches, grep, git log | `haiku` |
| Architecture decisions, systematic debugging, plan evaluation | `opus` |
| Everything else (implementation, Jira, writing, analysis) | `sonnet` |

## Phase 3 — Parallel Dispatch

Send **ALL independent agents in a single message** (multiple Agent tool calls in one turn).

Each agent prompt must be:
- **Self-contained**: include all context it needs — do not assume the agent can see the conversation.
- **Scoped**: state exactly which files, modules, or systems to touch.
- **Output-explicit**: end the prompt with:
  > Return: (1) summary of findings/changes, (2) any blockers or conflicts, (3) files touched.

Example dispatch (3 agents in one message):
```
Agent(description="Search for usage of X", subagent_type="Explore", model="haiku", prompt="...")
Agent(description="Implement feature Y", subagent_type="general-purpose", model="sonnet", prompt="...")
Agent(description="Write tests for Z", subagent_type="general-purpose", model="sonnet", prompt="...")
```

## Phase 4 — Sequential Chains

After the parallel batch completes, run dependent tasks in order. Feed prior agent output
as explicit context in each subsequent prompt — don't rely on the agent inferring it.

## Phase 5 — Synthesize

After all agents finish:

1. Read every agent summary.
2. Check for conflicts: did two agents touch the same file?
3. Report to the user:
   - **Done**: what was completed across all agents
   - **Conflicts**: any files with overlapping edits + how to resolve
   - **Pending**: any tasks that couldn't be dispatched (missing info, blockers)
   - **Next**: what sequential work remains, if any

Keep the synthesis concise — one paragraph per bucket, not a wall of text.
