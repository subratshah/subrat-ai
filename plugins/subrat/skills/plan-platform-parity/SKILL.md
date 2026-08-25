---
name: plan-platform-parity
description: Compare platform implementations, designs, and requirements to identify parity gaps.
---

# Parity review

Compare an existing Android implementation with iOS behavior, legacy Android, Figma, and requirements.

## Workflow

1. Resolve scope from the request, prior open-gap record, branch, or changed files. Read sources concurrently; request missing paths or allow an explicit skip.
2. If Confluence or Figma is unavailable, request exported content and return clearly labeled partial coverage.
3. Verify each candidate gap against source and target evidence; drop already-correct or irrelevant differences. Present element, values, source of truth, evidence, and severity.
4. Create a digest with comparison tables/cards, source evidence, severity, applied fixes, false alarms, and open gaps; review it with the user before approval.
5. Save only the approved durable cross-check state after review. Follow `../html-artifact/references/invoke-from-other-skills.md` for the HTML contract.
6. For requested fixes, handle one gap at a time: preview, approve, apply, verify, show diff, then separately approve one commit. Re-check mode verifies only prior open gaps.

## Source-of-truth order

- Figma: visual layout, spacing, colors, typography, and component variants.
- iOS: behavior and feature completeness.
- Confluence: business rules and acceptance criteria.
- Legacy Android: backward compatibility.

## Rules

- Never modify iOS or source documents.
- Never batch fixes or commits.
- Never commit without explicit per-fix approval.
- Never claim full parity when a required source was unavailable.
