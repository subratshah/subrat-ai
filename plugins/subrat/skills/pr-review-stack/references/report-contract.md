# Stack report contract

## Paths
Use one run-scoped directory and immutable task reports:

```text
.agents/MM-DD_<initiative>-stack/MM-DD_plan_<slug>.md
.agents/MM-DD_<initiative>-stack/MM-DD_review_pr-<number>.md
```

A retry writes an attempt-scoped report path and preserves prior evidence.

## Concise manifest

```markdown
# <initiative> PR stack review

## Run configuration
## Stack overview and approved split
## Repository access strategy
## Stack snapshots
## Task status
## Reports
## CI failure ownership
## Failures and retries
## Handoff
```

## Task rows
For every active or dormant task record task ID, PR, parent, base/head SHA, primary/secondary lanes, wave, CI owner/inheritance, state, session ID, lease, attempt count, report path, blocker, and next action. Keep the overview/split evidence-derived and mark excluded PRs deferred.

## Final stack report
Summarize each per-PR quality gate and candidate count, unique CI ownership, metadata-only inheritance, incomplete coverage, cumulative attribution, limitations, and the next user selection. Maintain per-PR inline candidate groups for the stack coordinator's selection flow; never include one PR's candidates in another PR's delegated brief.
