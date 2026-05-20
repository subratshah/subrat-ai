---
description: Rebase a Graphite PR stack onto trunk using parallel worktree-isolated sub-agents per branch. Surfaces all conflicts for user review before touching the main repo. Does NOT push unless you pass --push.
argument-hint: "[--push] [--dry-run] [--skip-verify]"
allowed-tools: [Bash, Read, Glob, Grep, Edit, Agent]
---

- Current stack: !`gt log --oneline 2>/dev/null || echo "Graphite not available"`
- Current branch: !`git branch --show-current`

Use the stack-rebase agent to rebase the current Graphite PR stack onto trunk.

## Architecture
One coordinator agent dispatches one sub-agent per branch, each in an isolated worktree.
All run in parallel. Main agent collects structured reports, shows a unified conflict table,
then waits for user approval before touching the main repo.

## What it does

1. **Read stack** — `gt ls` to get ordered branch list + PR numbers
2. **Dispatch in parallel** — one sub-agent per branch, each rebases + runs ktlint + tests + API dump
3. **Collect reports** — structured conflict/verify report per branch
4. **Present unified table** — all branches in one view
5. **Resolve conflicts** — user confirms each `NEEDS USER INPUT` conflict
6. **Apply + push** — applies resolved state; pushes only if `--push` passed

## Flags
- `--push` — push full stack after approval
- `--dry-run` — run all agents, show report, do NOT push
- `--skip-verify` — rebase only, skip lint/tests/api
- `--skip-compile` — skip tests + API dump, ktlint only

Input: $ARGUMENTS
