# subrat plugin

Multi-stack engineering toolkit (Android, iOS, frontend, backend) — PR pipeline, code review, planning, daily workflow, and testing.

All commands are under the `/subrat:` namespace.

## Commands

| Command | Purpose |
|---------|---------|
| `/subrat:help` | List all available commands grouped by domain |
| `/subrat:pr-raise [base]` | Full pipeline: lint + tests + API dump + staff review, then Graphite PR with Jira links |
| `/subrat:pr-review [pr\|question] [low\|med\|high]` | Auto-detects stack/content-type and routes to the matching specialist (`android-staff`, `ios-staff`, `frontend-staff`, `backend-staff`, `ai-staff`, or `general-staff`) plus additive `qa-staff`/`analytics-staff` lenses; runs a quality gate, defaults review depth to med (accepts `low\|med\|high`; high-risk diffs auto-escalate to high) and maps the model from the depth, scopes findings to actually-changed lines, and stages your selected findings as a pending GitHub review for you to submit |
| `/subrat:pr-ci-check [:modules]` | Run ktlint + lint + tests + apiDump scoped to changed modules |
| `/subrat:pr-ci-fix [pr]` | Diagnose and fix CI failures locally |
| `/subrat:pr-comments-fix [pr]` | Fetch and fix unresolved PR review comments |
| `/subrat:pr-rebase [--push]` | Rebase Graphite stack using parallel worktree agents |
| `/subrat:pr-pre-push [base]` | Pre-push summary gate before any `gt submit` or `git push` |
| `/subrat:test-improve [file\|:module]` | Write missing unit tests for changed code |
| `/subrat:design-review [figma-link\|screenshot-path\|ui-description]` | Typed-only entry point for a deep design/UI review — dispatches `design-staff` directly (not part of auto-routing) |
| `/subrat:analytics-impl [spec\|url] [ios-path]` | Map an analytics spec doc to code, then write the events on approval |
| `/subrat:plan-ticket <ticket>` | Break a Jira story into child tickets |
| `/subrat:plan-execution [prd] [hld] [figma]` | Generate execution-plan.md from Confluence/Figma |
| `/subrat:plan-lld [ticket\|spec]` | Gap analysis + Low-Level Design before coding |
| `/subrat:plan-spec` | Interview → complete feature spec |
| `/subrat:plan-parity [scope\|--recheck]` | Android vs iOS vs Figma vs Confluence parity gaps |
| `/subrat:plan-handoff` | Save session context and next steps |
| `/subrat:daily-standup [--post]` | Generate daily standup from Jira, GitHub, Slack, Confluence |
| `/subrat:project-status [name]` | Aggregate cross-source status for a team initiative |
| `/subrat:daily-status [name]` | Deprecated alias for `/subrat:project-status` (backward compatibility only) |
| `/subrat:dd-dashboard-check [url] [--baseline <Nd>] [--slack <channel>]` | Datadog dashboard health check — current (24h) vs 7-14d baseline, ✅/⚠️/🔴 health card |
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
| `rebase-branch` | sonnet | Rebases one branch in an isolated worktree; dispatched in parallel (one per branch) by `/subrat:pr-rebase` |
| `test-coverage` | sonnet | Audits test gaps, then — with approval — writes the missing unit tests |
| `engg-manager` | sonnet | Headless single-initiative delivery-health synthesis (dispatched by project-snapshot) |

## Playgrounds

| Playground | Purpose |
|---|---|
| [`architecture-rethink.html`](../../.claude/playgrounds/architecture-rethink.html) | Interactive decision-guide + architecture visualizer for this plugin's own command/skill/agent migration — walk the archetype decision model and see the before/after capability map |

## Setup

Run `/subrat:setup` in any project to create `.claude/project-config.md` with your Jira project key, Slack channel, GitHub reviewer, Gradle root, and Figma file key.

## Requirements

- `gh` CLI authenticated
- `gt` (Graphite) CLI for stacked PR commands
- Atlassian MCP plugin for Jira/Confluence operations
- Slack MCP plugin for standup posting
- Figma MCP plugin for parity checks
