---
name: plan-handoff
description: Update the live task plan with decisions, state, and next actions.
---

# Plan handoff

Capture continuation context in the selected `md-artifact` **Plan** at `.agents/MM-DD_<initiative>/MM-DD_plan_<slug>.md`.

## Workflow

1. Select the named active plan, or the newest active plan by filesystem modified time. If none exists, create an `md-artifact` Plan. If a legacy `.agents/plans/MM-DD_<slug>.md` exists, recognize it read-only and migrate its live content into the `md-artifact` Plan rather than editing the legacy file. Ask when a match is uncertain.
2. Inspect the plan, branch, worktree, changed files, and other active plans' `#### Planned paths:`. If Git is unavailable, label those fields unavailable and continue from conversation context.
3. Update the plan's `#### Tasks:`, `#### Current state:`, `#### Changed paths:`, `#### Validation:`, `#### Conflicts:`, and `#### Next action:` fields, and `State:`. Keep decisions in `#### Decisions:`. Follow `../md-artifact/references/invoke-from-other-skills.md`.
4. Confirm the plan path, branch, current state, and first concrete next action.

## Format

Use the `md-artifact` Plan template from `~/.agents/references/agent-artifacts.md`. `#### Validation:` records each check, its result, and a short reason when skipped. `State: blocked` names the exact blocker and the action needed to remove it. The legacy `#### Todo:` token is deprecated; use `#### Tasks:`.

## Rules

- Live plans are requested artifacts: update only the selected plan and never alter unrelated user-managed state.
- Never include credentials, tokens, or sensitive URLs.
- The first next action must be concrete.
- Do not create or rely on `.agents/handoff.md`, `.agents/handoffs/`, or `.agents/tasks/`.
- Do not claim automatic loading by hooks; consumers should read the plan when starting relevant work.
- If writing is unavailable, return the plan update in chat and do not claim it was saved.
