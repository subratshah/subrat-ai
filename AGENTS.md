# Subrat AI project guidance

## Scope

This file adds repository-specific guidance to the user-level agent guidance.
It overrides user-level guidance only where stated explicitly and does not
restate the shared operating model.

## Host-neutral project state

- `plugins/subrat/skills/` remain canonical plugin content; `.agents/skills` is only for project-installed shared skills.

## Commit message conventions

- Scope by either (a) the specific skill, command, or reference directory touched, matching its name (for example, `pr-review`, `fleet`, `plan-in-html`, or `worktree-pool`), or (b) a short thematic word when the change is cross-cutting but still has one coherent theme, even without a matching directory (for example, `catalog`, `discovery`, `mcp`, `audit`). Never use the generic plugin name `subrat`, since every commit in this repository lives under `plugins/subrat/`.
- Drop the scope entirely (`type: description`, without parentheses) only when the change has no single coherent theme — genuinely cross-cutting across three or more unrelated categories.
- `feat` adds or changes user-visible or agent-visible behavior. `refactor` is internal restructuring with no externally visible behavior change.
- Check `git log --format=%s -20` for precedent before choosing a scope when unsure.
- Version incrementally for each release, defaulting to the next patch version unless the user explicitly requests a minor or major bump.
- For how to group changes into commits, see the `commit-strategy` skill (invoke it right before staging).

## Network write guard

`plugins/subrat/hooks/` installs a `PreToolUse` guard that denies outbound
network writes before they run: `git push`, `gt submit`, mutating `gh`/`curl`/
`wget` calls, package publishes, `docker push`, remote `scp`/`rsync`/`s3`/`gsutil`
copies, session uploads, and MCP tools whose name reads as a write verb
(including gateway `execute_tool` calls, which are unwrapped so the inner tool
name is judged).

Local work is untouched — `git commit`, `fetch`, `pull`, read-only `gh`/`curl`,
builds and tests all pass through.

After a write is blocked, the operator can reply with exactly `yes` to approve
one identical retry in that session; the approval is consumed immediately. For
a broader grant, the operator can type `!allow-writes:<scope>` to allow that
scope for 30 minutes, or export `SUBRAT_ALLOW_NETWORK_WRITES=1` before starting
the CLI. A denial names the blocked scope.

Agents cannot self-authorise. Do not write the consent file, do not emit the
directive on the user's behalf, and do not attempt an inline
`SUBRAT_ALLOW_NETWORK_WRITES=1 git push` — that is detected and blocked
explicitly. When blocked, report the denial and ask the operator.
Ask the user rather than trying to bypass the guard.

Verified blocking on Claude Code and Copilot CLI. On Codex the hook must be
approved once in an interactive session before it takes effect, because Codex
trusts hook commands by hash and skips untrusted ones silently.

## Graphify

Graphify is disabled for this repository. Use normal search and read tools
(`grep`, `glob`, file reads) for codebase questions, and do not run `graphify
update .` after editing source files.

`graphify-out/` is stale local output only; it is gitignored and carries a
`.graphify-disabled` marker. Use Graphify here only when the user asks for it
explicitly.
