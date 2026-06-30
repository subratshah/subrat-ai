---
name: pr-status
description: >
  Show full Graphite stack health — branch shape, PR status, CI pass/fail, review state,
  and merge conflicts for every branch in the stack. Use when the user asks "how's my PR",
  "what's my stack status", "is CI passing", "any review comments on my PR", "are my PRs
  merged", "check my stack", "status of my PRs", "what branches do I have open", or
  "is anything blocking my merge". Read-only — never modifies anything.
allowed-tools: [Bash]
argument-hint: "[branch]"
---

- Current branch: !`git branch --show-current`
- Graphite stack: !`gt log --oneline 2>/dev/null || echo "Graphite not available"`

# Stack Status

Show a full health snapshot of the current Graphite PR stack — branch shape, CI status, review state, and merge conflicts for every branch.

## Steps

### 1. Get stack shape

```bash
gt log --oneline 2>/dev/null
```

If `gt` is not available or returns nothing, fall back to listing open PRs from the current repo grouped by base branch:
```bash
gh pr list --limit 20 --json number,headRefName,baseRefName,title,state \
  --jq '.[] | "\(.number)\t\(.headRefName)\t->\t\(.baseRefName)\t\(.title)"'
```

Extract the ordered list of branches in the stack (bottom to top). If a specific branch was passed via `$ARGUMENTS`, find the stack containing that branch.

### 2. Fetch PR details for each branch in parallel

For each branch in the stack, run simultaneously:

```bash
gh pr view <branch> \
  --json number,title,state,reviewDecision,statusCheckRollup,mergeable,headRefName,baseRefName \
  --jq '{
    number: .number,
    title: .title,
    state: .state,
    review: .reviewDecision,
    ci: (.statusCheckRollup | if . == null then "no-ci" elif (. | map(select(.conclusion == "FAILURE")) | length) > 0 then "FAILING" elif (. | map(select(.status == "IN_PROGRESS")) | length) > 0 then "running" else "passing" end),
    mergeable: .mergeable,
    base: .baseRefName
  }' 2>/dev/null
```

If a branch has no PR, record it as `— (no PR)`.

### 3. Format output table

Present as:

```
Stack (bottom → top):

  Branch                               PR      CI          Reviews           Mergeable
  ──────────────────────────────────────────────────────────────────────────────────────
  feature/branch-c  #1119   ✓ passing   ✓ approved        ✓ clean
  feature/branch-d      #1124   ✗ failing   ⏳ pending (2)    ✓ clean
  feature/branch-e        #1125   ◌ running   — none            ✗ conflict
```

Symbols:
- CI: `✓ passing` / `✗ failing` / `◌ running` / `— no-ci`
- Reviews: `✓ approved` / `✗ changes requested` / `⏳ pending (N)` / `— none`
- Mergeable: `✓ clean` / `✗ conflict` / `? unknown`

Truncate long branch names to 40 chars with `…` suffix.

### 4. Print action summary

After the table, print a short action list for any branch needing attention:

```
Action needed:
  #1124  Fix CI failure before merge
  #1125  Resolve merge conflict (likely needs gt stack restack)
```

If all branches are green: `✓ Stack looks healthy — ready to merge bottom-up`

## Important

- Always read-only — never push, rebase, or modify anything
- Degrade gracefully if `gt` is not installed — use `gh pr list` fallback
- If a branch has no PR yet, still show it in the stack with `— (no PR)`

Input: $ARGUMENTS

---

## Rules

- Never report PR or Jira status from memory — always fetch live data.
- If a PR URL is stale or not found, say so rather than guessing.
- Report all open PRs found; do not filter unless the user specifies criteria.
