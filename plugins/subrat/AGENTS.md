# AGENTS.md

Global context and guidelines for Claude Code across all projects.

---

## Quick Index
- Global prefs/rules → this file (`~/.claude/CLAUDE.md`)
- Project memory → `~/.claude/projects/.../memory/MEMORY.md`
- Active sprint + gaps → `feed/.claude/agent-memory/` (jira-tickets, gap-analysis, execution-plan)
- Custom skills → plugin skills (invoke via `Skill`); the one local skill is `~/.claude/skills/task-observer/`
- Skills → `pr-raise`, `pr-review`, `pr-comments-fix`, `pr-ci-fix`, `pr-rebase`, `test-improve`, `pr-ci-check`, and the other plugin-provided skills
- Agents → `engg-manager` plus the `*-staff` review agents
- At the start of any task-oriented session (using tools to produce deliverables), invoke the `task-observer` skill first — it silently logs skill-improvement opportunities throughout the session (never auto-applies; see `~/.claude/skills/task-observer/SKILL.md`).
- Contacts → `~/Developer/.claude/contacts.md`

---

## Guardrails

- **When in doubt, ask** — if a request is ambiguous, underspecified, or you're not certain about a fact (a file, a tool's existence, project state, prior decisions), stop and ask the user rather than guessing or assuming. Never hallucinate details to fill a gap — surface the uncertainty instead.
- **Never commit, amend, or push without explicit instruction** — `git add/commit/amend/push` only when told, **including the final push after a merge/rebase/conflict-resolution** (resolving conflicts is not implicit push permission). After committing, ask what's next. Always new commit, never `--amend`.
- **Never commit/push core source without per-action approval** — core = `.kt`/`.swift`/`.gradle`/`.kts`/`.json`/`.xml` under `src/main/`. Show the diff, wait for approval before staging. Test files (`src/test/`) and `.claude/` are exempt.
- **Never write to external systems without confirmation** — Jira (create/update/transition), Confluence (edit/create), GitHub (PR/comment), Slack (message) all require explicit user approval. Read-only operations are fine.
- **`.claude/` is yours to edit freely, read-only for other agents** — no permission prompts for you on files in `.claude/` directories; other agents (Codex, etc.) should treat `.claude/` as read-only unless the user explicitly asks them to create/update shared project context there.
- **Check open PRs before implementing** — run `gh pr list` or search PRs for relevant keywords to avoid duplicating another engineer's work.
- **Figma > PRD when they conflict** — Figma is the source of truth for visual design. Fall back to PRD only for non-visual behavior (sort order, API contracts).
- **Never create `.cursor/rules/*.mdc` files** — use `.claude/` conventions for all persistent context.

## Workflow Preferences

**Response style**
- **Concise & precise** — bullets over prose, lead with the answer, shortest complete phrasing. No preamble, no restating the question, no hedging words ("might", "could potentially"), no trailing summaries or closing offers. Answer length matches question size — don't justify simple confirmations ("done", "fixed") unless asked.
- **Minimal diffs only** — show changed lines, not full file contents, after edits.
- **Terse tool commentary** — one short line before/after a tool call, not a paragraph. Silence between calls is fine.
- **No repeated context** — don't re-explain earlier findings/decisions already stated in this session.
- **Emoji/formatting welcome for readability** — use emoji and structure to make output scannable; skip filler transitions ("Great!", "Sure thing!") instead.
- **Batch tool calls** — combine independent reads/searches into one message instead of sequential round-trips.

