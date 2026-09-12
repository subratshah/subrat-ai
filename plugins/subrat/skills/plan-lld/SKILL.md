---
name: plan-lld
description: Resolve requirement gaps and produce a low-level design before implementation.
---

# Low-level design

Turn existing requirements into a precise, implementation-ready design.

## Inputs and fallback

Accept a Jira ticket, requirements file, or user-supplied requirements. Load relevant project guidance and configuration first. If Jira, Confluence, or Figma access is unavailable, ask for exported or pasted source material and label missing evidence. If the codebase cannot be inspected, stop before claiming exact paths.

## Workflow

1. Restate functional and non-functional requirements and resolve ambiguity with the user.
2. Confirm the interpretation before analyzing implementation.
3. Inspect the codebase, using parallel read-only delegation where available, and map each requirement to exact existing files, classes, methods, tests, and gaps.
4. Produce a current-state table: requirement, implemented/partial/missing, evidence, gap, affected files, and size.
5. Produce a dependency-ordered change list with change type, exact path, module, intent, dependencies, and blast radius.
6. Write the LLD as an `md-artifact` **Plan** (`.agents/MM-DD_<initiative>/MM-DD_plan_lld-<feature>.md`) with Overview, Scope, Architecture Impact, Module Changes, Detailed Component Design, Data Flow, Dependency Injection, API Compatibility, Test Plan, Rollout, Open Questions, and Effort Summary. Follow `../md-artifact/references/invoke-from-other-skills.md`.
7. Present the document and resolve remaining decisions; after approval, persist the durable state in the same Markdown plan. An HTML digest remains an optional user-facing review surface only, via `../html-artifact`.

## Quality bar

- Use exact evidence; do not invent paths or signatures.
- Follow project conventions discovered from source and guidance.
- Flag compatibility and consumer risk.
- Size each change honestly and identify assumptions.
- Do not implement code as part of this skill.
