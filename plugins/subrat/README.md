# subrat plugin

Agent-agnostic engineering workflows with one canonical skill body per capability. See
[`references/skill-authoring.md`](references/skill-authoring.md) for the portable, model-first
authoring and lifecycle rules.

## Start with Captain

Ask `captain` for an outcome when you do not already know which workflow to use. It discovers the
smallest safe route from the discovered skill tree instead of relying on a fixed skill-name decision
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

_Generated from `skills/*/SKILL.md`; run `plugin_maintenance.py docs --write` after changing a skill._

### Pull requests

| Skill | Purpose |
|---|---|
| `pr-branch-size` | Show branch diff statistics and flag pull requests that are difficult to review. |
| `pr-ci-check` | Run read-only Android CI checks against the changed Gradle modules. |
| `pr-ci-fix` | Diagnose pull-request CI failures and apply selected local fixes after approval. |
| `pr-comments-fix` | Preview and apply selected pull-request review fixes after approval. |
| `pr-pre-push` | Summarize commits, checks, and risks before an explicitly approved push. |
| `pr-raise` | Verify a branch, run specialist review, and raise a pull request after approval. |
| `pr-rebase` | Restack a branch stack onto trunk with explicit conflict and push gates. |
| `pr-review` | Review a pull request or local diff with needed specialist lenses and evidence-based findings. |
| `pr-review-stack` | Coordinate stacked, dependent, or chained pull-request reviews; review batches or waves; parent-base review requests; and multi-PR review planning. Use for two or more related PRs; route an ordinary one-PR review to pr-review. |
| `pr-status` | Report branch-stack health, verification state, reviews, and conflicts. |
| `pr-sync-desc` | Draft a work-item-backed pull-request description and update it only after approval. |

### Planning

| Skill | Purpose |
|---|---|
| `plan-execution` | Turn requirements and designs into durable execution context for future sessions. |
| `plan-handoff` | Update the live task plan with decisions, state, and next actions. |
| `plan-lld` | Resolve requirement gaps and produce a low-level design before implementation. |
| `plan-platform-parity` | Compare platform implementations, designs, and requirements to identify parity gaps. |
| `plan-spec` | Interview the user and write a decision-complete feature specification. |
| `plan-ticket` | Break a parent Jira item into evidence-backed, independently reviewable child stories after approval. |

### Projects

| Skill | Purpose |
|---|---|
| `project-status` | Maintain an initiative status history, delta report, and engineering plan. |
| `project-tracker` | Read, initialize, or refresh a six-page initiative tracker from Jira, GitHub, Slack, and Confluence. |

### Delivery

| Skill | Purpose |
|---|---|
| `daily-standup` | Draft a daily standup from work items, code reviews, messages, and knowledge activity. |
| `dd-dashboard-check` | Compare current dashboard health with a seven-day baseline and draft a shareable health card. |

### Quality

| Skill | Purpose |
|---|---|
| `analytics-impl` | Map an analytics specification to code and implement selected events after approval. |
| `design-review` | Review a design frame, screenshot, or UI description for visual quality and compliance. |
| `fact-check` | Verify factual claims against current primary evidence without applying corrections. |
| `second-opinion` | Independently verify completed work with one read-only reviewer and an evidence-backed verdict. |
| `test-improve` | Audit test gaps and write selected Android unit tests after approval. |

### Utilities

| Skill | Purpose |
|---|---|
| `agent-init` | Initialize a repository with evidence-based AGENTS.md guidance and Claude, Copilot, Codex, and optional Cursor compatibility links. |
| `btw` | Run a small, explicit read or write task in the background while the primary task continues. Use when the user says "BTW" or asks for a non-blocking aside that must not take over or interrupt the current task. |
| `captain` | Route an engineering request to the smallest safe Subrat workflow. |
| `commit-strategy` | Group and stage Git commits for a non-trivial working-tree diff. Pass `fixup` to group changes by existing commits and prepare `git commit --fixup` follow-ups. Use immediately before staging or committing a prepared diff; exclude unrelated changes and show the staging plan required by the active host approval policy. Do not use for commit-message wording, scope conventions, releases, publishing, or ordinary Git status questions; read repository guidance for those rules. |
| `fleet` | Coordinate two or more approved delivery tasks and verify their combined local result. |
| `help` | List the plugin skills by workflow family and explain how to invoke them. |
| `html-artifact` | Use for substantial plans, specs, LLDs, execution/parity/ticket/PR/design reviews, investigations, comparisons, timelines, status, questionnaires, wireframes, or editable reports that benefit from a local HTML surface. Use the warm bounded workbench; draft PR reviews before GitHub posting. Skip simple answers, ordinary implementation, and explicit chat/Markdown requests. |
| `parallel-agents` | Partition independent work across subagents with disjoint ownership and live progress. |
| `plugin-force-update` | Refresh Subrat plugin installations or preview and apply the central cross-host skill catalog, only when the user explicitly requests an update. |
| `setup` | Perform initial Subrat plugin, guidance, or project configuration without owning skill catalog reconciliation. |
| `ship` | Deliver one approved local repository change through focused verification and one repair pass. |
| `treehouse` | Use when any agent needs to create, acquire, reuse, release, or inspect a Git worktree—including isolated edits, parallel tasks, branch changes, or safe local verification. |

<!-- END GENERATED:SKILL-CATALOG -->

## Discovery contract

- `skills/<name>/SKILL.md` is the only workflow implementation.
- Host manifests expose that directory through native discovery.
- Filesystem discovery of `skills/*/SKILL.md` is the runtime capability surface.
- Host-specific invocation policy is configured by the host adapter; it is not part of canonical
  `SKILL.md` frontmatter.
