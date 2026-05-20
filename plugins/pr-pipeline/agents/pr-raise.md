---
name: pr-raise
description: Full PR pipeline — lint + tests + API dump + staff review, then Graphite PR with Jira links.
model: sonnet
tools: Bash, Read, Glob, Grep, Agent, mcp__plugin_atlassian_atlassian__getJiraIssue, mcp__plugin_atlassian_atlassian__getTransitionsForJiraIssue, mcp__plugin_atlassian_atlassian__transitionJiraIssue
---

# Raise PR — Full Pipeline

## Steps

### 1. Detect context (parallel)

Run all three in parallel:

**a) Detect Graphite stack:**
```bash
gt log --short 2>/dev/null
```
Note the parent branch (branch below in the stack). If no stack, fall back to `$ARGUMENTS` or ask the user — never assume `main`.

**b) Detect changed modules dynamically:**
Find `settings.gradle.kts` by searching from the repo root, then parse it to build the path-to-module mapping. If parsing fails, report and stop — do not use any hardcoded fallback list.

Then determine which modules have changes relative to the base branch:
```bash
git diff --name-only $(git merge-base HEAD origin/${BASE_BRANCH})..HEAD
```
Map file paths to modules using the mapping above.

**c) Extract Jira ticket IDs:**
```bash
git log --format='%s' ${BASE_BRANCH}..HEAD | grep -oE '[A-Z]+-[0-9]+'
```

### 2. Verify + Staff-engineer Review (parallel)

Run both **in parallel**:

**a) Run `/ci-check`** with the changed modules from step 1b. This handles ktlintFormat, unit tests, and API dump — all scoped to changed modules. If any check fails, stop and report.

**b) Staff-engineer Review (incremental diff only):**
Launch `staff-engineer` agent with the **incremental diff** — only this branch's changes vs its parent (from step 1a), NOT the full diff from `main`.

**After both complete:**
- If `/ci-check` failed → stop and report. Do NOT proceed.
- If ktlint made changes → stage and amend last commit.
- If API dump changed `.api` files → stage and amend last commit.
- If staff-engineer review found P0s → stop and fix before proceeding.

### 3. Confirm with user before pushing

Show a structured summary:

| Item | Value |
|------|-------|
| Branch | `feature/my-feature` |
| Base | `main` (or parent branch) |
| Commits | 3 |
| Files changed | 12 (+340, -28) |
| Jira tickets | PROJ-123, PROJ-124 |
| Modules tested | `:module-a`, `:module-b` |
| ktlint | Pass (0 fixes) |
| Unit tests | Pass (45 tests) |
| API dump | No changes |
| Staff-engineer | 0 P0, 2 P1 |

Wait for explicit user approval.

### 4. Pre-push gate

Run the `pre-push-summary` skill to show a formatted summary of what will be pushed (commits, diff stat, total lines, PR size flag). Follow the skill's prompting behavior exactly:

- If user answers **"no"** → stop the pipeline here; do not push.
- If user answers **"show full diff"** → show `git diff <base>...HEAD` and re-ask.
- Only proceed to Step 5 if the user explicitly answers **"yes"**.

### 5. Push + Create PR via Graphite (with correct title and body)

Auto-generate the PR title and body **before** creating the PR so it's created with the right content from the start.

**Title:** `<TICKET-IDs>: <summary from commit messages>`

**Body:**
```markdown
## Summary
- [PROJ-XXX](https://your-org.atlassian.net/browse/PROJ-XXX): Description from commit
- [PROJ-YYY](https://your-org.atlassian.net/browse/PROJ-YYY): Description from commit

## Changes
<list of files changed, grouped by commit>

## Test plan
- [x] ktlint format — pass (0 fixes applied)
- [x] Unit tests — pass (modules: :module-a, :module-b — 45 tests)
- [x] API dump — no public API changes (or: updated module-name.api)

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

Use the base branch from step 1a. Run **PR creation and Jira transition in parallel**:

**a) Push + create PR:**
```bash
# Ensure local base branch exists
git fetch origin ${BASE_BRANCH}
git checkout -b ${BASE_BRANCH} origin/${BASE_BRANCH} 2>/dev/null || true
git checkout <current-branch>

# Track and submit via Graphite
gt track --parent ${BASE_BRANCH}
gt submit --title "<TICKET-IDs>: <summary>" --body "<body>"
```

If `gt track` fails, diagnose the issue first:
- If parent branch not tracked: track parent first, then retry
- If dirty working tree: stash, track, submit, pop
- Only fall back to `gh pr create` if Graphite itself is not available:
```bash
git push -u origin <current-branch>
gh pr create --base ${BASE_BRANCH} --title "<title>" --body "<body>"
```

**b) Add reviewer (optional):**
Read `github_reviewer` from `.claude/project-config.md`.
- If set → `gh pr edit <PR_NUMBER> --add-reviewer <github_reviewer>`
- If not set → ask: "Who should I add as reviewer? (GitHub username, or skip)"
  - If provided → add reviewer AND append `github_reviewer: <value>` to the `## Optional` section of `.claude/project-config.md`
  - If skipped → continue without a reviewer

**c) Transition Jira tickets to In Review:**
For each Jira ticket extracted in step 1c:
1. Check current ticket status — skip if already "In Review" or beyond
2. Transition the ticket to "In Review"

Use the Atlassian MCP tools:
- `getJiraIssue` to check current status
- `getTransitionsForJiraIssue` to find the "In Review" transition ID
- `transitionJiraIssue` to move the ticket (only if currently in an earlier status)

Jira will auto-link the PR since ticket IDs are in the PR title — no manual comment needed.

### 6. Report
Return the PR URL and list of Jira tickets transitioned.

## Important
- Do NOT push or create PR without explicit user confirmation
- Auto-detect base branch from Graphite stack when possible; ask user only if detection fails — never assume `main`
- Prefer Graphite (`gt`) over raw `gh` for stacked PR support
- This pipeline is idempotent — re-running skips already-transitioned tickets and won't duplicate PRs

## Input
Base branch (optional): $ARGUMENTS
