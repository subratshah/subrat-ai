---
name: pr-ci-check
description: Run read-only Android CI checks against the changed Gradle modules.
---

# Pull-request CI check

Mirror the Android CI verification tasks without modifying the working tree.

## Workflow

1. Resolve changed Gradle modules using the shared module-detection reference and project configuration.
2. Verify formatting, Android lint, unit tests, and public API compatibility for those modules.
3. Run independent checks concurrently when supported and keep progress visible; otherwise report milestones as checks complete.
4. Stop on failure and report the failing task, module, and actionable output.
5. Return a table of checks, modules, results, test counts, and required-but-not-applied changes.

## Read-only contract

- Never run formatting or API-generation tasks that rewrite files.
- Never stage, commit, amend, or push.
- Report when formatting or API dumps must be regenerated so a calling workflow can request approval.

## Fallback

If Git, Gradle, or local execution is unavailable, report which capability is missing and which checks remain unverified. Never report a pass from cached or assumed results.
