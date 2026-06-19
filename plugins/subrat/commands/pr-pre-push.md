---
description: Show a pre-push summary — commits to be pushed, diff stat, PR size, and changed files — before any gt submit or git push. Run this as a gate before pushing in any PR workflow.
argument-hint: "[base-branch]"
allowed-tools: [Bash]
---

- Commits to push: !`git log @{u}..HEAD --oneline 2>/dev/null || git log origin/HEAD..HEAD --oneline`
- Diff stat: !`git diff @{u}...HEAD --stat 2>/dev/null || git diff origin/HEAD...HEAD --stat`
- Line count: !`git diff @{u}...HEAD --shortstat 2>/dev/null || git diff origin/HEAD...HEAD --shortstat`

Show a pre-push summary before any push operation.

## What to show

Run these in parallel, then present a single formatted summary:

```bash
# Commits not yet on remote
git log @{u}..HEAD --oneline 2>/dev/null || git log origin/HEAD..HEAD --oneline

# Diff stat vs base
gt log --oneline 2>/dev/null  # detect Graphite parent
git diff <base>...HEAD --stat

# Total lines added/removed
git diff <base>...HEAD --shortstat
```

## Output format

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Pre-Push Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Commits to push (2):
  a3fd6f2  Address PR comments
  8cd3a10  PROJ-123: Fix apiCheck

Diff vs main:
  module/src/.../FeatureViewModel.kt   | +89  -36
  module/src/.../FeatureScreen.kt      |  +6   -3

Total: 2 files changed, +95 -39 lines  ✅ (within review size)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Then ask:
> Ready to push? (yes / no / show full diff)

- **yes** → `gt submit --no-edit`
- **no** → stop
- **show full diff** → `git diff <base>...HEAD`, then ask again

## Notes
- Always run before any `gt submit` or `git push`
- Base detection: Graphite parent → `origin/HEAD` → `main`
- Never push without explicit "yes"

Input: $ARGUMENTS
