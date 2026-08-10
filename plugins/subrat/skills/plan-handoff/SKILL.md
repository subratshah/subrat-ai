---
name: plan-handoff
description: Write a concise session handoff with decisions, state, and next actions.
---

# Session handoff

Capture continuation context in `.agents/handoff.md`.

## Workflow

1. Inspect branch, recent commits, worktree, changed files, relevant tasks, and prior handoff. If Git is unavailable, label those fields unavailable and continue from conversation and task context.
2. Synthesize Focus, Approach, Files, Done, WIP/stopping point, Blocker, Decisions/reasons, Next, and Carry.
3. Preview the archive and live paths. After approval, archive the prior handoff under `.agents/handoffs/` with a timestamped safe slug, then write `.agents/handoff.md`.
4. Confirm the paths, branch, focus, and first concrete next action.

## Format

Use a dated title plus compact fields for Focus, Approach, Files, Done, WIP, Blocker, Decisions, Next, and Carry.

## Rules

- Handoff files are requested artifacts: archive and replace them only after approval; never alter unrelated user-managed state.
- Never include credentials, tokens, or sensitive URLs.
- The first next action must be concrete.
- Do not claim automatic loading by hooks; consumers should read the handoff when starting relevant work.
- If writing is unavailable, return the handoff in chat and do not claim it was saved.
