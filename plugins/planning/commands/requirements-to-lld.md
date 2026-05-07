---
description: Gap analysis + Low-Level Design from requirements before coding. Reads requirements, maps to existing code, identifies gaps, produces an actionable LLD document engineers can implement directly.
argument-hint: "[requirements-file|jira-ticket|--spec]"
allowed-tools: [Bash, Glob, Grep, Read, Write, WebFetch, Task]
model: opus
---

- Current branch: !`git branch --show-current`
- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md found"`

Use the requirements-to-lld agent to produce a Low-Level Design from requirements.

## When to use
- **This command** — before coding: turn requirements into a precise LLD with file paths, class signatures, and effort estimates
- **`/planning:feature-spec`** — before requirements exist: interview the user to produce a spec first

## Input options
- A Jira ticket key (e.g. `PROJ-123`) — agent fetches the story and AC from Jira
- A path to a spec file (e.g. `.claude/specs/my-feature.md`)
- No argument — agent asks you to describe the requirements interactively

Input: $ARGUMENTS
