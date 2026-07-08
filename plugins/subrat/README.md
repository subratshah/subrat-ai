# subrat plugin

Android engineering toolkit — PR pipeline, code review, planning, daily workflow, and testing.

All commands are under the `/subrat:` namespace.

## Commands

| Command | Purpose |
|---------|---------|
| `/subrat:help` | List all available commands grouped by domain |
| `/subrat:pr-raise [base]` | Full pipeline: lint + tests + API dump + staff review, then Graphite PR with Jira links |
| `/subrat:pr-review [pr\|question]` | Code review on a PR or local diff — auto-detects stack, routes to the matching specialist; runs a quality gate, scores change risk to recommend review depth (intensity+model), scopes findings to actually-changed lines, and stages your selected findings as a pending GitHub review for you to submit |
| `/subrat:pr-ci-check [:modules]` | Run ktlint + lint + tests + apiDump scoped to changed modules |
| `/subrat:pr-ci-fix [pr]` | Diagnose and fix CI failures locally |
| `/subrat:pr-comments-fix [pr]` | Fetch and fix unresolved PR review comments |
| `/subrat:pr-rebase [--push]` | Rebase Graphite stack using parallel worktree agents |
| `/subrat:pr-pre-push [base]` | Pre-push summary gate before any `gt submit` or `git push` |
| `/subrat:test-improve [file\|:module]` | Write missing unit tests for changed code |
| `/subrat:analytics-impl [spec\|url] [ios-path]` | Map an analytics spec doc to code, then write the events on approval |
| `/subrat:plan-ticket <ticket>` | Break a Jira story into child tickets |
| `/subrat:plan-execution [prd] [hld] [figma]` | Generate execution-plan.md from Confluence/Figma |
| `/subrat:plan-lld [ticket\|spec]` | Gap analysis + Low-Level Design before coding |
| `/subrat:plan-spec` | Interview → complete feature spec |
| `/subrat:plan-parity [scope\|--recheck]` | Android vs iOS vs Figma vs Confluence parity gaps |
| `/subrat:plan-handoff` | Save session context and next steps |
| `/subrat:daily-standup [--post]` | Generate daily standup from Jira, GitHub, Slack, Confluence |
| `/subrat:project-status [name]` | Aggregate cross-source status for a team initiative |
| `/subrat:ask-em [question]` | Routes EM questions to the right workflow, or falls back to a point-in-time initiative snapshot |
| `/subrat:project-snapshot [initiative]` | Point-in-time delivery-health snapshot of one initiative (defaults to the last one asked about) |
| `/subrat:pr-status [branch]` | Full Graphite stack health: CI, reviews, conflicts |
| `/subrat:pr-sync-desc [ticket] [pr]` | Sync a Jira story into an existing PR description |
| `/subrat:pr-branch-size [base]` | Diff stats + large-PR warning |
| `/subrat:parallel-agents` | Orchestrate independent work across parallel background agents |
| `/subrat:setup [--reset]` | Initialize `.claude/project-config.md` |
| `/subrat:restore-backup` | Restore `~/.claude` commands/agents/skills from a backup |

## Agents

| Agent | Model | Purpose |
|-------|-------|---------|
| `android-staff` | opus | Senior Android code review with P0/P1/P2 severity |
| `ios-staff` | opus | Senior iOS code review (Swift/SwiftUI/UIKit) |
| `frontend-staff` | opus | Senior frontend code review (React/Vue/Angular) |
| `backend-staff` | opus | Senior backend code review (Python/Java/Go services) |
| `ai-staff` | opus | Claude Code plugin/skill/agent/prompt review |
| `general-staff` | opus | Generalist fallback code review (Rust/API contracts/infra/docs), self-detects sub-stack |
| `design-staff` | opus | Deep design/UI review — not code review (mobile-heavy: Compose + SwiftUI rendering, Figma parity), invoke-only |
| `qa-staff` | opus | Test strategy/quality review — additive concern lens (engages when tests change); delegates test authoring to test-coverage |
| `analytics-staff` | opus | Analytics/instrumentation review + spec-to-code implementation — additive concern lens (engages when tracking changes) |
| `ci-check` | sonnet | Runs lint + tests + apiDump scoped to changed modules |
| `ci-fix` | sonnet | Diagnoses and fixes CI failures |
| `pr-comments-fix` | sonnet | Fetches and fixes unresolved PR review comments |
| `pr-raise` | sonnet | Full PR pipeline coordinator |
| `pr-rebase` | sonnet | Parallel worktree-isolated stack rebase coordinator |
| `test-audit` | sonnet | Read-only test gap analysis |
| `test-coverage` | sonnet | Writes missing unit tests |
| `engg-manager` | sonnet | Headless single-initiative delivery-health synthesis (dispatched by project-snapshot) |

## Setup

Run `/subrat:setup` in any project to create `.claude/project-config.md` with your Jira project key, Slack channel, GitHub reviewer, Gradle root, and Figma file key.

## Requirements

- `gh` CLI authenticated
- `gt` (Graphite) CLI for stacked PR commands
- Atlassian MCP plugin for Jira/Confluence operations
- Slack MCP plugin for standup posting
- Figma MCP plugin for parity checks
