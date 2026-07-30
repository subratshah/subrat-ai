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
4. Present the complete draft in the conversation for review.
5. Only after approval, write `.claude/specs/<feature-name>.md` with Problem, Success Criteria, Scope, Technical Approach, Edge Cases, Open Questions, Jira, and Figma references.
6. Report the path and recommend implementing from the reviewed specification in a fresh context.

## Fallback

If project files cannot be read or written, complete the interview and return the full specification in chat with the intended path. Do not claim it was saved.

## Rules

- Never begin implementation.
- Never write the file before the user reviews the draft.
- Preserve unresolved questions explicitly.
