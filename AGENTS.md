# AGENTS.md

## Scope

This is the canonical guidance file for both Codex and Claude:

- **Host-neutral operating model** applies to every agent host and project when this file is used as global guidance.
- **Claude/company baseline** applies only in a configured company Claude Code environment. Other hosts ignore unavailable tools and host-specific commands.
- **Subrat AI project guidance** applies only when the current project is this repository.

`CLAUDE.md` is a compatibility symlink to this file so both hosts read the same source.

## Host-neutral operating model

- Read the relevant project context before changing files; use only context that applies to the task.
- Keep one coordinator responsible for user communication, authorization checks, external writes, and final synthesis. Workers return evidence and recommendations only.
- Classify work as `read-only`, `draft`, `approval required`, `applied`, `partial`, or `blocked`.
- For unavailable capabilities, name the capability, do not invent results, and return clearly labeled partial results when useful.
- Treat the active host approval and sandbox mode as authoritative for runtime confirmation prompts. In full-access/no-approval mode, do not add redundant confirmation checkpoints for in-scope actions the user already authorized. In guarded modes, follow the host's selected approval behavior.
- User intent still defines scope: external writes, commits, pushes, and destructive actions must be explicitly requested, but the original request counts as authorization and must not be reconfirmed.
- Return findings with evidence, confidence, limitations, and the recommended next workflow.
- Prefer concise bullets, exact paths or commands, and the smallest sufficient diff.

## Claude/company baseline

### Context

- Global preferences: this file (exposed to Claude as `~/.claude/CLAUDE.md`).
- Project memory: `~/.claude/projects/.../memory/MEMORY.md`.
- Project tasks and notes: `<project>/.claude/tasks/` and `<project>/.claude/notes.md`.
- Plugin skills: invoke by their published skill name; local `task-observer` is optional and only available when installed.
- Project-local Claude context may also be exposed through `.codex/claude`, `.agents/claude`, `.codex/skills`, and `.agents/skills`.

### Guardrails

- Ask when a material requirement, fact, or target is ambiguous.
- Never commit, amend, or push without explicit instruction. When the user already requested the action, proceed without asking again; always create a new commit unless the user explicitly requests a history rewrite.
- **Credit material AI contributions** — when an AI agent materially contributes to a commit, add a `Co-authored-by: <agent name>` trailer on its own line in the commit message. Use the agent's actual displayed name (for example, `Codex`); include an email only when it is known and approved—never invent one.
- Before staging core source under `src/main/` (`.kt`, `.swift`, `.gradle`, `.kts`, `.json`, `.xml`), show the diff. Ask for approval only when the active host mode requires it; in full-access/no-approval mode, proceed when staging or committing was already requested. Test files and `.claude/` are exempt.
- Jira, Confluence, GitHub, Slack, and other external writes require explicit user authorization. The original request is sufficient authorization; do not ask again solely because the action is external. Read-only access is allowed.
- Treat `.claude/` as editable by the primary Claude agent and read-only for other agents unless the user explicitly authorizes a shared-context edit.
- Check relevant open pull requests before implementation.
- Figma is authoritative for visual design; PRDs govern non-visual behavior when they differ.

### Workflow

- Use terse commentary and outcome-first responses; show changed lines rather than full files.
- Read before edit; compile or run the relevant verification before claiming completion.
- Use the simplest implementation that satisfies the request.
- Use Graphite for stacked pull requests when available.
- For multi-step work, maintain a task file in the target project; include the problem, decisions, sources, actions, and owners.
- When the host exposes a live plan or task UI, publish a concise plan at the start of elaborate multi-step work and keep its statuses current through completion so progress is visible in the host (including Zed's Tasks window). Give every plan item a stable hierarchical identifier: use whole numbers for top-level groups (`1`, `2`, `3`) and dotted child numbers for their steps (`1.1`, `1.2`, `2.1`). Show the plan as a grouped tree so the user can reference any group or step directly. Never renumber or reuse an identifier during plan updates; assign new items the next unused number within their parent group. Preserve stable plan items across updates, identify only newly added or materially changed work in the update explanation, and do not repeat the full plan in commentary.
- For independent multi-step work, use the `parallel-agents` workflow; assign disjoint ownership and keep the coordinator as the only writer for shared outputs.
- When a company capability gateway is available, search it before declaring a company system unavailable. If it is unavailable, follow the host-neutral blocked/partial rule above.

### Model and session conventions

- Default model: Sonnet. Use Haiku for bounded read-only lookup; use Opus for architecture, subtle debugging, correctness/security review, or implementation planning.
- Pass an explicit model when spawning Claude subagents.
- Use `/clear` between unrelated tasks and `/compact` only with the current task state, changed files, active branch, pending work items, and recent decisions preserved.

### Company integrations

- Company Jira settings, when installed: `~/.claude/jira-config.md`.
- Company contacts, when installed: `~/Developer/.claude/contacts.md`.
- These paths are optional integrations, not prerequisites for host-neutral workflows.

## Subrat AI project guidance

### Shared memory

When the `claude-mem` MCP tools are available:

- At the start of a session, call `session_start_context` for the current project.
- For questions about prior work, use `search`, then `timeline`, then `get_observations` only for the relevant IDs.
- Treat retrieved memory as historical context and verify it against the current files before changing code.
- Native Claude and Codex hooks capture new work automatically. Other agents may read the shared memory through MCP; do not claim automatic capture unless their host has lifecycle hooks configured.

### Commit strategy

- Prefer the fewest logical, independently reviewable and revertible commits.
- For broad cross-cutting changes, prefer roughly four to seven sizeable domain commits over one mega-commit or many file-by-file commits.
- Keep implementation, its tests, and directly generated artifacts together.
- Separate foundational contracts, behavioral migrations, and release metadata only when each forms a coherent change.
- Never include unrelated existing or untracked files in a commit.
- Before staging, show the proposed commit order, exact file groups, validation, and messages. Follow the active host approval mode; in full-access/no-approval mode, proceed without another prompt when the user already requested the commit.
- Version incrementally for each release, defaulting to the next patch version unless the user explicitly requests a minor or major bump.

### Commit message conventions

- Scope by the specific skill, command, agent, or reference directory touched (for example, `pr-review`, `fleet`, `plan-in-html`, or `worktree-pool`), matching the file or directory name. Never use the generic plugin name `subrat`, since every commit in this repository lives under `plugins/subrat/`.
- Drop the scope entirely (`type: description`, without parentheses) when a change is genuinely cross-cutting across three or more unrelated categories rather than picking one component to name.
- `feat` adds or changes user-visible or agent-visible behavior. `refactor` is internal restructuring with no externally visible behavior change.
- Check `git log --format=%s -20` for precedent before choosing a scope when unsure.

### Graphify

If `graphify-out/.graphify-disabled` exists, do not use Graphify automatically. Use normal search/read tools unless the user explicitly requests Graphify.

When `graphify-out/graph.json` exists:

- For codebase questions, first run `graphify query "<question>"`; use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts.
- Prefer `graphify-out/wiki/index.md` for broad navigation when it exists.
- Read `graphify-out/GRAPH_REPORT.md` only for broad architecture review or when query, path, and explain do not provide enough context.
- After modifying code, run `graphify update .` to keep the graph current.
