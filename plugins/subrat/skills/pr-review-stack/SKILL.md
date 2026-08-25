---
name: pr-review-stack
description: Coordinate stacked, dependent, or chained pull-request reviews; review batches or waves; parent-base review requests; and multi-PR review planning. Use for two or more related PRs; route an ordinary one-PR review to pr-review.
---

# PR stack review

## Plan
1. Read `references/stack-contract.md` and resolve immutable topology, CI ownership, lanes, overlap, and repository access once.
2. Write the concise run state from `references/report-contract.md`.
3. Show the stack overview and proposed split. Do not start deep review until the user approves.

## Execute
1. Read `references/orchestration-contract.md`.
2. Spawn up to four approved, disjoint `RV-<pr>` tasks by default. Each invokes `../pr-review/SKILL.md` in delegated mode.
3. Keep dormant work in the run plan; update it after every terminal packet and recover interrupted sessions under the contract.
4. Run optional stack-tip integration only after incremental reports are terminal.

## Finish
Return per-PR quality gates, unique CI ownership, incomplete coverage, cumulative concerns, and candidate counts. For a stack run, `pr-review-stack` alone coordinates selection, preview, pending-review staging, and user communication. Any `pr-review` assistance stays delegated and read-only: it may not notify, select, call `ReportFindings`, or mutate GitHub.

## Rules
- Compare each PR with its immutable immediate parent, never trunk by default.
- Share stack facts, never earlier findings.
- Attribute inherited findings and CI failures once.
- Keep normal execution read-only and pending-review staging unsubmitted.
