---
name: plan-execution
description: >
  Parse Confluence PRD, HLD, and/or Figma URLs into a structured execution-plan.md that
  gives future agents and sessions full project context without re-reading source documents.
  Use when the user says "parse this PRD", "generate an execution plan", "read the PRD and
  plan the work", "create execution context from these docs", "set up project context", or
  shares Confluence/Figma links before starting implementation. Also trigger when
  execution-plan.md is missing and the user is about to start coding from requirements.
  Use when a PRD or spec already exists and you need to turn it into an execution plan.
  If no spec exists yet, use /subrat:plan-spec first.
allowed-tools: [Bash, Read, Write, AskUserQuestion, mcp__plugin_atlassian_atlassian__getConfluencePage, mcp__plugin_figma_figma__get_metadata, mcp__plugin_figma_figma__get_design_context]
argument-hint: "[prd-url] [hld-url] [figma-url]"
---

## Goal

Read Confluence PRD, Confluence HLD, and/or Figma design files, cross-reference them with the existing codebase, and write a single `execution-plan.md` to `.claude/agent-memory/` so future sessions have full project context without re-reading source documents.

---

## Step 0 — Collect inputs

Check if the user passed URLs as arguments. For any URL not provided, ask using
`AskUserQuestion`:

```
Questions:
  - "Confluence PRD URL?" (paste or type "skip")
  - "Confluence HLD URL?" (paste or type "skip")
  - "Figma URL?" (paste or type "skip")
  - "What is the feature/project name?" (used as file header)
```

At least one of PRD, HLD, or Figma must be provided — if all are skipped, stop and
tell the user this skill needs at least one source.

**URL parsing:**

Confluence full URL:
```
https://*.atlassian.net/wiki/spaces/SPACE/pages/123456789/Page-Title
→ pageId = "123456789"
```
Confluence tiny link:
```
https://*.atlassian.net/wiki/x/AbCd
→ pageId = "AbCd"
```
Figma design URL:
```
https://figma.com/design/ABC123/FileName?node-id=1-2
→ fileKey = "ABC123", nodeId = "1:2"  (replace - with : in node-id)
```

Extract `cloudId` from the Atlassian hostname (e.g. `your-org.atlassian.net`).

---

## Step 1 — Fetch all sources in parallel

Fire all available fetches in a single message turn:

```
# If PRD URL provided:
mcp__plugin_atlassian_atlassian__getConfluencePage(
  cloudId="<extracted>",
  pageId="<extracted>",
  contentFormat="markdown"
)

# If HLD URL provided:
mcp__plugin_atlassian_atlassian__getConfluencePage(
  cloudId="<extracted>",
  pageId="<extracted>",
  contentFormat="markdown"
)

# If Figma URL provided:
mcp__plugin_figma_figma__get_metadata(
  fileKey="<extracted>",
  nodeId="<extracted>"
)
```

---

## Step 2 — Extract structured data

**From PRD extract:**
- Feature name and problem statement (1–2 sentences)
- Scope — In: what will be built; Out: what will not
- Target date / timeline constraints
- Platform (Android / iOS / both / backend)
- Dependencies on other teams or services

**From HLD extract:**
- Component list: every distinct UI component, service, or module mentioned
- Milestone / phase breakdown (Phase 1: X, Phase 2: Y, …)
- Architecture decisions (patterns, libraries, key files)
- Technical risks and open questions
- Assumptions the HLD makes

**From Figma extract:**
- Top-level frame / screen names
- All component node names (ignore generic groups like "Frame", "Group")
- Unique UI patterns (bottom sheets, cards, overlays, etc.)

---

## Step 3 — Scan existing codebase

Build a set of keywords from component names found in Step 2. Run these searches in
parallel:

```bash
# Find files matching component keywords (repeat per keyword)
git ls-files | grep -i "<keyword>"

# Broad sweep of feature directory
find . -name "*.kt" -path "*/feature/*" | sort | head -50
find . -name "*.kt" -path "*/compose/*" | sort | head -30
```

For each component from Step 2, mark:
- **Yes** — file found that clearly implements it
- **Partial** — related file found but incomplete
- **No** — nothing found

---

## Step 4 — Write `execution-plan.md`

```bash
mkdir -p .claude/agent-memory
```

Path: `.claude/agent-memory/execution-plan.md`

Derive rough week estimates: count components per phase, assume 1–3 days per component
depending on complexity signals from HLD (new patterns = 3 days, ports of existing = 1 day).

```markdown
# [Feature Name] — Execution Plan

## Context
[2–3 sentence summary of what's being built, for whom, and why — from PRD + HLD]

**Platform:** [Android / iOS / both]
**Target:** [date from PRD/HLD or TBD]

---

## Scope
**In:**
- [bullet from PRD in-scope list]

**Out:**
- [bullet from PRD out-of-scope list]

---

## Phase Breakdown

| Phase | Focus | Components | Est. Weeks | Notes |
|-------|-------|-----------|------------|-------|
| Phase 1 | [from HLD] | [N] | [derived] | [any HLD notes] |
| Phase 2 | [from HLD] | [N] | [derived] | — |

**Total estimate:** ~[sum] weeks with [N] engineers

---

## Components to Build

| Component | Source | Exists in codebase? | Phase | Notes |
|-----------|--------|---------------------|-------|-------|
| ComponentName | Figma | No | 1 | — |
| ServiceName | HLD | Partial | 2 | Existing: `path/to/file.kt` |

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| [from HLD open questions] | Medium | High | [from HLD or TBD] |

---

## Assumptions

| # | Assumption | Owner |
|---|-----------|-------|
[From HLD or leave empty]

---

## What's Been Shipped vs. Plan

| Area | Plan | Actual |
|------|------|--------|
| [Phase 1 components] | Planned | ⬜ Not started |

_(Update this table as work progresses)_

---

## References
- PRD: [URL or "not provided"]
- HLD: [URL or "not provided"]
- Figma: [URL or "not provided"]

_Last updated: [YYYY-MM-DD]_
_Source: plan-execution skill_
```

---

## Step 5 — Confirm to the user

```
✅ Created .claude/agent-memory/execution-plan.md
   • N components tracked across M phases
   • Rough estimate: ~X weeks

Next steps:
  • Fill in team size and refine week estimates
  • Update "What's Been Shipped" table as work progresses
```

If any source (PRD/HLD/Figma) was skipped, note which sections are sparse and what
the user should fill in manually.

---

## Rules

- Never write `execution-plan.md` until all requested sources have been fetched successfully.
- Ask before skipping a source the user explicitly provided a URL for.
- Do not infer requirements beyond what the source documents state — surface gaps to the user.
- Do not overwrite an existing `execution-plan.md` without telling the user.
