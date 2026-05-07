---
description: Show diff stats for the current branch vs base — files changed, lines added/removed, breakdown by Android module. Flags if the branch is too large to review cleanly.
argument-hint: "[base-branch]"
allowed-tools: [Bash]
---

- Current branch: !`git branch --show-current`
- Diff stat: !`git diff --stat $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`
- Line count: !`git diff --shortstat $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`

Use the branch-size agent to show branch diff stats.

## Output

```
Branch: feature/my-feature vs main

Total: 8 files changed, +210 -45 lines

By module:
  module-a     5 files
  module-b     3 files

✅ Good size for review
```

## Flags raised
- `> 500 lines changed` → ⚠ suggest stacked PRs
- `> 20 files changed` → ⚠ review PR scope

## Notes
- Auto-detects base from Graphite stack (`gt log`) first, falls back to `origin/HEAD`, then `main`
- Skips "By module" section for non-Android or non-Gradle changes

Input: $ARGUMENTS
