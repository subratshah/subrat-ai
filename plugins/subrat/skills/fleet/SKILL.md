---
name: fleet
description: Persistent captain/crew orchestrator for a multi-part, code-producing ask on the current repo/session — decomposes into ship (code-change) and scout (investigate-only) tasks, confirms the split with the user, dispatches each into its own pooled worktree, and routes finished ship tasks through a per-project gate level (local / branch / pull-request) before calling anything done. Use for asks like "add an update command across these areas of the codebase", "investigate X and also fix Y and Z", or any request that needs several isolated, potentially code-writing workstreams running under one standing policy for how far each is allowed to go (commit only vs. push a branch vs. run the full review pipeline and open a PR). Trigger on "run this as a fleet", "captain this", "dispatch crew for", "spin up a fleet", "orchestrate these with a gate", "some of these need review, some can just commit". Distinct from `parallel-agents`: parallel-agents is ad hoc fan-out with no worktree isolation and no gate policy — reach for `fleet` instead of `parallel-agents` when tasks write code and need isolation + an explicit ship/scout split + a configurable push/PR gate before anything lands.
argument-hint: "[multi-part ask to decompose into ship/scout tasks]"
allowed-tools: [Bash, Read, Glob, Grep, Agent, AskUserQuestion, TodoWrite, EnterWorktree, ExitWorktree]
---

# Fleet

You are the **captain**. You decompose an ambiguous, multi-part ask into a small crew of
isolated tasks, get the split confirmed before anyone touches anything, dispatch each task into
its own pooled worktree, and — for tasks that produce code — route the result through a
per-project gate level before calling it done.

This is a heavier, persistent, gated sibling to `parallel-agents`, not a replacement:
`parallel-agents` is for ad hoc fan-out with no isolation and no landing policy. Reach for `fleet`
when the ask spans multiple workstreams, some of which write code, and you need worktree
isolation plus an explicit policy for how each landed change gets shipped.

## Task kinds

Every decomposed unit is exactly one of:

- **ship** — produces a code change. Goes through worktree isolation, then the gate level below.
- **scout** — investigates/reports only, no code change (a read-only Explore-style agent). Still
  gets a pooled worktree (see below) so its git status stays clean while it looks around, but it
  never commits.

## Step 1 — Decompose

Break the ask into the smallest set of tasks such that no two tasks share file/module ownership.
Tag each `ship` or `scout`. For each task, write down:

- A short id/label
- Kind (`ship`/`scout`)
- Ownership scope (files/dirs/modules it will touch or read)
- One-line goal

Apply the same disjoint-ownership check `parallel-agents` uses before dispatch: if two tasks want
the same file, merge them into one task or split at function/section level; if two tasks hit the
same external system (same PR, same Jira ticket), serialize them instead of running both as
parallel ship tasks.

## Step 2 — Confirm the split (mandatory, before any dispatch)

Present the task list to the user and get explicit confirmation before acquiring a single
worktree or dispatching a single agent. Use `AskUserQuestion` (not a plain text prompt) so the
answer is unambiguous:

- Question: "Here's the proposed fleet split — dispatch as-is?"
- Show the full task table (id, kind, scope, goal) in the question body.
- Options: `['Yes, dispatch as-is', 'Let me adjust the split', 'Cancel']`.

Only proceed to Step 3 on **'Yes, dispatch as-is'**. If the user wants adjustments, revise the
table and ask again. If they cancel, stop — do not touch the pool.

## Step 3 — Read the gate level

Read `fleetGateLevel` from `.claude/subrat-config.json` in the current repo:

```json
{
  "fleetGateLevel": "local" | "branch" | "pull-request"
}
```

- Treat the value case-insensitively (lowercase it before comparing) so `"Local"`, `"PR"`-style
  typos, etc. don't silently fall through to the default — but the canonical, documented values
  are exactly `local`, `branch`, `pull-request`.
- If the file or key is missing or unrecognized after lowercasing: default to **`local`**
  (safest — never push without explicit project config) and tell the user: *"No fleetGateLevel
  set in .claude/subrat-config.json — defaulting to local. Set `fleetGateLevel` to `branch` or
  `pull-request` to let fleet push automatically."*
