---
description: List all available /subrat:* commands grouped by domain.
---

# /subrat — Command Reference

## PR

| Command | Purpose |
|---------|---------|
| `/subrat:pr-raise` | Full pipeline — lint + tests + API dump + staff review, then Graphite PR with Jira links |
| `/subrat:pr-review` | Pre-PR architectural review — flags P0/P1/P2 issues before raising |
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
| `/subrat:daily-status [name]` | Aggregate Jira/Confluence/Slack/GitHub updates into a project state file |

## Testing

| Command | Purpose |
|---------|---------|
| `/subrat:test-improve [file\|module]` | Audit test gaps then — with your approval — write the missing tests (built-in gap report before any writes) |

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
| `pr-raise` | android-staff / ai-staff / staff-engineer (routed by detected stack, incremental review) |
| `pr-review` | android-staff / ai-staff / staff-engineer (routed by detected stack; runs a quality gate, scores change risk, asks depth+model each run, scopes findings to changed lines, checkbox-selects findings to stage as a pending GitHub review) |
| `pr-rebase` | per-branch worktree sub-agents (parallel) |
| `pr-ci-fix` | pr-ci-check (verification gate) |
| `pr-comments-fix` | pr-ci-check (verification gate) |

All three review agents (`android-staff`, `ai-staff`, `staff-engineer`) share `references/review-contract.md` for output mechanics (severity, format, confirmation gate). Both `pr-raise` and `pr-review` route across them by detected stack.
