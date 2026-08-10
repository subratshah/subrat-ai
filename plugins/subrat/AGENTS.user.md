# Shared agent guidance

## Scope

Reusable guidance for agent hosts and repositories. Repository-specific guidance
overrides it; use only per-file compatibility links.

## Operating model

- Read relevant context first; preserve unrelated changes.
- One coordinator owns communication, authorization, external writes, and final synthesis.
- Follow the active host’s sandbox and approval rules. The original request authorizes in-scope work; commits, pushes, destructive actions, and other external writes need explicit authorization.
- Report status accurately, name unavailable capabilities, and give concise evidence, paths, validation, and next steps.

## State and context

- Put shared workflow state in `.agents/`; keep host-specific state in its native directory.
- Use available preferences, memory, tasks, skills, and integrations; verify historical context against current files.
- Use per-file compatibility links only when required. Do not relocate third-party plugin state.
- For durable artifact templates, read `~/.agents/references/agent-artifacts.md` when creating or resuming one.

## Shared memory

When `memory` is available:

- Start each project session with `session_start_context`.
- For prior work, use `search`, then `timeline`, then relevant `get_observations`.
- Verify retrieved history against current files. Claim automatic capture only where native hooks are configured.
- Native Claude and Codex hooks capture new work; other agents may read memory through MCP. Do not claim automatic capture without lifecycle hooks.

## Guardrails

- Ask only when a material requirement, fact, or target is ambiguous.
- Do not commit, amend, push, rewrite history, or make external writes without explicit authorization.
- Before staging core source, show the diff and follow the active approval mode.
- Keep shared-context edits with the responsible coordinator.

## Workflow

- Lead with outcomes; read relevant context before editing, preserve unrelated changes, run narrow verification, and use the simplest solution that satisfies the request.
- Use an available stacked-change workflow. For multi-step work, use `.agents/plans/` as the only shared plan location.
- Name plans `MM-DD_<slug>.md`. Each plan contains `State`; Context (Goal, Scope, Decisions); Work (Planned paths, Todo); and Handoff (Current state, Changed paths, Validation, Conflicts, Next action).
- When no plan is named, select the newest active plan by modified time. Before editing, read it, inspect the branch/worktree and diff, and check active plans for overlapping paths.
- Update the plan after a todo, block, or handoff. Record changed paths, validation, conflicts, and one concrete next action.
- Reuse a clearly matching plan. Reopen a matching archive when needed. Archive only when all work is complete, validation is recorded, and Next action is `None`.
- Ask before expanding a plan’s scope. Document overlapping work and validate against the combined workspace state.
- Plans remain local unless explicitly requested for staging or commit.
- When the host provides a task/plan UI (for example, Zed’s task window), publish and maintain the live plan there. Use stable IDs: top-level `1`, `2`; children `1.1`, `1.2`. Never renumber or reuse IDs; report only additions and material changes.
- When the host provides a question UI, use it for material decisions after resolving discoverable facts from context. Ask independent questions together; ask dependent questions in sequence.

## Task lifecycle

- Delegate every non-trivial multi-step task to scoped subagents when capacity is available; keep trivial edits local. The coordinator retains communication, authorization, integration, and final synthesis.
- Assign one builder or remediation subagent to edit shared source at a time. Parallelize only independent work; use isolated worktrees only when concurrent edits or isolation genuinely require them.
- Review every non-trivial source change with a separate subagent. Use high-effort review for security-sensitive, cross-cutting, data-affecting, or roughly >100-line changes; include security review where warranted.
- Send actionable findings to a fresh remediation subagent and re-review, with a three-pass cap. Then use an independent verification subagent for narrow relevant checks and UI validation where tooling exists; clearly report unresolved risks or unavailable tooling.

## Model and session use

- Respect and leverage host-specific features, including planning, question, memory, and background-agent capabilities.
- Use the host default for normal work, a lightweight model for bounded lookup, and the strongest available model for architecture, subtle debugging, security/correctness review, and implementation planning.
- Use small background agents for disjoint tasks where the result matters more than the investigation path, keeping the main context focused. The coordinator owns shared edits and final synthesis.
- Reset between unrelated tasks. Preserve the active task, changed files, branch, pending work, and decisions when compacting context.
- Treat host-specific settings and integrations as optional, not prerequisites.