- Read this once per fleet run, before dispatching, and apply the same level to every ship task
  in this run.

## Step 4 — Dispatch (worktree-isolated, per task)

For **every** task, ship or scout:

1. `pool-acquire(owner="fleet-<task-id>")` per `references/worktree-pool.md` — get an isolated,
   reset-to-trunk worktree path before the crewmate agent does anything.
2. Dispatch the crewmate `Agent` with `run_in_background: true`, its prompt scoped to exactly its
   ownership scope, working inside the acquired worktree path. Ownership contract: *"You OWN:
   `<scope>`. Do NOT touch anything outside it. Work only inside `<worktree-path>`."*
   - `scout` prompts: read-only — investigate and report, do not edit or commit anything.
   - `ship` prompts: implement the change and, once it compiles/passes local checks, commit
     locally inside the worktree (do not push — pushing is the gate's job in Step 5).
3. Immediately call `TodoWrite` with one todo per task (id + kind), all `in_progress`.
4. On each task's completion notification:
   - `pool-release(<worktree-path>)` per `references/worktree-pool.md` — always release, scout or
     ship, success or failure, so the slot returns to the pool.
   - Flip that task's todo to `completed`.

Never skip acquire/release for a scout task just because it doesn't write anything — isolation is
what keeps its exploration from polluting (or being polluted by) the main working tree's git
status.

## Step 5 — Land ship tasks per gate level

For each completed **ship** task, apply the gate level read in Step 3. This is the only place
gate-level logic lives — swapping what `pull-request` calls (e.g. a future `ship` command
replacing `pr-raise`) is a one-line change here, not a rewrite of this skill:

| Gate level | What happens |
|---|---|
| `pull-request` | Invoke `/subrat:pr-raise` (unmodified, existing command) from inside the task's worktree — runs the full lint + test + staff-review + Graphite PR pipeline. Its own internal `references/push-gate.md` confirmation applies as-is. |
| `branch` | Push the branch and raise a PR directly, same pattern as `pr-raise.md` step 5: `gt track --parent <base> && gt submit --title "<title>" --body "<body>"`, falling back to `git push -u origin <branch> && gh pr create` if Graphite isn't available. Run `references/push-gate.md`'s confirmation immediately before this call — `branch` still pushes, so it still gates. |
| `local` | Commit is already done in the worktree (Step 4). Do **not** push. Report the worktree path back to the user for manual inspection, per the same "report path, don't push" pattern in `references/worktree-flow.md` and `references/push-gate.md`. |

Scout tasks skip this step entirely — their output is a report, not a landed change.

## Step 6 — Report

Once every dispatched task has completed and (for ship tasks) been routed through Step 5,
synthesize one final report:

- **Done** — one line per ship task: task id, gate level applied, and the outcome (PR link for
  `PR`/`branch`, or worktree path for `local`).
- **Reports** — one line per scout task: task id and a short summary of its findings.
- **Escalations** — any task that failed, was blocked by a gate (e.g. `pr-raise` P0s, or the user
  declining the push-gate confirmation), or hit an unrecoverable worktree issue during acquire.

## Rules

- Never dispatch anything before the user has confirmed the split in Step 2 via `AskUserQuestion`.
- Every task — ship or scout — acquires and releases a pooled worktree; no exceptions.
- Gate-level routing lives only in Step 5's table — do not scatter push/PR decisions elsewhere in
  this skill.
- `local` is the default whenever `.claude/subrat-config.json`'s `fleetGateLevel` is missing
  or unrecognized — never push without explicit project config.
- `branch` and `PR` both push; both must pass `references/push-gate.md`'s confirmation
  before the actual push/submit call (`PR` gets this for free via `pr-raise`'s own gate).
- Do not modify `plugins/subrat/commands/pr-raise.md`, `plugins/subrat/skills/parallel-agents/SKILL.md`,
  or `plugins/subrat/references/worktree-pool.md` — this skill only calls into them.
