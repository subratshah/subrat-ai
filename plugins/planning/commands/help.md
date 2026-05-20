---
description: List all available commands and skills grouped by workflow.
---

# Available Commands & Skills

## PR Workflow
| Type | Name | Description |
|------|------|-------------|
| agent | `pr:pr-raise` | Full pipeline — lint + tests + API dump + staff-engineer review, then Graphite PR |
| agent | `pr:ci-fix [pr]` | Diagnose and fix CI failures on a PR locally |
| agent | `pr:ci-check` | Run lint + tests + API dump scoped to changed Gradle modules |
| agent | `pr:pr-comments-fix [pr]` | Fetch and fix unresolved PR review comments (stacked PR support) |
| cmd | `/pr:pre-push-summary` | Summarize changes before pushing |
| skill | `/pr:pr-status` | Show full Graphite stack health (CI, reviews, conflicts) |
| cmd | `/pr:review` | Pre-PR architectural review — flags P0/P1/P2 before raising |
| agent | `pr:stack-rebase` | Rebase entire Graphite stack using parallel worktree agents |
| skill | `/pr:sync-jira-pr-desc [ticket] [pr]` | Sync a Jira story into an existing PR description |

## Code Quality
| Type | Name | Description |
|------|------|-------------|
| agent | `android:staff-engineer [request]` | Senior Android staff engineer — code review and architecture guidance |
| cmd | `/android:code-review` | Android-focused code review |
| skill | `/android:branch-size [base]` | Show diff stats vs base, flag if branch too large |
| agent | `testing:test-audit [file\|module]` | Analyze test suites for gaps and missing coverage (read-only) |
| agent | `testing:test-coverage [file\|module]` | Write missing unit tests for changed code, verify they pass |

## Architecture & Planning
| Type  | Name                                           | Description |
|-------|------------------------------------------------|-------------|
| skill | `/planning:requirements-to-lld [ticket\|spec]` | Gap analysis + Low-Level Design from requirements before coding |
| skill | `/planning:feature-spec [feature]`             | Interview-then-spec workflow before starting a new feature |
| skill | `/planning:create-ticket`                      | Break requirements into Jira tickets |
| skill | `/planning:create-execution-plan`              | Generate execution plan from PRD/HLD/Figma |
| skill | `/planning:cross-check-req`                    | Cross-check implementation against requirements |

## Status & Reporting
| Type | Name | Description |
|------|------|-------------|
| skill | `/daily:standup` | Generate daily standup from Jira, GitHub, Slack, Confluence |
| skill | `/daily:project-status [name]` | Aggregate Jira/Confluence/Slack/GitHub updates into state file |

---

## Agent Composition Map

| Agent | Calls |
|-------|-------|
| `pr:pr-raise` | `android:staff-engineer` (incremental review) |
| `pr:review` | `android:staff-engineer` (full P0/P1/P2 review) |
| `pr:stack-rebase` | per-branch worktree sub-agents (parallel) |

If you modify `staff-engineer`, it affects both `pr:pr-raise` and `pr:review`.
