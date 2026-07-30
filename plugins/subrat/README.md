# subrat plugin

Agent-agnostic engineering workflows with one canonical skill body per capability.

## Skills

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
| `plan-artifact` | Render competing plan options as an interactive browser annotation artifact. |

### Projects

| Skill | Purpose |
|---|---|
| `project-ask` | Route engineering-management questions to the most relevant project workflow. |
| `project-snapshot` | Give a point-in-time delivery-health briefing for one initiative. |
| `project-status` | Maintain an initiative status history, delta report, and engineering plan. |
| `project-tracker` | Build a browsable HTML command center for one initiative from live sources. |

### Delivery

| Skill | Purpose |
|---|---|
| `daily-standup` | Draft a daily standup from work items, code reviews, messages, and knowledge activity. |
| `dd-dashboard-check` | Compare current service health with a baseline and draft a shareable health card. |

### Quality

| Skill | Purpose |
|---|---|
| `analytics-impl` | Map an analytics specification to code and implement selected events after approval. |
| `design-review` | Review a design frame, screenshot, or UI description with the design specialist. |
| `test-improve` | Audit test gaps and write selected Android unit tests after approval. |
| `fact-check` | Verify claims against current primary sources and the actual environment. |

### Utilities

| Skill | Purpose |
|---|---|
| `parallel-agents` | Partition independent work across subagents with disjoint ownership and live progress. |
| `fleet` | Run isolated ship and scout workstreams under a user-approved delivery gate. |
| `treehouse` | Acquire, release, and reuse pooled worktrees for isolated concurrent tasks. |
| `setup` | Initialize project configuration or link two existing global guidance files. |
| `help` | List the plugin skills by workflow family and explain how to invoke them. |
| `btw` | Run an explicit aside in a non-blocking sidecar while the primary task continues. |

<!-- END GENERATED:SKILL-CATALOG -->

## Discovery contract

- `skills/<name>/SKILL.md` is the only workflow implementation.
- Host manifests expose that directory through native discovery.
- `skill-catalog.json` supplies public names, outcomes, capabilities, mutation policy, and eval locations. Static checks validate structure and fixture coverage; runtime behavior depends on the host driver.
- `agents/` remains the specialist-agent root for this release.
- `references/tool-fallbacks.md` defines honest degradation when an external capability is unavailable.

No installer may copy or wrap skill bodies, expose the removed command surface, promote repository-local guidance into user-global guidance, or create speculative skill and agent roots.

## Global guidance

The `setup` skill may create one mutually exclusive link between two existing supported global-guidance files. It validates the source and target, rejects cycles, and requires approval before replacement. Cursor-style global guidance remains documentation-only until a verified file target exists.

## Quality and release

```bash
python3 scripts/plugin_maintenance.py check
python3 scripts/plugin_maintenance.py docs --write
```

The maintenance script is the sole writer for marked skill tables in this file and the `help` skill. `VERSION` is authoritative for release `3.0.0`; the root `CHANGELOG.md` records the breaking migration.

## Requirements

Individual skills declare semantic capabilities in `skill-catalog.json` and explain any project-specific prerequisites in their own instructions. Missing external capabilities follow `references/tool-fallbacks.md`.
