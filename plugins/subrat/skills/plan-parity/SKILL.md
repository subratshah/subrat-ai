---
name: plan-parity
description: Compare platform implementations, designs, and requirements to identify parity gaps.
---

# Parity review

Compare an existing Android implementation with iOS behavior, legacy Android, Figma, and requirements.

## Workflow

1. Resolve scope from the request, prior open-gap record, branch, or changed files. Read sources concurrently; request missing paths or allow an explicit skip.
2. If Confluence or Figma is unavailable, request exported content and return clearly labeled partial coverage.
3. Verify each candidate gap against source and target evidence; drop already-correct or irrelevant differences. Present element, values, source of truth, evidence, and severity.
4. Preview `.agents/agent-memory/cross-check/<scope>.md`; save the verified summary, applied fixes, false alarms, and open gaps only after approval.
5. Render that file to HTML by following `../plan-in-html/references/invoke-from-other-skills.md`, using the `parity` slug prefix. A validation failure blocks reporting the render as done.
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
