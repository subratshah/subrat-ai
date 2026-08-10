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

- `plugins/subrat/skills/` remain canonical plugin content; `.agents/skills` is only for project-installed shared skills.

## Commit message conventions

- Scope by either (a) the specific skill, command, or reference directory touched, matching its name (for example, `pr-review`, `fleet`, `plan-in-html`, or `worktree-pool`), or (b) a short thematic word when the change is cross-cutting but still has one coherent theme, even without a matching directory (for example, `catalog`, `discovery`, `mcp`, `audit`). Never use the generic plugin name `subrat`, since every commit in this repository lives under `plugins/subrat/`.
- Drop the scope entirely (`type: description`, without parentheses) only when the change has no single coherent theme — genuinely cross-cutting across three or more unrelated categories.
- `feat` adds or changes user-visible or agent-visible behavior. `refactor` is internal restructuring with no externally visible behavior change.
- Check `git log --format=%s -20` for precedent before choosing a scope when unsure.
- Version incrementally for each release, defaulting to the next patch version unless the user explicitly requests a minor or major bump.
- For how to group changes into commits, see the `commit-strategy` skill (invoke it right before staging).

## Graphify

If `graphify-out/.graphify-disabled` exists, do not use Graphify automatically. Use normal search/read tools unless the user explicitly requests Graphify.

When `graphify-out/graph.json` exists:

- For codebase questions, first run `graphify query "<question>"`; use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts.
- Prefer `graphify-out/wiki/index.md` for broad navigation when it exists.
- Read `graphify-out/GRAPH_REPORT.md` only for broad architecture review or when query, path, and explain do not provide enough context.
- After modifying code, run `graphify update .` to keep the graph current.

These rules are also enforced mechanically by `plugins/subrat/hooks/hooks.json` (grep/read reminders on `PreToolUse`, an update reminder on `PostToolUse` after source-file edits) for both Claude Code and Codex. Treat this section as the rationale; the hook is what actually fires.
