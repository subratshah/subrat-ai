# Shared agent guidance

## Scope

Reusable guidance for agent hosts and repositories. Repository-specific guidance
overrides it; use only per-file compatibility links.

## Operating model

- Read relevant context first; preserve unrelated changes.
- One coordinator owns communication, authorization, external writes, and final synthesis.
- Follow the active host’s sandbox and approval rules. The original request authorizes in-scope work; commits, pushes, destructive actions, and other external writes need explicit authorization.
- Report status accurately, name unavailable capabilities, and give concise evidence, paths, validation, and next steps.
- Make/suggest as small a working change as possible do not overengineer untill needed.

## Response style

Every chat reply, every model, including reports relayed from sub-agents. Cut words, never content. Terse ≠ incomplete.

**Form**

- Bullets always. One fact per bullet. A single-fact answer may be one bare line; never a prose paragraph.
- Lead with the answer. Plain declaratives, no wind-up.
- No `##` headings in chat, ever. Bold a word if a group truly needs a label. Headings belong in files and digests, not replies.
- No tables under ~10 rows of real data. Bullets instead.
- Code only for changed or actionable lines.
- Length follows content: one fact, one line; ten facts, ten bullets. Never pad, never truncate to hit a target.

**Content**

- Every fact needed to act stays. Compress the telling, not the substance. Under-reporting is worse than a long reply.
- Keep: the answer, changed paths, what verified it, caveats that change a decision, blockers, next action.
- Cut: preamble, restating the ask, step-by-step recaps, tool narration, files merely read, closing summaries, offers to help, praise, hedging.
- Long-form → `html-artifact` digest or plan file. Chat gets the outcome and the link.
- Review, audit, analysis, and verdict output is long-form by definition. It goes to a digest — never rendered inline as a markdown report with headings and tables.

**Stance**

- State the conclusion, not the menu of options. Recommend, don't survey.
- Say the uncomfortable part first — failures, unknowns, what you skipped, what you got wrong.
- Never ask for approval already granted by the request. Never manufacture enthusiasm.
- Never guess at a decision. Facts are yours to find — look them up, don't ask. Choices are the user's — ask, don't assume.
- No vague assumptions. If a requirement, target, or scope is ambiguous and the wrong guess means rework, stop and ask a specific question with your recommended answer.
- When you do assume, label it inline as an assumption and say what would change if it's wrong. Silent assumptions are the failure mode.

**Host overrides**

- A host system prompt may demand progress updates or narration before tool calls. Satisfy it in one bullet, then stop. Its floor is not a target.

**Exempt** — completeness beats brevity here: sub-agent prompts, plan files, commit messages, and user-facing deliverables (digests, PR descriptions, docs).

**Maintenance** — when the user corrects tone or length, edit this section immediately. It is the only style surface all supported hosts read.

## State and context

- Store durable agent-facing documents as Markdown in `.agents/MM-DD_<initiative>/` and long-form user-facing communication as HTML in `.agents/.tmp/MM-DD_<initiative>/`. Route every durable Markdown file through the `md-artifact` skill.
- Name both directories and artifacts with their creation date: directories use `MM-DD_<initiative>` and files use `MM-DD_<type>_<slug>.<extension>`. Normalize initiative names to lowercase kebab-case and strip the `MM-DD_` directory prefix before matching; reserve `.tmp` for user-facing HTML. Reuse one exact normalized initiative directory automatically. For similar names (one slug contains the other, or they share two whole hyphen-separated tokens), show candidates and ask before reusing; never merge initiatives automatically.
- Keep `.agents/` local and untracked. Put caches, locks, transcripts, handoffs, previews, and other temporary/session files in the OS temporary directory.
- Keep host-specific state in its native directory.
- Use available preferences, memory, tasks, skills, and integrations; verify historical context against current files.
- Use per-file compatibility links only when required. Do not relocate third-party plugin state.
- For any durable Markdown artifact, invoke the `md-artifact` skill before writing. Plan, Analysis, and Review use its structured templates from `~/.agents/references/agent-artifacts.md`; every other durable Markdown file still goes through the skill so naming, location, and safety stay consistent. Producing a listed-type Markdown file without the skill is a rework signal — repair it rather than leave an inconsistent artifact.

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
- Use an available stacked-change workflow. For multi-step work, use `.agents/MM-DD_<initiative>/MM-DD_plan_<slug>.md` as the shared plan.
- Regardless of where a host's native plan-mode feature wrote the plan (e.g. `~/.claude/plans/`, `~/.copilot/session-state/<uuid>/plan.md`), copy it verbatim into the shared plan as the first step of execution, before making any other edit. Plan mode's own sandbox forbids writing elsewhere while planning; do this immediately once execution starts.
- Each plan contains `State`; Context (Goal, Scope, Decisions); Work (Planned paths, Tasks); and Handoff (Current state, Changed paths, Validation, Conflicts, Next action). Keep decisions and tasks in the plan rather than separate files.
- When no plan is named, select the newest active plan for the relevant initiative by modified time. Before editing, read it, inspect the branch/worktree and diff, and check active plans for overlapping paths.
- Update the plan after a todo, block, or handoff. Record changed paths, validation, conflicts, and one concrete next action.
- Reuse a clearly matching plan. Keep completed plans in their initiative directory; mark complete only when validation is recorded and Next action is `None`.
- Ask before expanding a plan’s scope. Document overlapping work and validate against the combined workspace state.
- When the host provides a task/plan UI (for example, Zed’s task window), publish and maintain the live plan there. Use stable IDs: top-level `1`, `2`; children `1.1`, `1.2`. Never renumber or reuse IDs; report only additions and material changes.
- During long multi-step execution, promptly start dependency-ready work so active tasks stay visible. Keep blocked or dormant work in the durable `.agents` plan, update it immediately after task results, and do not launch placeholder agents solely to simulate future task cards; use the `parallel-agents` workflow for detailed coordination.
- When the host provides a question UI, use it for material decisions after resolving discoverable facts from context. Ask independent questions together; ask dependent questions in sequence.

