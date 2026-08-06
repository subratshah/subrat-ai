# subrat plugin

Agent-agnostic engineering workflows with one canonical skill body per capability.

## Start with Captain

Ask `captain` for an outcome when you do not already know which workflow to use. It discovers the
smallest safe route from the current catalog instead of relying on a fixed skill-name decision
table. Invoke a specific skill directly when you already know the workflow you need.

Captain previews its selected route and approval gate, then labels the verified result and any
uninvoked suggestions. The canonical formats live in the
[routing contract](references/routing-contract.md) and
[result contract](references/result-contract.md). Add `--trace` to expand the routing decision;
trace output excludes secrets and raw external content.

Use `fleet` directly for complex delivery that needs multiple isolated `ship` and `scout`
workstreams under one user-approved gate. It remains the multi-workstream coordinator, not the
default entry point for a single outcome.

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
| `plan-in-html` | Render multi-point planning documents as secure interactive browser review artifacts. |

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

## Discovery contract

- `skills/<name>/SKILL.md` is the only workflow implementation.
- Host manifests expose that directory through native discovery.
- `skill-catalog.json` uses catalog schema v2 to describe public skills and their capability modes:
  accepted inputs, produced artifacts, required capabilities, mutation policy, cost, domains, and
  concerns.
- The generated `routing-index.json` projects catalog v2 skill modes and read-only agent modes into
  the runtime discovery source. Captain filters and ranks that current index dynamically; adding or
  changing a catalog capability does not require a hand-written route table.
- Static checks validate catalog structure, generated discovery artifacts, and fixture coverage;
  runtime execution still depends on the host driver and available capabilities.
- `agents/` remains the specialist-agent root for this release.
- `references/tool-fallbacks.md` defines honest degradation when an external capability is unavailable.

No installer may copy or wrap skill bodies, expose the removed command surface, promote repository-local guidance into user-global guidance, or create speculative skill and agent roots.

## Global guidance

The `setup` skill may create one mutually exclusive link between two existing supported global-guidance files. It validates the source and target, rejects cycles, and requires approval before replacement. Cursor-style global guidance remains documentation-only until a verified file target exists.

## Quality and release

```bash
python3 scripts/plugin_maintenance.py check
python3 scripts/plugin_maintenance.py docs --write
python3 scripts/plugin_maintenance.py version --write
```

The maintenance script is the sole writer for marked skill tables in this file and the `help` skill.
`VERSION` is the only authored current version. The version writer projects it into required host
manifests and generated routing metadata; the root `CHANGELOG.md` stores the release history.

## Requirements

Individual skills declare semantic capabilities in `skill-catalog.json` and explain any project-specific prerequisites in their own instructions. Missing external capabilities follow `references/tool-fallbacks.md`.
