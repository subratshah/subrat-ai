---
name: plan-execution
description: Turn requirements and designs into durable execution context for future sessions.
---

# Execution context

Build one durable execution plan from a PRD, HLD, Figma design, or any combination.

## Workflow

1. Collect the feature name and at least one source. Ask before omitting a source the user explicitly supplied.
2. Fetch available sources concurrently. If Confluence or Figma access is unavailable, request an export, screenshot, or pasted content. Never infer missing requirements.
3. Extract problem, scope, platform, target, dependencies, components, phases, architecture decisions, risks, assumptions, open questions, screens, and design patterns.
4. Inspect the codebase for each component and mark it implemented, partial, or missing with evidence.
5. Derive a rough phase estimate from component count and documented complexity; label it as an estimate.
6. Present the proposed plan and any sparse or uncertain sections.
7. Write the execution plan as an `md-artifact` **Plan** (`.agents/MM-DD_<initiative>/MM-DD_plan_execution-plan.md`); show phases, dependencies, risks, assumptions, and shipped-vs-plan for review. Follow `../md-artifact/references/invoke-from-other-skills.md`.
8. After approval, update the durable execution record in the same Markdown plan. A self-contained HTML digest remains an optional user-facing surface only, via `../html-artifact`.

## Output

Include Context, Scope, Phase Breakdown, Components to Build, Risk Assessment, Assumptions, Shipped-vs-Plan, and source references with a last-updated date.

## Rules

- At least one requirements or design source is required.
- Cite source evidence for decisions.
- Separate confirmed facts from estimates.
- If writing is unavailable, return the complete plan in chat and do not claim it was saved.
