---
name: handoff
description: >
  Generate and save a typed handoff block — captures session approach, decisions, and next
  steps so the next agent or session picks up with full context and zero lost-in-translation.
  Use when finishing a session, before /compact, or to pass structured context to a sub-agent.
  Triggers: "save my context", "save session", "wrapping up", "end of session", "I'm done for now",
  "before I compact", "save progress", "hand off to next agent", "pass context", "create a handoff",
  "summarize what we did", "what did we do this session", "capture session context",
  "what was I working on", "catch me up", "what did the last session do",
  "show previous handoff", "what's the handoff from yesterday".
  At session start, if .claude/handoff.md exists, read it automatically for prior context.
version: 1.0.0
allowed-tools: [Bash, Read, Write, Glob]
category: session-management
tags: [handoff, session-context, progress-tracking, team-communication, context-preservation]
keywords: [session handoff, context transfer, progress capture, structured documentation]
workflow_stage: session-end
creates: [.claude/handoff.md, .claude/handoffs/archive]
archival: true
auto_triggers: [session end, compact, agent transition]
---

# handoff: Structured Session Handoff

Captures what was done, how, and why — typed and structured so the next session doesn't
have to reverse-engineer it from git. Mirrors the Endzone "structured handoffs" pattern
(#323 by Perumal Palani) for Claude Code sessions.

---

## Step 1 — Gather git state (all in parallel)

```bash
git branch --show-current
git log --oneline -6
git status --short
git diff --name-only HEAD 2>/dev/null || true
```

If any git command fails (not a git repo), set `branch: "(not a git repo)"` and skip git fields.

---

## Step 2 — Read previous handoff (if it exists)

Read `.claude/handoff.md`. If found, extract any `carry_forward` items still relevant to
the current session. If not found, `carry_forward` is empty.

---

## Step 3 — Read in-progress task files

```bash
ls .claude/tasks/*.md 2>/dev/null || true
```

For each task file found, read it and extract: task name, current status, last known state.
Skip silently if no task files exist.

---

## Step 4 — Synthesise from session context

Using all of the above plus the current conversation context, assemble:

- **session_focus**: One-line summary of what this session was about.
- **approach**: The strategy being taken — what pattern, what order, what constraint shaped it.
- **key_files**: Files created, modified, or heavily referenced (from git diff + context).
- **completed**: Things fully finished this session. Be specific, not vague.
- **in_progress**: What was actively being worked on when /handoff was invoked, and where it was left.
- **decisions**: Non-obvious choices made, with the reason. Skip defaults and obvious steps.
- **next_steps**: Priority-ordered actions the next session should take first. Must be actionable.
- **carry_forward**: Still-relevant items from the previous handoff. Drop anything resolved this session.

---

## Step 5 — Archive previous handoff (if it exists)

Before overwriting, archive the existing `.claude/handoff.md` so history is preserved but
never auto-loaded (zero token cost unless explicitly requested):

```bash
mkdir -p .claude/handoffs
if [ -f .claude/handoff.md ]; then
  desc=$(grep '^\*\*Focus:\*\*' .claude/handoff.md | sed 's/\*\*Focus:\*\* //' | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9]/-/g' | sed 's/-\+/-/g' | cut -c1-40 | sed 's/-$//')
  cp .claude/handoff.md ".claude/handoffs/$(date +%Y-%m-%dT%H-%M-%S)-${desc}.md"
fi
```

Archive files in `.claude/handoffs/` are **never read automatically** — only on explicit
request (e.g. "show me my handoff from last Tuesday"). Do NOT reference them in CLAUDE.md.

---

## Step 6 — Write .claude/handoff.md

Overwrite `.claude/handoff.md` with the following compact structure (overwrite always — this is live state, not a log):

```
# Handoff · <YYYY-MM-DD> · <branch>

**Focus:** <one-liner of what this session covered>
**Approach:** <strategy and key constraint in one sentence>
**Files:** `<file>`, `<file>`

**Done:** <comma-separated list of finished items>
**WIP:** <what was active> — left at: <exact stopping point>
**Blocker:** <blocker or —>

**Decisions:** <decision> → <why>; <decision> → <why>
**Next:** 1) <first action>  2) <second action>
**Carry:** <still-relevant prior context or —>
```

---

## Step 7 — Print confirmation

After writing, output this summary:

```
✓ Handoff saved → .claude/handoff.md
  Archived → .claude/handoffs/<timestamp>.md
  Branch:  <branch>
  Session: <session_focus>
  Next:    <next_steps[0].action>

── Setup (add to project CLAUDE.md once) ──────────────────────
## Handoff
- Before running /compact, run /handoff to save session context.
- At session start, if .claude/handoff.md exists, read it for prior context.
- To recall a past handoff: "show handoff from <date>" — reads .claude/handoffs/.
────────────────────────────────────────────────────────────────
```

---

## Rules

- **Always overwrite** `.claude/handoff.md` — it is live state, not a history log.
- **No sensitive data** — never write credentials, tokens, or internal-only URLs.
- **Decisions only if non-obvious** — skip things any engineer would do by default.
- **next_steps[0] must be actionable** — "continue work" is not a valid step.
- **carry_forward is curated** — only include items the next session actually needs. Empty is fine.
