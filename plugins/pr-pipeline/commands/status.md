---
description: Show a full health snapshot of the current Graphite PR stack — CI status, review state, merge conflicts, and action items for every branch. Read-only.
argument-hint: "[branch]"
allowed-tools: [Bash]
---

- Current branch: !`git branch --show-current`
- Graphite stack: !`gt log --oneline 2>/dev/null || echo "Graphite not available"`

Use the status agent to show the full stack health.

## Output

```
  Branch                    PR      CI          Reviews           Mergeable
  ──────────────────────────────────────────────────────────────────────────
  feature/feature-a        #42     ✓ passing   ✓ approved        ✓ clean
  feature/feature-b        #43     ✗ failing   ⏳ pending (2)    ✓ clean
  feature/feature-c        #44     ◌ running   — none            ✗ conflict
```

Followed by an action list for branches needing attention.

## Notes
- Read-only — never pushes, rebases, or modifies anything
- Falls back to `gh pr list` if Graphite (`gt`) is not installed
- Shows branches with no PR yet (labeled `— no PR`)

Input: $ARGUMENTS
