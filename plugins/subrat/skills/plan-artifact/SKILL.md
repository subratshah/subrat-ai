---
name: plan-artifact
description: Render competing plan options as an interactive browser annotation artifact.
---

# Interactive plan artifact

Use this only when a plan has multiple decisions that benefit from item-level feedback.

## Workflow

1. Create a short topic slug and choose the next unused index under `.claude/plan-artifacts/`.
2. Generate one self-contained HTML file with a short framing section, one card per option, a comparison table when useful, and comment controls for every distinct claim or decision.
3. Store comments locally in the page and provide one control that copies structured feedback as JSON.
4. Tell the user to paste the copied feedback into chat. Do not claim to have read feedback until it is pasted.
5. Open the artifact when local browser launching is available; otherwise report the exact path.
6. On pasted feedback, revise the affected sections. For material revisions, write the next indexed artifact rather than overwriting history.

## Artifact requirements

- Inline all styles and behavior; no external requests or build step.
- Use a readable dark theme, stable annotation identifiers, visible comment count, and a fixed feedback-copy control.
- Persist annotations across reloads in local browser storage.
- Escape dynamic content and never execute plan text as markup or script.

## Fallback

If file writing or browser access is unavailable, render the option comparison in chat and collect feedback there. Do not claim an artifact exists.

## Rules

- Write only under `.claude/plan-artifacts/`.
- Never overwrite an earlier artifact.
- Use paste-back feedback only; no file polling or write-back claims.
