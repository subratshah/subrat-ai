---
name: md-artifact
description: Use when saving a plan, spec, analysis, or review as a Markdown file in .agents, or when any skill produces durable Markdown output.
---

# Markdown artifacts

One skill, one entry point for every durable Markdown file. Read
[`../../../references/agent-artifacts.md`](../../../references/agent-artifacts.md) as the single source of
truth for templates, naming, and locations — this skill routes to it, it does not duplicate the format.

Pick exactly one kind, then follow only that kind's template:

- **Plan** — active/blocked/complete work with Context, Work, and Handoff. Use for execution plans,
  LLDs, ticket breakdowns, and live task plans.
- **Analysis** — a supporting agent document ending in a recommendation. Use for specs, parity
  comparisons, and any "investigate then recommend" output.
- **Review** — reusable findings about a fixed subject (diff, plan, PR, design, test result). Define
  its template before first use; do not invent a second plan or analysis format.

## Shared artifact contract

- **Single source of truth** — the templates, field names, `State:` enum, and the
  decision/task-keep rule live in `agent-artifacts.md`. Do not copy them here or invent a variant.
  When that reference and this skill disagree, the reference wins.
- **Location and naming** — write one file at `.agents/MM-DD_<initiative>/MM-DD_<type>_<slug>.md`.
  Lowercase kebab-case initiative; directories use `MM-DD_<initiative>`, files use
  `MM-DD_<type>_<slug>.md`. Resolve one exact normalized initiative slug to its existing directory
  automatically; for similar names (one contains the other, or they share two whole
  hyphen-separated tokens) present candidates and require a choice before reuse — never merge
  initiatives.
- **Type token** — `type` is one of `plan`, `analysis`, `review`, or a concise descriptive token for
  other durable Markdown; `slug` is the normalized initiative slug.
- **Qualities** — concise, evidence-based, free of credentials. Keep decisions and tasks in the plan;
  do not create separate decision or task documents.
- **Safety** — never commit, publish, or upload an artifact without approval. If writing is
  unavailable, return the content in chat and do not claim it was saved.

## Kind templates

Templates are verbatim in `agent-artifacts.md`. The shape below is for orientation only — always
open the reference and match its exact field names:

| Kind | Headings | Ends with |
|---|---|---|
| Plan | `# <task>`, `State:`, `## Context`, `## Work`, `## Handoff` | `#### Next action:` |
| Analysis | `# <topic>`, `State:`, `## Context`, `## Analysis`, `## Handoff` | `#### Next action:` + a recommendation |
| Review | define a template before first use | findings about a fixed subject |

## Completion

Before handoff, confirm the written file matches the reference template field-for-field, uses the
correct dated directory and file names, and records `State:` matching reality
(`complete` only when validation is recorded and next action is `None`).

## Render target

Other skills produce their durable Markdown through this one. Follow
[`references/invoke-from-other-skills.md`](references/invoke-from-other-skills.md) when your skill
emits a plan, spec, analysis, or review rather than re-deriving the format itself.