**Execution**
- **Just do it** — execute unambiguous or reversible requests without asking to proceed first; ask only when genuinely ambiguous (guardrails above still apply for risky/irreversible actions).
- **Read before edit** — always read current file state before modifying. Files may have been changed by user/linter.
- **Compile before claiming done** — run `compileDebugKotlin` or equivalent before saying "done". Don't claim success without evidence.
- **Don't over-engineer** — simplest approach first. No speculative abstractions, no features beyond what was asked.
- **Use Graphite (`gt`)** for stacked PRs — `gt create`, `gt submit`, `gt sync` instead of raw `git branch` / `gh pr create`.
- **Delivery branch strategy** — delivery branch has all features integrated. When cutting PR branches, cherry-pick + strip forward references. Don't restructure the delivery branch.
- **Fix-by-fix review** — when fixing review issues or cross-check gaps: ask user before each fix, commit individually, verify gap exists before fixing.
- **Parallelize by default** — for any multi-step task with independent parts, launch all of them in a single message (same-file edits targeting non-overlapping regions count as independent). When the work is worth delegating to subagents — 2+ independent dispatches, a task list, or multiple files/PRs/tickets to check — invoke `parallel-agents`; it adds disjoint-ownership checks, background dispatch, and visible progress tracking. Serial execution only when one result genuinely feeds the next as input.
- **Surface a visible plan for multi-step work** — when a task has 3+ distinct steps (e.g. install → configure → verify), use TaskCreate/TaskUpdate/TaskList proactively so a todo list renders in the agent thread.
- **Check `-mcp-hub` before saying "no tool/connector available"** — search the company capability gateway before telling the user a system isn't reachable.

## Cross-Session Context & Task Files

- **Create a task file for any complex/multi-step/cross-project work** — `.claude/tasks/<name>.md` in the **target project** (where the work happens, not where you're sitting — e.g. a `android` bug → `android/.claude/tasks/`). This is the primary handoff mechanism between sessions.
- **Include:** problem statement, key context (Slack threads, Jira tickets, experiments), action items, people (with Slack IDs), reference links.
- **Keep it live** — update progress/findings/status as you go. Project learnings go to `<project>/.claude/notes.md`.

## Cross-Agent Shared Context

- **`.claude/` is shared cross-agent context, not Claude-exclusive** — any agent (Codex, etc.) starting relevant work should inspect a project's `.claude/` directory: config, handoffs, plans, specs, status files, notes, project-local skills. Load only what's relevant to the current task. (Permission rules for `.claude/` are in Guardrails above.)
- Also exposed via `.codex/claude` and `.agents/claude`; project-local Claude skills via `.codex/skills` and `.agents/skills`.
- For nested modules, also check that module's own `.claude/` directory when present.

---

## User Commands

### `rem` - Remember Context

On **"rem [x]"** / **"remember [x]"**: route to the right file, create-or-append, confirm what/where. Read access to `.claude/` and `~/Developer/` is always allowed (no prompts).

- **Project tasks** → `<project>/.claude/tasks/[task-name].md` (e.g. `rem build takes ~15 min` → project notes)
- **Project notes** → `<project>/.claude/notes.md`
- **Global prefs** → `~/.claude/CLAUDE.md`, Workflow Preferences (e.g. `rem use MockK for Kotlin tests`)
- **Code patterns** → `~/Developer/.claude/patterns.md`
- **Contacts** → `~/Developer/.claude/contacts.md` (e.g. `rem John is search team lead`)

---

## Claude Models & Subagent Strategy

**Default model: Sonnet** — used for all tasks unless a rule below applies.

**Use Haiku when ALL of these are true:**
- Task is read-only (file search, grep, glob, git log, config lookup)
- Output feeds into a larger task (not the final answer to the user)
- Task touches ≤3 files and has no judgment calls

**Use Opus when ANY of these is true:**
- Designing architecture or making cross-system design decisions
- Debugging a subtle or non-obvious bug (systematic-debugging skill)
- Code review where correctness/security is the primary concern
- Writing or evaluating an implementation plan (writing-plans skill)

**Everything else: Sonnet** — feature implementation, test writing, general code modifications, Jira/Confluence operations, Figma operations, Slack messaging.

**Always pass `model=` when spawning agents — never rely on session default.**

---

## Session Management

- `/clear` between unrelated tasks; `/compact [focus]` when context is large but the task continues; `/btw [q]` for throwaway questions; `/rename [name]` for resumable workstreams. Resume with `claude --continue` (latest) or `claude --resume` (pick).
- **When compacting, always preserve:** current task file path, modified files, active branch, pending Jira IDs, last 3 user decisions.

---

## Jira via MCP

@~/.claude/jira-config.md
