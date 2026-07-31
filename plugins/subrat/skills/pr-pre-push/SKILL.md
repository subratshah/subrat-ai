---
name: pr-pre-push
description: Summarize commits, checks, and risks before an explicitly approved push.
---

# Pre-push gate

## Workflow

1. Resolve the base from the user request, Graphite parent, remote default branch, or `main`.
2. Inspect commits not on the remote, diff statistics, changed files, line totals, current checks, and branch-size warnings.
3. Present one concise summary with source branch, destination, commits, files, insertions, deletions, checks, and risks.
4. Apply `../../references/push-gate.md`: offer approve push, show the full diff, or cancel.
5. If the user requests the diff, show it and repeat the same gate.
6. Return approval status to the calling workflow. Do not perform the push itself.

## Fallback

If Git or remote information is unavailable, stop the gate and name the missing evidence. Never approve a push with an unknown destination or diff.

## Rules

- Approval applies only to the exact summary shown.
- Any change to destination, commits, or diff requires a fresh gate.
- Silence or an ambiguous response is not approval.
