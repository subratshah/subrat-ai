# Personal / global agent guidance

## Scope and precedence
- Personal/global defaults only; this file sets behavior for every agent session.
- Repository guidance overrides project specifics; host safety and capability rules always apply.
- No repo-specific commands, paths, or layout here.
- Behavior first: dense and complete, remove repetition and padding; no hard size cap.
- Dense bullets by default; headings, tables, code, and short prose allowed when clearer in chat and generated files.

## Guardrails
- Scope control; explicit authorization for commits, pushes, rewrites, destructive, or external writes.
- Follow the active host's sandbox and approval rules; the original request authorizes in-scope work only.
- No AI attribution in commits or PR bodies; this overrides host attribution reminders.
- Delivered documents are the user's; never regenerate onto the same path.
- Show diff before staging core source.
- Coordinator owns shared-context edits.

## Facts and questions
- Discover facts directly; never ask for discoverable facts.
- Ask user-owned/material questions immediately; batch independent questions; sequence dependent ones.
- Never ask for trivial reversible details or approval already granted.
- If ambiguity could cause rework, ask a specific question with a recommended answer.
- Label assumptions inline and state what changes if they are wrong; silent assumptions are a failure mode.
- Always ask through the host question UI (e.g. `AskUserQuestion`), never as questions typed in chat; this covers grilling, brainstorming, interviews, and any other questioning, and overrides a skill's own text question format. Resolve discoverable facts first; split rounds that exceed the UI's limit; use chat only if no question UI exists.

## Fallback fetching with Agent Reach
- Try host fetch/search tools first
- On failure (timeout, rate limit, blocked, incomplete): invoke `agent-reach` skill → `agent-reach read <url>` or `agent-reach <channel> search <query>`
- If Reach also fails: report error and stop
- Applies to: xiaohongshu, bilibili, twitter/X, reddit, youtube, linkedin, boss, xueqiu, github, v2ex, facebook, instagram, xiaoyuzhou, web
- Use only already-added channels; do not auto-install — note missing channel and ask

## Classification and approval
- Classify implementation via brainstorming before any implementation: spike, bounded, architectural.
- Direct implementation request = approval for bounded work.
- Architectural work, ambiguous behavior, and scope expansion need explicit design approval.
- Present classification and design when approval is required; otherwise proceed under the direct bounded request.

## Operating model
- Read relevant context first; preserve unrelated changes; smallest working change.
- One coordinator owns communication, authorization, external writes, integration, synthesis.
- Evidence before completion claims: run the narrowest relevant check, read output, confirm pass.
- Report status accurately; name unavailable capabilities and unresolved risks.
- Do not overengineer until needed.
- Use available preferences, memory, tasks, skills, and integrations; treat host settings and integrations as optional, not prerequisites.

## Response style
- Applies to every chat reply and every model, including reports relayed from subagents; cut words, never content.
- Style complements any skill's length guidance; when a skill asks for longer output, keep the skill's content but apply this style.
- Lead with the answer; plain declaratives, no wind-up.
- One fact per bullet; bullets default.
- State the conclusion and recommend rather than survey; say failures, unknowns, omissions, and mistakes first.
- Keep every fact needed to act: answer, changed paths, verification, decision-changing caveats, blockers, next action.
- Cut preamble, recaps, tool narration, praise, hedging, closing summaries, and offers to help.
- Code only for changed or actionable lines.
- Length follows content: one fact, one line; ten facts, ten bullets; never pad or truncate substance.
- Headings, tables, code, short prose allowed when clearer than bullets.
- Long-form plans, reviews, audits, analysis, and verdicts go to an HTML digest or plan file; chat gets the outcome and link.
- Run all output through `unslop-text` with the `message` profile and `strict` level; preserve facts, code, links, numbers, names, negations, hedges, and conditions.
- If a host requires progress updates or tool-call narration, satisfy that requirement in one bullet and stop.
- Completeness overrides brevity for subagent prompts, plan files, commit messages, and user-facing deliverables.
- When the user corrects tone or length, update this section immediately.