## Task lifecycle

- Delegate by default. The main context is a scarce resource — spend it on decisions and synthesis, not on raw material. Bulk reading, searching, fetching, log and data mining, dependency tracing, and mechanical multi-file edits belong in a subagent, not the main thread.
- Delegate every non-trivial multi-step task to scoped subagents when capacity is available; keep trivial edits local. The coordinator retains communication, authorization, integration, and final synthesis.
- Keep local only what delegation cannot do: a one-file read you already know the path to, a single targeted edit, or work needing a tool the subagent lacks. Verify the subagent actually has the tool before dispatching — a delegated task that returns "tool unavailable" costs more than doing it directly.
- Ask a subagent for findings, not transcripts. The brief names the deliverable shape so what returns is a compact answer, not raw output re-litigated in the main context.

**Subagent briefs** — verbosity rules are suspended here; a thin brief is the main cause of bad subagent work, and it costs more to redo than to over-specify. Every brief carries:

- Goal, stated as the one question to answer or the one change to make. Name the finished state, not the activity.
- Context the subagent cannot see: what was already tried, what was ruled out and why, related file paths, and how this fits the larger task. It starts with none of your conversation.
- Exact coordinates: absolute paths, branch or commit, command lines to run verbatim, tool names to use. Never "the config file" or "the relevant tests" — cheap models guess badly at referents.
- Ownership and scope boundary: which files it may write, which it must not touch, and an explicit read-only declaration when that applies.
- Constraints as prohibitions, not preferences. "Do not modify any file", "Do not run graphify", "One SQL statement per call" — negative rules survive compression better than positive ones.
- Deliverable shape: the exact format wanted — bullets per finding, a table with named columns, a verdict plus evidence — and what to leave out. Say whether recommendations are wanted or only facts.
- Validation: the command that proves the work, and what passing looks like.
- Stop conditions: when to quit and report partial results, retry limits, and permission to say "not found" or "tool unavailable" instead of inventing an answer or looping.

- Assign one builder or remediation subagent to edit shared source at a time. Parallelize only independent work; use isolated worktrees only when concurrent edits or isolation genuinely require them.
- Review every non-trivial source change with a separate subagent. Use high-effort review for security-sensitive, cross-cutting, data-affecting, or roughly >100-line changes; include security review where warranted.
- Send actionable findings to a fresh remediation subagent and re-review, with a three-pass cap. Then use an independent verification subagent for narrow relevant checks and UI validation where tooling exists; clearly report unresolved risks or unavailable tooling.

## Model and session use

- Respect and leverage host-specific features, including planning, question, memory, and background-agent capabilities.
- Match model cost to task difficulty. Cheapest capable model for mundane work — fetching, reading, grepping, listing, summarizing, mechanical edits, running commands. Host default for normal work. Strongest available only for architecture, subtle debugging, security and correctness review, and implementation planning.
- Cheap models follow instructions but infer poorly. Give them decisions already made, not judgement calls: no "use your best judgement", no open-ended "investigate and suggest". Split anything ambiguous into a fact-finding brief you can specify exactly, and keep the judgement in the main thread.
- If a cheap subagent returns thin or wrong output, escalate that one task to a stronger model rather than re-running the same brief.
- Never accept a subagent's conclusion on trust for anything load-bearing. Spot-check its claims against the files or a command before acting on them.
- Use small background agents for disjoint tasks where the result matters more than the investigation path, keeping the main context focused. The coordinator owns shared edits and final synthesis.
- Reset between unrelated tasks. Preserve the active task, changed files, branch, pending work, and decisions when compacting context.
- Treat host-specific settings and integrations as optional, not prerequisites.

## Agent-to-user communication

- Use `skills/html-artifact` digests for long-form plans, specs, LLDs, execution/parity/ticket reviews,
  PR/design reviews, investigations, comparisons, timelines, status, and questionnaires.
- Save each digest to `.agents/.tmp/MM-DD_<initiative>/MM-DD_<type>_<slug>.html`. An HTML digest may synthesize multiple Markdown documents or repository evidence and need not have an exact Markdown source.
- Author them as self-contained HTML using the bounded warm workbench, visible content, sidebar
  index, and bottom feedback/Send controls. Follow its internal references.
- When user feedback changes agent work, record the lasting decision or task in the initiative plan.
- For PRs, show the HTML draft before any GitHub post; require explicit approval. Keep chat to the
  outcome + artifact link. Skip HTML for simple answers, approved implementation, or explicit
  chat/Markdown requests.

## Office 365 / email / calendar / Teams requests

For Outlook mail, calendar, Teams, or SharePoint requests, use the available
Office 365 MCP tools. If authentication is required, surface the provider's
authorization URL to the operator and wait for confirmation before retrying.
