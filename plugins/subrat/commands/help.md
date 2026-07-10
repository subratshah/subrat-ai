---
description: List all available /subrat:* commands grouped by domain.
---

# /subrat — Command Reference

## PR

| Command | Purpose |
|---------|---------|
| `/subrat:pr-raise` | Full pipeline — lint + tests + API dump + staff review, then Graphite PR with Jira links |
| `/subrat:pr-review [pr\|question] [low\|med\|high]` | Auto-detects stack/content-type and routes to the matching specialist (`android-staff`, `ios-staff`, `frontend-staff`, `backend-staff`, `ai-staff`, or `general-staff`) plus additive `qa-staff`/`analytics-staff` lenses; depth defaults to med (pass `low\|med\|high` to override); also the blocking pre-PR gate for `pr-raise` (P0s must be fixed before raising) |
| `/subrat:pr-ci-check` | Run lint + tests + API dump scoped to changed Gradle modules |
| `/subrat:pr-ci-fix [pr]` | Diagnose and fix CI failures on a PR locally |
| `/subrat:pr-comments-fix [pr]` | Fetch and fix unresolved PR review comments (stacked PR support) |
| `/subrat:pr-rebase` | Rebase entire Graphite stack using parallel worktree agents |
| `/subrat:pr-pre-push` | Summarize changes before pushing |
| `/subrat:pr-sync-desc [ticket] [pr]` | Sync a Jira story into an existing PR description |
| `/subrat:pr-status` | Show full Graphite stack health — CI, reviews, conflicts |

## Planning

| Command | Purpose |
|---------|---------|
| `/subrat:plan-ticket [ticket]` | Break a Jira story into child tickets with AC, SP, and Defined status |
| `/subrat:plan-execution [prd] [hld] [figma]` | Generate execution-plan.md from Confluence PRD/HLD and Figma |
| `/subrat:plan-lld [ticket\|spec]` | Gap analysis + Low-Level Design from requirements before coding |
| `/subrat:plan-spec` | Interview the user to produce a complete feature spec |
| `/subrat:plan-parity [scope\|--recheck]` | Compare Android implementation against iOS, Figma, and Confluence for parity gaps |

## Daily

| Command | Purpose |
|---------|---------|
| `/subrat:daily-standup` | Generate daily standup from Jira, GitHub, Slack, and Confluence |
| `/subrat:project-status [name]` | Aggregate Jira/Confluence/Slack/GitHub updates into a project state file |
| `/subrat:dd-dashboard-check [url] [--baseline <Nd>] [--slack <channel>]` | Datadog dashboard health check — current (24h) vs 7-14d baseline, ✅/⚠️/🔴 health card |

## Engineering Management

| Command | Purpose |
|---------|---------|
| `/subrat:ask-em [question]` | Routes EM questions to the right workflow, or falls back to a point-in-time initiative snapshot |
| `/subrat:project-snapshot [initiative]` | Point-in-time delivery-health snapshot of one initiative (defaults to the last one asked about) |

## Testing

| Command | Purpose |
|---------|---------|
| `/subrat:test-improve [file\|module]` | Audit test gaps then — with your approval — write the missing tests (built-in gap report before any writes) |
| `/subrat:analytics-impl [spec-file\|confluence-url] [ios-path]` | Map an analytics spec doc to code and — with your approval — write the events (built-in implementation map before any writes) |

## Utilities

| Command | Purpose |
|---------|---------|
| `/subrat:help` | Show this command reference |
| `/subrat:setup [--reset]` | Initialize .claude/project-config.md for the plugin suite |
| `/subrat:plan-handoff` | Save session context and next steps for the next agent or session |
| `/subrat:restore-backup` | Restore ~/.claude commands, agents, or skills from a backup archive |
| `/subrat:pr-branch-size [base]` | Show diff stats vs base branch, flag if branch is too large |
| `/subrat:parallel-agents` | Orchestrate independent work across parallel background agents — partition by disjoint ownership, track live, synthesize as results land |

---

## Agent Composition

| Agent | Calls |
|-------|-------|
| `pr-raise` | android-staff / ios-staff / frontend-staff / backend-staff / ai-staff / general-staff (routed by detected stack, incremental review) + additive concern lenses qa-staff (tests) / analytics-staff (tracking) |
| `pr-review` | android-staff / ios-staff / frontend-staff / backend-staff / ai-staff / general-staff (routed by detected stack; runs a quality gate, scores change risk, defaults to med depth / accepts low\|med\|high (auto-escalates on high risk), scopes findings to changed lines, checkbox-selects findings to stage as a pending GitHub review) + additive concern lenses qa-staff (tests) / analytics-staff (tracking) |
| `pr-rebase` | per-branch worktree sub-agents (parallel) |
| `pr-ci-fix` | pr-ci-check (verification gate) |
| `pr-comments-fix` | pr-ci-check (verification gate) |

All six routed review agents (`android-staff`, `ios-staff`, `frontend-staff`, `backend-staff`, `ai-staff`, `general-staff`) share `references/review-contract.md` for output mechanics (severity, format, confirmation gate). Both `pr-raise` and `pr-review` route across them by detected stack. `qa-staff` and `analytics-staff` are ADDITIVE concern lenses (not stack specialists) that also share the contract in review mode and may run alongside the routed stack specialist when tests / tracking code change.

`design-staff` is a deep UI/design reviewer (mobile-heavy: Compose + SwiftUI), **not** a code reviewer — it has its own design-oriented output format (see `agents/design-staff.md`), is invoke-only, and is never part of the `pr-raise`/`pr-review` auto-routing above.