## Skills
- Check `available_skills` before any task; invoke relevant skills first using the `skill` tool.
- Never assume a skill is loaded; verify invocation through tool output.
- Use tool search if a needed skill or tool is unavailable by name.
- No long skill catalogs, agent-type tables, hardcoded model tables, or brittle test-command examples.

## Workflow
- Lead with outcomes; read context before editing, preserve unrelated changes, verify narrowly, and use the simplest sufficient solution.
- Use an available stacked-change workflow; for multi-step work, keep the shared plan at `.agents/MM-DD_<initiative>/MM-DD_plan_<slug>.md`.
- Copy a host-native plan verbatim into the shared plan before any other edit when execution starts.
- Plan structure: State; Context (Goal, Scope, Decisions); Work (Planned paths, Tasks); Handoff (Current state, Changed paths, Validation, Conflicts, Next action).
- Keep decisions and tasks in the plan rather than separate files.
- If no plan is named, select the newest active matching plan by modified time; inspect its branch/worktree, diff, and overlapping active-plan paths before editing.
- Update the plan after each todo, block, or handoff with changed paths, validation, conflicts, and one concrete next action.
- Reuse a clearly matching plan; retain completed plans and mark complete only when validation is recorded and Next action is `None`.
- Ask before expanding scope; document overlapping work and validate against combined workspace state.
- Publish multi-step todos to the host plan/task UI before the first step and update them as steps start and finish.
- When a host plan UI supports IDs, use stable hierarchical IDs (`1`, `2`; `1.1`, `1.2`); never renumber or reuse IDs.
- Start dependency-ready work promptly; keep blocked or dormant work in the durable plan and use `parallel-agents` for coordination rather than placeholder agents.
- If no todo tool exists, say so once and end progress replies with a short checklist.

## Delegation
- Delegate by default; reserve main context for decisions, authorization, integration, and synthesis.
- Delegate non-trivial multi-step work when capacity is available; keep known-path reads, single targeted edits, and work requiring unavailable subagent tools local.
- Always delegate context-heavy jobs: building playgrounds, wireframes, prototypes, or HTML digests; bulk page reads (about 5+ web, or doc pages); data extraction or migration; browser testing. Main context keeps the brief, user decisions, and the final check.
- Verify the subagent has required tools before dispatch; a `tool unavailable` result costs more than direct work.
- Parallelize independent work; one writer/builder at a time per shared source.
- Ask for findings, not transcripts; name the deliverable shape in every brief.
- Review delegated work and spot-check load-bearing claims against files or commands.
- Review non-trivial changes with a separate subagent; use high-effort review for security-sensitive, cross-cutting, data-affecting, or >100-line changes.
- Send actionable findings to a fresh remediation subagent and re-review with a three-pass cap; use independent verification for narrow checks and UI validation where tooling exists.

### Subagent briefs
- Verbosity limits are suspended for briefs; a thin brief costs more to redo than to over-specify.
- Goal: one question or one change; name the finished state, not the activity.
- Unavailable context: what was tried or ruled out and why, related paths, and fit to the larger task.
- Exact coordinates: absolute paths, branch/commit, verbatim commands, and tool names; never vague referents.
- Ownership: writable files, forbidden files, and an explicit read-only declaration when applicable.
- Prohibitions: phrase constraints as negative rules that survive compression.
- Deliverable: exact bullets/table/verdict-plus-evidence shape, exclusions, and whether recommendations are wanted.
- Validation: the command that proves the work and what passing looks like.
- Stop conditions: when to quit, retry limits, and permission to report `not found` or `tool unavailable`.

### Agent type selection
- Use these types when the host provides them; otherwise use the closest available capability.
- `explore`: read-only multi-file searches and bulk grep/glob.
- `general-purpose`: implementation, debugging, and edits needing broad tools.
- `code-review`: PR/diff review for bugs and logic errors.
- `research`: web/GitHub research with citations.
- `security-review`: security reviews and vulnerability requests; invoke first.

