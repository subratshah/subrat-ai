---
name: help
description: List the plugin skills by workflow family and explain how to invoke them.
---

# Skill help

Start with `captain` when you can describe the outcome but do not know which workflow to invoke. It
discovers the smallest safe route dynamically from catalog v2 capability contracts. Invoke a skill
name directly when you already know the workflow you need; native discovery may also select a skill
from the intent described in its frontmatter.

Captain previews a compact route such as `🧭 Route: skill:fact-check:verify`, including its reason,
mode, and approval gate. It then uses the canonical result label and marks uninvoked suggestions
with `💡`. Add `--trace` for the expanded routing decision without secrets or raw external content.

Invoke `fleet` directly for complex delivery that requires multiple isolated `ship` and `scout`
workstreams under one approved gate. Fleet remains the multi-workstream coordinator; Captain is the
recommended default for a single outcome.

<!-- BEGIN GENERATED:SKILL-CATALOG -->

_Generated from `plugins/subrat/skill-catalog.json`; edit the catalog, then run `plugin_maintenance.py docs --write`._

### Pull requests

| Skill | Purpose |
|---|---|
| `pr-raise` | Verify a branch, run specialist review, and raise a pull request after approval. |
| `pr-review` | Route a pull-request diff to the right specialist and report confidence-filtered findings. |
| `pr-ci-check` | Run read-only Android CI checks against the changed Gradle modules. |
| `pr-ci-fix` | Diagnose pull-request CI failures and apply selected local fixes after approval. |
| `pr-comments-fix` | Fetch unresolved review comments and apply selected fixes after approval. |
| `pr-pre-push` | Summarize commits, checks, and risks before an explicitly approved push. |
| `pr-rebase` | Restack a branch stack onto trunk with explicit conflict and push gates. |
| `pr-status` | Report branch-stack health, verification state, reviews, and conflicts. |
| `pr-sync-desc` | Draft a work-item-backed pull-request description and update it only after approval. |
| `pr-branch-size` | Show branch diff statistics and flag pull requests that are difficult to review. |

### Planning

| Skill | Purpose |
|---|---|
| `plan-ticket` | Break a parent work item into implementation-ready child items after approval. |
| `plan-execution` | Turn requirements and designs into durable execution context for future sessions. |
| `plan-lld` | Resolve requirement gaps and produce a low-level design before implementation. |
| `plan-spec` | Interview the user and write a decision-complete feature specification. |
| `plan-parity` | Compare platform implementations, designs, and requirements to identify parity gaps. |
| `plan-handoff` | Write a concise session handoff with decisions, state, and next actions. |
| `plan-artifact` | Render multi-point planning documents as secure interactive browser review artifacts. |

### Projects

| Skill | Purpose |
|---|---|
| `project-status` | Maintain an initiative status history, delta report, and engineering plan. |
| `project-tracker` | Read or maintain a browsable initiative command center from configured sources. |

### Delivery

| Skill | Purpose |
|---|---|
| `daily-standup` | Draft a daily standup from work items, code reviews, messages, and knowledge activity. |
| `dd-dashboard-check` | Compare current service health with a baseline and draft a shareable health card. |
| `ship` | Deliver one approved cohesive repository change through verification, one repair pass, and a local commit. |

### Quality

| Skill | Purpose |
|---|---|
| `analytics-impl` | Map an analytics specification to code and implement selected events after approval. |
| `design-review` | Review a design frame, screenshot, or UI description with the design specialist. |
| `test-improve` | Audit test gaps and write selected Android unit tests after approval. |
| `fact-check` | Verify claims against current primary sources and the actual environment. |
| `second-opinion` | Launch one independent background reviewer to verify completed agent work. |

### Utilities

| Skill | Purpose |
|---|---|
| `captain` | Coordinate an engineering outcome through the smallest safe Subrat workflow. |
| `parallel-agents` | Partition independent work across subagents with disjoint ownership, dependency-ready scheduling, and live progress. |
| `fleet` | Run two or more independent Ship and scout workstreams under a user-approved delivery gate, then integrate and verify their combined local result. |
| `treehouse` | Acquire, release, and reuse pooled worktrees for isolated concurrent tasks. |
| `setup` | Initialize project configuration or link two existing global guidance files. |
| `plugin-force-update` | Refresh the local Subrat marketplace snapshots and installed plugin in supported hosts. |
| `help` | List the plugin skills by workflow family and explain how to invoke them. |
| `btw` | Run an explicit aside in a non-blocking sidecar while the primary task continues. |

<!-- END GENERATED:SKILL-CATALOG -->
