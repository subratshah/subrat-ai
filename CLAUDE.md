## Commit message conventions

- Scope by the specific skill/command/agent/reference directory touched (e.g. `pr-review`, `fleet`, `plan-artifact`, `worktree-pool`), matching the file/dir name — never the generic plugin name `subrat`, since every commit in this repo lives under `plugins/subrat/`.
- Drop the scope entirely (`type: description`, no parens) when a change is genuinely cross-cutting — touching 3+ unrelated categories (agents/commands/evals/hooks/references) — rather than picking one component to name.
- `feat` = adds or changes a user/agent-visible capability or behavior (including behavior changes to an existing command, e.g. changing a default or removing an interactive prompt). `refactor` = internal-only restructuring with no external behavior change. Don't use `refactor` just because the change "cleans something up" if callers see different behavior afterward.
- Check `git log --format=%s -20` for precedent before picking a scope name if unsure.

## graphify

> **Disabled:** If `graphify-out/.graphify-disabled` exists, do NOT use graphify automatically — fall back to normal grep/Read tools. Only use graphify if the user explicitly runs `/det-ai:build-graphify-graph`.


This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
