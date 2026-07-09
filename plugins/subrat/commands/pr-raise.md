---
description: Full PR pipeline — lint + tests + API dump + staff review, then Graphite PR with Jira links. Run this when you're ready to raise a PR.
argument-hint: "[base-branch]"
allowed-tools: [Bash, Read, Glob, Grep, Agent, AskUserQuestion, PushNotification, TodoWrite, mcp__plugin_atlassian_atlassian__getJiraIssue, mcp__plugin_atlassian_atlassian__getTransitionsForJiraIssue, mcp__plugin_atlassian_atlassian__transitionJiraIssue]
---

- Current branch: !`git branch --show-current`
- Commits vs origin: !`git log @{u}..HEAD --oneline 2>/dev/null || git log origin/HEAD..HEAD --oneline`
- Changed files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | head -30`

Run the full PR pipeline below directly — dispatch worker agents and gates yourself.

## Phase Tracking

At the very start of execution, call TodoWrite with:
```
[
  {content: "Detect context", status: "in_progress", activeForm: "Detecting context"},
  {content: "Run CI checks", status: "pending", activeForm: "Running CI checks"},
  {content: "Run staff review", status: "pending", activeForm: "Running staff review"},
  {content: "Get approval", status: "pending", activeForm: "Getting approval"},
  {content: "Push PR", status: "pending", activeForm: "Pushing PR"},
  {content: "Transition Jira tickets", status: "pending", activeForm: "Transitioning Jira tickets"},
]
```

Before starting each phase, update the full list — mark the previous phase completed and the next one in_progress.

## Steps

### 1. Detect context (parallel)

Run all three in parallel:

**a) Detect Graphite stack:**
```bash
gt log --short 2>/dev/null
```
Note the parent branch (branch below in the stack). If no stack, fall back to `$ARGUMENTS` or ask the user — never assume `main`.

**b) Detect changed modules dynamically:**
Detect changed Gradle modules per `references/gradle-modules.md`.

**c) Extract Jira ticket IDs:**
```bash
git log --format='%s' ${BASE_BRANCH}..HEAD | grep -oE '[A-Z]+-[0-9]+'
```

### 2. Verify + Relevant Staff Review (parallel)

Run both **in parallel**:

**a) Run `/subrat:pr-ci-check`** with the changed modules from step 1b. This handles ktlintFormat, unit tests, and API dump — all scoped to changed modules. If any check fails, stop and report.

**b) Routed staff review (incremental diff only):**
Classify the **incremental diff** — only this branch's changes vs its parent (from step 1a), NOT the full diff from `main` — using the shared routing table in `references/stack-classification.md`. Select the one matching specialist agent and launch it (via `Agent`) with the incremental diff, running the review at **high** intensity via the same parallel concern-fan-out + confidence-scorer pipeline described in `references/review-contract.md`. Independently of that one stack specialist, also scan the incremental diff for the additive concern-lens signals in `references/stack-classification.md` — if a test-file signal matches, also launch `qa-staff`; if an analytics/tracking signal matches, also launch `analytics-staff`. Zero, one, or both may flag — they run additively alongside the stack specialist at **high** intensity, and their P0s block the pipeline just like the stack specialist's.

**After both complete:**
- If `/subrat:pr-ci-check` failed → stop and report. Do not proceed.
- If ktlint made changes → stage and amend last commit.
- If API dump changed `.api` files → stage and amend last commit.
- If the routed staff review found P0s → stop and fix before proceeding.

### 3. Post-verification summary

Show a structured summary of what Step 2 produced:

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
| General-staff | 0 P0, 2 P1 |

### 4. Pre-push gate

Run the `/subrat:pr-pre-push` skill to show a formatted summary of what will be pushed (commits, diff stat, total lines, PR size flag). Follow the skill's prompting behavior exactly:

- If user answers **"no"** → stop the pipeline here; do not push.
- If user answers **"show full diff"** → show `git diff <base>...HEAD` and re-ask.
- Only proceed to Step 5 if the user explicitly answers **"yes"**.

### 4b. Mandatory confirmation gate before push

Follow `references/push-gate.md` exactly before any submit/push call. Only proceed to Step 5 if the user explicitly selects "Yes, push and submit".

### 5. Push + Create PR via Graphite (with correct title and body)

Auto-generate the PR title and body **before** creating the PR so it's created with the right content from the start.

**Title:** `<TICKET-IDs>: <summary from commit messages>`

**Body:**
```markdown
## Summary
- [PROJ-XXX](https://<jira_cloud_id>/browse/PROJ-XXX): Description from commit
- [PROJ-YYY](https://<jira_cloud_id>/browse/PROJ-YYY): Description from commit

## Changes
<list of files changed, grouped by commit>

## Test plan
- [x] ktlint format — pass (0 fixes applied)
- [x] Unit tests — pass (modules: :module-a, :module-b — 45 tests)
- [x] API dump — no public API changes (or: updated module-name.api)

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

> `<jira_cloud_id>` — read `jira_cloud_id` from `.claude/project-config.md`; default `your-org.atlassian.net`.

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

Call PushNotification to signal the outcome:
- If the PR was successfully raised: send message `"pr-raise done — PR #<number> raised"` with `status="proactive"`.
- If blocked by P0s from the routed specialist's review: send message `"pr-raise blocked — <N> P0s found, fix before pushing"` with `status="proactive"`.

## Important
- Do NOT push or create PR without explicit user confirmation
- Auto-detect base branch from Graphite stack when possible; ask user only if detection fails — never assume `main`
- Prefer Graphite (`gt`) over raw `gh` for stacked PR support
- This pipeline is idempotent — re-running skips already-transitioned tickets and won't duplicate PRs
- Run `/subrat:pr-review` first for a dedicated P0 gate before this pipeline

## Input
Base branch (optional): $ARGUMENTS
