---
name: plan-spec
description: Interview the user and write a decision-complete feature specification.
---

# Feature specification

Interview before writing or implementing.

## Workflow

1. Establish the problem, audience, and testable success criteria.
2. Resolve scope, edge cases, error states, parity, design references, tickets, dependencies, performance, accessibility, and explicit exclusions.
3. Continue asking focused questions until material decisions are settled; never invent requirements.
4. Create a self-contained digest with Problem, Success Criteria, Scope, Technical Approach, Edge Cases, Open Questions, Jira, and Figma references; present it for review.
5. After approval, persist the approved specification as an `md-artifact` **Analysis** (`.agents/MM-DD_<initiative>/MM-DD_analysis_spec-<feature>.md`) and keep the digest as the user-facing artifact. Follow `../md-artifact/references/invoke-from-other-skills.md`.
7. Report the path and recommend implementing from the reviewed specification in a fresh context.

## Fallback

If project files cannot be read or written, complete the interview and return the full specification in chat with the intended path. Do not claim it was saved.

## Rules

- Never begin implementation.
- Never mark the specification approved before the user reviews the digest.
- Preserve unresolved questions explicitly.
