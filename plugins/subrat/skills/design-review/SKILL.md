---
name: design-review
description: Review a design frame, screenshot, or UI description with the design specialist.
---

# Design review

Review rendered UI or a design reference for design-system compliance, hierarchy, accessibility, and specification parity.

## Workflow

1. Accept a Figma link, screenshot path, or UI description. Ask for one if none is supplied.
2. When Figma access is available, load the referenced frame and relevant tokens. If it is unavailable, say so and continue from the screenshot or description rather than guessing.
3. When agent delegation is available, send an `AgentRequest v1` to
   `design-staff:design-review` and use its `artifacts.design-review-report`.
4. When delegation is unavailable, load `../../agents/design-staff.md` and apply that profile's
   `design-review` rubric directly in the current context. State that direct-profile fallback was
   used; do not claim that `design-staff` ran.
5. Return findings in this order: Summary, Strengths, Critical Issues, Recommendations, Questions.

## Rules

- Do not treat a source-code diff as sufficient visual evidence.
- Keep this workflow separate from pull-request code review.
- Remain read-only unless the user separately asks to implement approved design changes.
