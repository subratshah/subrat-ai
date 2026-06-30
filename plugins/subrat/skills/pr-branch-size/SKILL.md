---
name: pr-branch-size
description: >
  Show diff stats for the current branch — files changed, lines added/removed, per-module
  breakdown — and flag if it's too large to review cleanly. Trigger when the user asks
  "how big is my branch", "is my PR too large", "should I split this PR", "check my diff
  size", "how many files changed", "is this too much for one PR", or before raising a PR
  as a size gate. Also trigger automatically as part of any pre-PR workflow when the user
  hasn't explicitly checked branch size yet.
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

Detect changed Gradle modules per `references/gradle-modules.md`. Strip the Android root prefix (from `android_gradle_path` in `.claude/project-config.md`, default: repo root) from changed paths, then group by top-level module directory:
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

## Rules

- Read-only — never modify any files or branches.
- Do not suggest which commits to squash or drop unless the user explicitly asks.
- If the branch size is within acceptable limits, say so explicitly — do not inflate concerns.

Input: $ARGUMENTS
