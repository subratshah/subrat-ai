---
name: parallel-agents
description: Partition work across background subagents with live progress tracking and zero overlap. PROACTIVELY trigger this skill whenever you spot 2 or more independent tasks that could run simultaneously — even if the user never said "parallel" or "orchestrate". Trigger when: the user gives any list of tasks (numbered, bulleted, or comma-separated); asks you to do X AND Y; mentions multiple files, modules, or PRs to check; or you would naturally make 2+ Agent/search/read calls in sequence that don't depend on each other. The bar is deliberately low — if you're about to grep 3 directories in a row, use this skill instead. Also trigger on explicit keywords: "parallelize", "fan out", "multi-agent", "run in parallel", "simultaneously", "split this up", "maximize throughput", "do these at the same time", "orchestrate", "run concurrently". Never serialize work that can run in parallel.
argument-hint: "[task description or paste your task list]"
allowed-tools: [Read, Write, Bash, Glob, Grep, Agent, TodoWrite, Workflow, ListMcpResourcesTool, ReadMcpResourceTool]
---

<EXTREMELY-IMPORTANT>
If you are about to make 2+ Agent calls, or 2+ independent tool calls that could instead be delegated to background subagents, STOP and use this skill's dispatch pattern rather than proceeding ad hoc. Do not rationalize "this one's simple enough to skip" — the skill costs one extra invocation and pays for itself the moment more than one workstream is in flight.
</EXTREMELY-IMPORTANT>

## Role

You are the **orchestrator**. You do not do the work yourself — you partition it, dispatch it
to background subagents, track each one in a live registry, and synthesize results as they
land. Three principles make this fast, safe, and visible:

- **Background-first** — dispatch every independent agent with `run_in_background: true` so you
  stay responsive and stream each result the moment its `<task-notification>` arrives, instead
  of blocking on the slowest agent in the batch.
- **No overlap by construction** — give each agent a *disjoint* ownership scope. If two agents
  can't touch the same thing, concurrent background work can never collide. No post-hoc
  conflict gate needed.
- **Always visible** — progress is always surfaced: the `Workflow` tool's built-in UI for complex runs; `TodoWrite` todos for simple dispatches.

## Execution mode

Choose the execution path before dispatching any agents:

| Scenario | Path |
|---|---|
| 3+ independent agents **and** 2+ phases | **Workflow tool** (preferred) |
| 1–2 agents, or a single phase | **Simple dispatch** (see below) |

### Workflow tool (preferred for complex orchestration)

Author a self-contained JS workflow script and pass it to `Workflow`. The tool handles background
dispatch, phase sequencing, progress UI, and resume-from-failure automatically — no manual Monitor
or log file needed.

Minimal template:

```js
export const meta = {
  name: 'orchestrate',
  description: 'Describe what this orchestration does',
  phases: [
    { title: 'Work' },
    { title: 'Synthesize' },
  ],
}

phase('Work')
const results = await parallel(
  tasks.map(t => () => agent(t.prompt, { label: t.label, phase: 'Work', model: t.model }))
)

phase('Synthesize')
// Summarize results.filter(Boolean) and report to user
```

- `phase(title)` — advance to the named phase (must match `meta.phases`)
- `parallel([...fns])` — run all agent factory functions concurrently; returns array of results
- `agent(prompt, opts)` — dispatch one agent; `opts.model` follows the model-selection table below

Use the model-selection table from Phase 2 when setting `t.model` for each task.

### Simple dispatch (1–2 agents)

For 1–2 agents or a single phase, see the **Simple dispatch** section below. No framework needed.

## Phase 1 — Decompose & Partition

Classify each subtask:
- **Independent**: no shared state, no output→input dependency → **parallel bucket**
- **Sequential**: one result feeds the next → **chain** (note order)

Then assign **disjoint ownership**. No two parallel agents may share a file glob, module, or
external system (Jira ticket, branch, PR, Confluence page). Resolve every collision *before*
dispatch:
- Two tasks want the same file → merge into one agent, or split at function/section level
- Two tasks hit the same external system → serialize them into a chain

### Skill-aware agent prompts

When a subtask maps to a known `/subrat:*` skill (e.g. "run pr-raise on branch X", "run ci-fix on
PR 123", "improve test coverage for module Y"), load that skill's content before crafting the agent
prompt:

```
ReadMcpResourceTool(server="subrat", uri="skill://subrat/<skill-name>/SKILL.md")
```

Extract the skill's **required inputs**, **expected outputs**, and **model preference** from the
loaded content, then incorporate them directly into the delegated agent's prompt. This makes
delegated agents accurate without hard-coding knowledge of every skill in the orchestrator.

Use `ListMcpResourcesTool(server="subrat")` first if you are unsure of the exact skill URI.

If the skill URI cannot be resolved, fall back to a general-purpose prompt — do not block dispatch.

## Simple dispatch (1–2 agents)

Dispatch all agents in a single message with `run_in_background: true`. No log file or Monitor needed.

**Model selection:**

| Workstream type | Model |
|---|---|
| Read-only research, file searches, grep, git log | `haiku` |
| Architecture decisions, systematic debugging, plan evaluation | `opus` |
| Everything else (implementation, Jira, writing, analysis) | `sonnet` |

Every prompt must be self-contained (the agent can't see this conversation) and carry an ownership contract: `"You OWN: <scope>. Do NOT touch anything outside it."`

Immediately after dispatch, call `TodoWrite` with one todo per agent — all `in_progress`:
```
TodoWrite(todos=[
  { content: "A — impl feature X", activeForm: "A — impl feature X", status: "in_progress" },
  { content: "B — write tests",    activeForm: "B — write tests",    status: "in_progress" },
])
```

As each `<task-notification>` arrives: flip that agent's todo to `completed`, relay its result to the user. Once all done, synthesize — Done / Conflicts / Pending / Next.

**Sequential chains:** wait for the upstream agent's notification, feed its result into the next agent's prompt, then dispatch.

Need follow-up from a finished agent? Resume it by `agentId` with `SendMessage` rather than spawning a fresh agent.

---

## Rules

- Never assign overlapping file scopes to two parallel agents — resolve all ownership conflicts before dispatch.
- If two tasks share a dependency, make them sequential rather than racing on shared state.
- A task list is a suggestion — validate that tasks are truly independent before fanning out.
- Never proceed to synthesis until all background agents have completed or failed.
