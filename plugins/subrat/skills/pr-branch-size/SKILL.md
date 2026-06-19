---
name: pr-branch-size
description: >
  Show diff stats for current branch vs base — files changed, lines added/removed, by module.
  Flags if branch is too large to review cleanly.
allowed-tools: [Bash]
argument-hint: "[base-branch]"
---

- Current branch: !`git branch --show-current`
- Diff stat: !`git diff --stat $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`
- Line count: !`git diff --shortstat $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`

# Branch Size

Show a summary of how large the current branch is relative to its base, to help decide if it needs splitting before raising a PR.

## Steps

### 1. Determine base branch

If `$ARGUMENTS` is provided, use it as the base. Otherwise detect:

```bash
# Try Graphite first
gt log --oneline 2>/dev/null | tail -1

# Fall back to tracking branch default
git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null | sed 's@^refs/remotes/origin/@@'
```

Use `main` if both fail.

### 2. Collect stats in parallel

Run all three simultaneously:

**a) Overall diff stats:**
```bash
git diff <base>...HEAD --stat
```

**b) Line count totals:**
```bash
git diff <base>...HEAD --shortstat
```

**c) Files changed by module:**

Detect changed Gradle modules per `references/gradle-modules.md`. Strip the Android root prefix (from `android_gradle_path` in `references/project-config.md`, default: repo root) from changed paths, then group by top-level module directory:
```bash
git diff <base>...HEAD --name-only | grep -v '^\.' | sed "s|^<android-root>/||" | cut -d'/' -f1 | sort | uniq -c | sort -rn
```

### 3. Present results

Format as:

```
Branch: <current-branch> vs <base>

Total: <N> files changed, +<added> -<removed> lines

By module:
  module-a      12 files
  module-b       5 files
  module-c       2 files

Changed files:
  [output of git diff --stat, trimmed to 30 lines max]
```

If no Gradle modules detected, skip the "By module" section and just show the total + changed files list.

### 4. Flag if large

- If total lines changed > 500: print `⚠ Large branch (>500 lines) — consider splitting into stacked PRs`
- If files changed > 20: print `⚠ Many files (>20) — review PR scope`
- Otherwise: print `✓ Branch size looks reasonable`

Input: $ARGUMENTS