- Static checks validate Agent Skills frontmatter, local references, generated discovery docs, manifests,
  and fixture parity; runtime execution still depends on the host and available capabilities.
- Specialist profiles live as optional read-only lenses under the skills that consume them.
- `references/tool-fallbacks.md` defines honest degradation when an external capability is unavailable.

No installer may copy or wrap skill bodies, expose the removed command surface, or create speculative skill and agent roots.

## Host capability matrix

| Host           | Skills                      | Specialist lenses                                    | Update workflow           |
| -------------- | --------------------------- | ---------------------------------------------------- | ------------------------- |
| Claude         | Native manifest             | Native                                               | Supported                 |
| Codex          | Native manifest             | Native                                               | Supported                 |
| Cursor         | Central catalog through a whole-directory link; optional local plugin link | Host-native support varies | Fresh session |
| GitHub Copilot | Central catalog through a whole-directory link | Existing profiles require host-runtime certification | Fresh session |
| Zed Agent      | Real central `~/.agents/skills` directory | Zed-native; external threads use their host config | Fresh session after reconciliation |

All MCP-dependent workflows additionally require the relevant host MCP server and credentials.

### Shared MCP connection

All supported hosts use the shared registry in [`mcp/servers.json`](mcp/servers.json). Run the sync
utility from the repository root to inspect or project it:

```sh
python3 plugins/subrat/scripts/mcp_sync.py status
python3 plugins/subrat/scripts/mcp_sync.py apply --approved
```

The bridged `subrat-` entry exposes the complete upstream MCP surface; the bridge does not
filter tools or other operations. Slack and Atlassian are delivered natively for OAuth compatibility.
See [`mcp/README.md`](mcp/README.md) for secret handling and audit commands.

## Setup and local development

Bootstrap without prior skill discovery by running:

```sh
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
```

For initial live local plugin discovery, run `local-hosts plugins/subrat YYYY-MM-DD --approved`. It
creates only the Cursor local-plugin link and re-adds Codex from the already-local marketplace
snapshot. Claude and Copilot support one-shot sessions with `--plugin-dir plugins/subrat`. Codex has
no live-link mode and requires a local marketplace refresh after changes. `local-hosts` does not
create or reconcile per-skill links.

For ongoing cross-host skill discovery, invoke `plugin-force-update` mode `skill catalog`. It sources
only enabled Claude plugins, canonical Subrat from a clean local `main` checkout, and real standalone
directories already under `~/.agents/skills`; local `main` remains authoritative when it differs from
origin, and cached Subrat plugin copies are excluded.
It automatically previews bootstrap, reconcile, repair, or an explicitly requested rollback and
requires `approve <fingerprint>` for that exact plan.

`~/.agents/skills` remains the real central directory. Codex, Copilot, and Cursor link their whole
`skills` directories to it. Claude keeps a real `~/.claude/skills` directory and receives only
standalone skills as individual links because enabled Claude plugins already expose plugin skills.
Managed plugin entries use `<plugin>:<skill>`. Disabled-plugin entries are removed only after preview;
failed sources and unmanaged state are preserved. Migrations are transactionally backed up and
recorded for requested rollback. Start fresh host sessions after apply.

The catalog distributes skills only. Full Subrat plugin behavior remains enabled in Claude from the
already-local directory marketplace, while local plugin cache refresh remains the existing
`plugin-force-update` `remote plugin` behavior. Wrapper/frontmatter UI deduplication is deferred, so a
host may display both a plugin-provided skill and its catalog entry or show the source frontmatter
name.

GitHub distribution uses the repository marketplaces for Claude, Codex, Cursor, and Copilot.

### Host commands

| Host | Manifest | Local checkout | Published plugin |
| --- | --- | --- | --- |
| Claude | `.claude-plugin/plugin.json` | Run `local-hosts` for a persistent install from the local directory marketplace; use `claude --plugin-dir plugins/subrat` for a live development session. | Install `subrat` from the `subrat-ai` marketplace and start a new session. |
| Codex | `.codex-plugin/plugin.json` | Run `local-hosts` after plugin source changes; use `skill catalog` for central skills. Codex has no live plugin-link mode. | `codex plugin add subrat@subrat-ai` after adding the marketplace. |
| Copilot | `.plugin/plugin.json` | `copilot --plugin-dir plugins/subrat`; use `skill catalog` for central skills. | `copilot plugin marketplace add https://github.com/<owner>/subrat-ai`, then `copilot plugin install subrat@subrat-ai`. |
| Cursor | `.cursor-plugin/plugin.json` | Run `local-hosts` for the local plugin link; use `skill catalog` for the whole-directory central skills link. | Add the repository marketplace and install `subrat` in Cursor. |

Start a fresh session after installing or refreshing a plugin. Specialist profiles use the shared
direct-profile fallback where a host does not support their native schema.

## Quality and release

```bash
python3 scripts/plugin_maintenance.py check
python3 scripts/plugin_maintenance.py docs --write
python3 scripts/plugin_maintenance.py version --write
```

The maintenance script is the sole writer for marked skill tables in this file and the `help` skill.
`VERSION` is the only authored current version. The version writer projects it into required host
manifests; the root `CHANGELOG.md` stores the release history.

## Release history

Read the version-by-version notes in [CHANGELOG.md](CHANGELOG.md).

## Requirements

Individual skills explain project-specific prerequisites in their own instructions. Missing external capabilities follow `references/tool-fallbacks.md`.
