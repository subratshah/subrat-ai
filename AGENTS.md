# Subrat AI project guidance

## Scope

This file adds repository-specific guidance to the user-level agent guidance.
It overrides user-level guidance only where stated explicitly and does not
restate the shared operating model.

`CLAUDE.md` is a compatibility symlink to this file so both hosts read the same source.
Do not add `AGENT.md` (singular), `.github/copilot-instructions.md`, or Cursor
rule aliases: Cursor and Copilot already load the root `AGENTS.md`, and duplicate
instruction sources create conflicting context.

## Host-neutral project state

- Use `.agents/` for shared project state created by Subrat workflows:
  configuration, plans, specs, handoffs, status, worktrees, and agent memory.
- Keep host-owned files in their native locations: `.claude/settings.json`,
  `.codex/`, and host plugin manifests or hook configurations.
- `.superpowers/` and `docs/superpowers/` are owned by the third-party
  `superpowers` plugin, which hardcodes these paths in its skill
  instructions. Leave them outside `.agents/` rather than patching the
  plugin to relocate them.
- Never symlink an entire host directory. If a legacy `.claude/` state path must
  remain available, use a per-entry compatibility link after preview and approval.
- `plugins/subrat/skills/` and `plugins/subrat/agents/` remain canonical plugin
  content; `.agents/skills` is only for project-installed shared skills.

## Shared memory

When the `claude-mem` MCP tools are available:

- At the start of a session, call `session_start_context` for the current project.
- For questions about prior work, use `search`, then `timeline`, then `get_observations` only for the relevant IDs.
- Treat retrieved memory as historical context and verify it against the current files before changing code.
- Native Claude and Codex hooks capture new work automatically. Other agents may read the shared memory through MCP; do not claim automatic capture unless their host has lifecycle hooks configured.

## Multi-agent handoff

For work spanning agent sessions, use the existing `.agents/tasks/<task>.md` file
as the live baton.

- Before work, read the task, claim one bounded action under `## Actions`, and
  record its owner.
- Before yielding, record changed paths, validation, decisions, blockers, and
  exactly one next action.
- A successor resumes from the task file, not chat history. Archive the task
  only when no next action remains.
- Use existing plans for multi-step decisions; do not create new coordination
  directories.

## Commit strategy

- Prefer the fewest logical, independently reviewable and revertible commits.
- For broad cross-cutting changes, prefer roughly four to seven sizeable domain commits over one mega-commit or many file-by-file commits.
- Keep implementation, its tests, and directly generated artifacts together.
- Separate foundational contracts, behavioral migrations, and release metadata only when each forms a coherent change.
- Never include unrelated existing or untracked files in a commit.
- Before staging, show the proposed commit order, exact file groups, validation, and messages. Follow the active host approval mode; in full-access/no-approval mode, proceed without another prompt when the user already requested the commit.
- Version incrementally for each release, defaulting to the next patch version unless the user explicitly requests a minor or major bump.

## Commit message conventions

- Scope by the specific skill, command, agent, or reference directory touched (for example, `pr-review`, `fleet`, `plan-in-html`, or `worktree-pool`), matching the file or directory name. Never use the generic plugin name `subrat`, since every commit in this repository lives under `plugins/subrat/`.
- Drop the scope entirely (`type: description`, without parentheses) when a change is genuinely cross-cutting across three or more unrelated categories rather than picking one component to name.
- `feat` adds or changes user-visible or agent-visible behavior. `refactor` is internal restructuring with no externally visible behavior change.
- Check `git log --format=%s -20` for precedent before choosing a scope when unsure.

## Graphify

If `graphify-out/.graphify-disabled` exists, do not use Graphify automatically. Use normal search/read tools unless the user explicitly requests Graphify.

When `graphify-out/graph.json` exists:

- For codebase questions, first run `graphify query "<question>"`; use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts.
- Prefer `graphify-out/wiki/index.md` for broad navigation when it exists.
- Read `graphify-out/GRAPH_REPORT.md` only for broad architecture review or when query, path, and explain do not provide enough context.
- After modifying code, run `graphify update .` to keep the graph current.
