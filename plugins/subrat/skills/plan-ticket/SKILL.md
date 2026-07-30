---
name: plan-ticket
description: Break a parent Jira work item into independently reviewable, company-convention child stories with codebase evidence, acceptance criteria, points, labels, and Defined transition after approval.
---

# Ticket breakdown

Create a verified, sized story split from a Jira parent and its requirements.

## Workflow

1. Resolve the parent, project configuration, assignee, labels, and epic. Fetch parent, linked requirements, references, and relevant iOS `DTSCLENG-*` tickets concurrently; present relevant matches as implementation references.
2. If Jira or Confluence is unavailable, request exports and return a draft only. Inspect the codebase; classify each requirement implemented, partial, or missing with exact evidence.
3. Group missing work into two to four independent stories, normally with source and tests; target ~500–700 changed lines, minimize dependencies, and show remaining dependencies.
4. Draft `[AND] <verb phrase>` summaries (optionally `(src)` or `+ tests`), `Context` and `Deliverables` only, five to ten acceptance-criteria bullets, points, labels, and estimate. Show the full table and wait for approval.
5. Create approved stories sequentially; assign, set configured points/labels, attach to parent, and move to Defined with non-empty ADF acceptance criteria in transition fields. Verify each write; report partial completion and stop on failure.
6. Report ticket, status, points, assignee, references, and excluded work.

## Company field rules

- Descriptions contain `Context` and `Deliverables` only; acceptance criteria stay in the Jira acceptance-criteria field.
- The Defined transition requires non-empty ADF acceptance criteria in its transition fields. Resolve field and transition identifiers from project metadata where available; use the configured company defaults only when metadata is unavailable.
- Story points, labels, assignee, and parent use the project's configured fields; preserve configured company labels rather than replacing them with generic labels.

## Rules

- No Jira write occurs without a full preview and explicit approval.
- Never guess acceptance criteria or points.
- Never silently retry a create operation that may already have succeeded.