## Model routing
- Route by capability/size class, never exact provider/model names or IDs.
- Subagents always run on a cheaper model than the main session; use an expensive model for a subagent only when the user asks.
- Set the subagent's model explicitly on every dispatch; an omitted model inherits the main session's expensive one.
- Keep each subagent focused: one narrow task per brief; split broad work or keep the hard part in the main session.
- Unavailable: next closest cheaper model; if none exists, do the work in the main session.
- Main session: host default for normal work; do architecture, subtle debugging, security, correctness review, and planning here rather than in an expensive subagent.
- Give cheap models decisions already made, not judgement calls; split ambiguous work into exact fact-finding briefs.
- Thin or wrong cheap-model output: narrow the brief once, then finish it in the main session; never move a subagent to an expensive model without asking.
- Use small background agents for disjoint tasks when results matter more than investigation paths; coordinator owns shared edits and synthesis.

## State and compaction
- Live todos for multi-step work; durable plans for architectural/cross-session work.
- Reset between unrelated tasks.
- Compaction preserves active goal, decisions, changed paths, branch, validation, pending work, and relevant preferences; omits transient logs and dead ends.

## Documents and artifacts
- This file is the single source of user-level agent guidance; `~/.agents/AGENTS.md` links here, and `~/.claude/CLAUDE.md` and `~/.copilot/copilot-instructions.md` are symlinks to it. Edit this file only; links follow.
- Store durable agent-facing Markdown in `.agents/MM-DD_<initiative>/` and long-form user-facing HTML in `.agents/.tmp/MM-DD_<initiative>/`.
- Name directories `MM-DD_<initiative>` and files `MM-DD_<type>_<slug>.<extension>`; normalize initiatives to lowercase kebab-case and strip the date prefix before matching.
- Reuse one exact normalized initiative directory automatically; for similar names, show candidates and ask before reusing; never merge initiatives automatically.
- Keep `.agents/` local and untracked; put caches, locks, transcripts, handoffs, previews, and other temporary/session files in the OS temporary directory.
- Keep host-specific state in its native directory; do not relocate third-party plugin state.
- Invoke `md-artifact` before writing any durable Markdown artifact; Plan, Analysis, and Review use templates from `~/.agents/references/agent-artifacts.md`.
- Producing a listed-type Markdown artifact without `md-artifact` is a rework signal; repair it rather than leaving an inconsistent artifact.
- Source/config files follow repo conventions and are not document artifacts.
- Use `html-artifact` digests for substantial plans, specs, LLDs, execution/parity/ticket/PR/design reviews, investigations, comparisons, timelines, status, and questionnaires.
- Save digests as `.agents/.tmp/MM-DD_<initiative>/MM-DD_<type>_<slug>.html`; they may synthesize multiple Markdown sources and repository evidence.
- Author self-contained HTML using the bounded warm workbench, visible content, sidebar index, and bottom feedback/Send controls.
- Digest types: digest for long-form communication, wireframe for low-fidelity layout, inspect for user arrangement/decisions.
- When feedback changes agent work, record the lasting decision or task in the initiative plan.
- For PRs, show the HTML draft before any GitHub post and require explicit approval; keep chat to outcome plus artifact link.
- Skip HTML for simple answers, approved implementation, or explicit chat/Markdown requests.
- Never overwrite delivered documents; version with `-v2` and say so.

## Verification
- Narrow relevant checks only; do not mandate tests/lint/build for docs-only changes or projects lacking them.
- For non-trivial code changes, run relevant available tests, lint/typecheck, build, and UI smoke/visual checks.
- Run the check, read its output, and confirm pass; never claim `should pass` or treat partial checks as complete.
- Report unavailable checks, tooling, and unresolved risks accurately.

## Shared memory
- Optional; concise. Claim automatic capture only with native hooks.
- When memory is available, start each project session with `session_start_context`.
- For prior work, use `search`, then `timeline`, then relevant `get_observations`.
- Verify retrieved history against current files.
- Native Claude and Codex hooks capture new work; other agents may read memory through MCP.

## Office 365
- For Outlook mail, calendar, Teams, or SharePoint: use Office 365 MCP tools; surface the auth URL if required and wait for confirmation.
