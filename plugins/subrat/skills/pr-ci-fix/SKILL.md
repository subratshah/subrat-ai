---
name: pr-ci-fix
description: Diagnose pull-request CI failures and apply selected local fixes after approval.
---

# Pull-request CI fix

Diagnose failed checks, isolate the work, and apply only approved local fixes.

## Workflow

1. Resolve the pull request from the request or current branch and fetch current check status.
2. Maintain a visible plan covering status retrieval, failure classification, each fix category, and local verification.
3. Distinguish GitHub-hosted checks from external pipeline checks. Fetch logs from the system that owns each failure.
4. If an external pipeline diagnostic capability is unavailable, identify the affected checks and continue only with independently accessible failures; never guess external logs.
5. Categorize root causes: compilation, formatting, API compatibility, tests, quality gates, or downstream/meta checks.
6. Before editing, follow the single-branch flow in `../../references/worktree-flow.md`. If isolation is unavailable, stop and ask before changing the main worktree.
7. Present the proposed fixes and obtain explicit approval.
8. Apply fixes, then run `pr-ci-check` and a focused compilation check.
9. Keep the isolated worktree for inspection and report its path.
10. Summarize failed checks, root cause, changes, and verification. Do not commit or push.

## Rules

- Read every affected file before editing.
- Fix root causes before downstream failures.
- Check whether the failure also exists on the base branch.
- Never fabricate unavailable logs or validation.
- Any later push follows `../../references/push-gate.md` and requires separate approval.
