---
name: design-review
description: Review a design frame, screenshot, or UI description for visual quality and compliance.
---

# Design review

Review rendered UI or a design reference for design-system compliance, hierarchy, accessibility, and specification parity.

## Workflow

1. Accept a Figma link, screenshot path, or UI description. Ask for one if none is supplied.
2. When Figma access is available, load the referenced frame and relevant tokens. If it is unavailable, say so and continue from the screenshot or description rather than guessing.
3. Apply the review dimensions below to the available visual evidence; do not invent unavailable tokens or design intent.
4. Return findings in this order: Summary, Strengths, Critical Issues, Recommendations, Questions.
   For a non-trivial review, present that draft as a self-contained `html-artifact` conversation
   document before any requested implementation; keep the review read-only.

## Review dimensions

Evaluate relevant evidence for design-system and platform guidelines, hierarchy and layout, typography, contrast and theming, responsive states, interaction and motion, empty/loading/error states, accessibility, Figma/spec parity, and cross-platform appropriateness. Review rendered UI, not a source-code diff.

Use Figma or a screenshot as visual evidence. Classify severity as Critical for unusable UI or accessibility blockers, High for design-system violations, Medium for visual drift, Low for polish, and Suggestion for optional refinements.

## Rules

- Do not treat a source-code diff as sufficient visual evidence.
- Keep this workflow separate from pull-request code review.
- Remain read-only unless the user separately asks to implement approved design changes.
