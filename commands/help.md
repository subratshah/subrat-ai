---
description: List all available commands and skills grouped by workflow.
category: documentation
tags: [help, documentation, commands, discovery, reference]
keywords: [command list, workflow, pr pipeline, android development, testing, planning]
type: reference
scope: all-plugins
workflows: [pr-workflow, code-quality, architecture-planning, status-reporting]
---

# Available Commands & Skills

## PR Workflow
| Command | Description |
|---------|-------------|
| `/pr:raise` | Full pipeline — lint + tests + API dump + staff-engineer review, then Graphite PR |
| `/pr:ci-fix [pr]` | Diagnose and fix CI failures on a PR locally |
| `/pr:ci-check` | Run lint + tests + API dump scoped to changed Gradle modules |
| `/pr:comments-fix [pr]` | Fetch and fix unresolved PR review comments (stacked PR support) |
| `/pr:pre-push-summary` | Summarize changes before pushing |
| `/pr:status` | Show full Graphite stack health (CI, reviews, conflicts) |
| `/pr:review` | Pre-PR architectural review — flags P0/P1/P2 before raising |
| `/pr:stack-rebase` | Rebase entire Graphite stack using parallel worktree agents |
| `/pr:jira-to-pr [ticket] [pr]` | Sync a Jira story into an existing PR description |

## Code Quality
| Command | Description |
|---------|-------------|
| `/android:staff-engineer [request]` | Senior Android staff engineer — code review and architecture guidance |
| `/android:code-review` | Android-focused code review |
| `/android:branch-size [base]` | Show diff stats vs base, flag if branch too large |
| `/testing:audit [file\|module]` | Analyze test suites for gaps and missing coverage (read-only) |
| `/testing:improve-coverage [file\|module]` | Write missing unit tests for changed code, verify they pass |

## Architecture & Planning
| Command | Description |
|---------|-------------|
| `/planning:requirements-to-lld [ticket\|spec]` | Gap analysis + Low-Level Design from requirements before coding |
| `/planning:feature-spec [feature]` | Interview-then-spec workflow before starting a new feature |
| `/planning:create-ticket` | Break requirements into Jira tickets |
| `/planning:create-execution-plan` | Generate execution plan from PRD/HLD/Figma |
| `/planning:cross-check-req` | Cross-check implementation against requirements |

## Status & Reporting
| Command | Description |
|---------|-------------|
| `/daily:standup` | Generate daily standup from Jira, GitHub, Slack, Confluence |
| `/daily:project-status [name]` | Aggregate Jira/Confluence/Slack/GitHub updates into state file |

---

## Agent Composition Map

| Agent | Calls |
|-------|-------|
| `pr:raise` | `android:staff-engineer` (incremental review) |
| `pr:review` | `android:staff-engineer` (full P0/P1/P2 review) |
| `pr:stack-rebase` | per-branch worktree sub-agents (parallel) |

If you modify `staff-engineer`, it affects both `pr:raise` and `pr:review`.
