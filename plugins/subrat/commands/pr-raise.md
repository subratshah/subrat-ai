---
description: Full PR pipeline — lint + tests + API dump + staff review, then Graphite PR with Jira links. Run this when you're ready to raise a PR.
argument-hint: "[base-branch]"
allowed-tools: [Bash, Read, Glob, Grep, Agent]
---

- Current branch: !`git branch --show-current`
- Commits vs origin: !`git log @{u}..HEAD --oneline 2>/dev/null || git log origin/HEAD..HEAD --oneline`
- Changed files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | head -30`

Use the pr-raise agent to run the full PR pipeline.

## Pipeline

1. **Detect context** — Graphite stack parent branch, changed Gradle modules, Jira ticket IDs from commit messages
2. **Parallel checks** — ktlintFormat + unit tests (changed modules only) + API dump + staff incremental review
3. **Confirm** — show structured summary table; wait for approval
4. **Pre-push** — run `/subrat:pr-pre-push`; only proceed on explicit "yes"
5. **Push** — via `gt submit` (Graphite); falls back to `gh pr create` only if Graphite unavailable
6. **Post-push** — adds reviewer, transitions Jira tickets to "In Review"

## Notes
- Run `/subrat:pr-review` first for a dedicated P0 gate before this pipeline
- Idempotent — safe to re-run on an existing PR
- If P0s found in staff review → pipeline stops; fix before proceeding

Input: $ARGUMENTS
