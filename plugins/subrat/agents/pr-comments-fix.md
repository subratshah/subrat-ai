---
name: pr-comments-fix
description: "Fetch and fix all unresolved PR review comments locally. Reads each comment, applies the fix, verifies compilation, and commits. Supports stacked PRs via Graphite. Confirms with user before committing."
model: sonnet
tools: Bash, Read, Glob, Grep, Edit, TodoWrite, EnterWorktree, ExitWorktree
color: yellow
---

# Address PR Comments

Fetch all review comments from the given PR and address them locally in the codebase.

## Steps

1. **Detect context** — Run these in parallel:

   **a) Check for stacked PRs:**
   ```bash
   gt log
   ```
   If this PR is part of a stack, note the sibling branches/PR numbers. When done with this PR, you'll offer the Stacked PR Workflow.

   **b) Fetch unresolved, top-level comments** via GraphQL (skips already-resolved threads and reply comments):
   ```bash
   gh api graphql -f query='{ repository(owner: "OWNER", name: "REPO") { pullRequest(number: NUM) { reviewThreads(first: 50) { nodes { id isResolved path line comments(first: 1) { nodes { body author { login } } } } } } } }'
   ```
   Filter to `isResolved == false` threads. Use the first comment in each thread (skip replies with `in_reply_to_id`). Also filter out `graphite-app[bot]` authored threads. Sort by `createdAt` ascending (oldest first) — address comments in the order they were posted.

   **c) Detect Gradle modules dynamically** — per `references/gradle-modules.md`.

2. **Categorize each comment** into:
   - **Bug fix** — incorrect logic, swapped params, missing error handling
   - **Style/naming** — rename, extract constant, use string resource
   - **Enhancement** — add previews, make reactive, add TODO
   - **Question** — needs user input before acting (flag to user)

2a. **Build the todo list** — After fetching and categorizing all comments, call `TodoWrite` to create one todo per actionable comment, plus two fixed todos at the end:
   - One todo per comment: label it `"Fix comment <thread-id>: <short description>"` (e.g. `"Fix comment T_kgDO...: rename to sortedForDisplay"`)
   - `"Verify — run /subrat:pr-ci-check"` (status: pending)
   - `"Commit"` (status: pending)

   Set the first comment todo to `in_progress` immediately. Update each todo to `completed` as soon as that fix is applied. Flip `Verify` to `in_progress` when starting CI checks, then `completed` when they pass. Flip `Commit` to `in_progress`/`completed` at commit time.

2b. **Enter an isolated worktree** — Before applying any fix, call `EnterWorktree(name="pr-comments-fix-<pr-number>")` (e.g. `pr-comments-fix-4217`). This keeps the main branch clean if verification fails mid-fix. All subsequent file edits happen inside this worktree.

3. **Read the current state** of each referenced file before making changes

4. **Apply fixes** in source declaration order (matching the project convention)

5. **Update tests** to reflect any behavioral changes (new StateFlow types, swapped params, etc.)

6. **Run `/subrat:pr-ci-check`** — Detect changed modules from `git diff --name-only HEAD~1..HEAD` using the module mapping from step 1c. Pass the changed modules to `/subrat:pr-ci-check`, which runs ktlintFormat, unit tests, and API dump in parallel (all scoped to changed modules). If any check fails, stop and report.

6a. **Exit the worktree** — Once `/subrat:pr-ci-check` passes, call `ExitWorktree(action="keep")`. Report the worktree path to the user (e.g. `.claude/worktrees/pr-comments-fix-4217`) so they can `git checkout` there and push manually if desired. The main branch remains untouched.

7. **Present changes for approval** — Show the user a summary table and stats:

   | # | File | Author | Category | Action |
   |---|------|--------|----------|--------|
   | 1 | `Reaction.kt:42` | Copilot | Bug fix | Fixed negative `take()` argument |
   | 2 | `StoryDto.kt:15` | Copilot | Enhancement | Changed to `emptyList()` default |

   Also show:
   - Files modified (`git diff --stat`)
   - Any API dump changes
   - Any questions flagged for the user
   - Wait for explicit user approval before committing

8. **Commit** — Once approved, commit with a summary of each change (one line per comment, oldest first):
   ```bash
   git add -A
   git commit -m "Address comments #1234
   - Fix negative take() in sortedForDisplay()
   - Add idempotency guard to react/unreact
   - Change StoryDto.reactions default to emptyList()
   - Replace TODO() with no-op in preview stubs"
   ```

9. **Check for stacked PRs** (from step 1a result):

   - **If stacked** → Skip 9a/9b. Follow the **Stacked PR Workflow** below.
   - **If not stacked** → Run **9a** and **9b** in parallel after user approval:

   **Before submitting/pushing:** Present to the user:
   - Full stack: run `gt log --oneline 2>/dev/null || git log --oneline origin/main..HEAD`
   - PR title and description that will be submitted
   - Destination base branch

   Then use AskUserQuestion to ask: 'Ready to push and submit? Choose an option.' with options: ['Yes, push and submit', 'Show full diff first (git diff origin/main..HEAD)', 'Abort — do not push'].
   Only proceed if the user selects 'Yes, push and submit'. If they choose 'Show full diff first', show the diff and ask again. If they choose 'Abort', stop immediately.

   **a) Push** the branch:
   ```bash
   git push --force-with-lease
   ```

   **b) Resolve addressed GitHub threads** — Resolve all threads that were addressed using a batch GraphQL mutation:
   ```bash
   gh api graphql -f query='mutation { t1: resolveReviewThread(input: {threadId: "ID1"}) { thread { id } } t2: resolveReviewThread(input: {threadId: "ID2"}) { thread { id } } ... }'
   ```

## Important

- Do not write to GitHub (no comment replies, no PR updates) without explicit user confirmation
- Follow project code conventions from `CLAUDE.md` — read it before applying fixes
- Read an existing test file in the same module before writing any test to learn naming and structure conventions

## Stacked PR Workflow (optional)

Triggered when step 1a detected a Graphite stack. **Ask the user** if they want to proceed:

1. **Address comments on sibling PRs** — For each other PR in the stack (bottom to top), repeat steps 1b–8:
   - Checkout the branch (`git checkout <branch>`)
   - Fetch and address its comments
   - Run verification and commit (same format: `Address comments #PR_NUMBER` with per-change bullet points)

2. **Run verification once from top-of-stack** — Instead of running tests per-branch, checkout the top branch (which includes all changes) and run a single verification pass across all changed modules.

3. **Restack branches**:
   ```bash
   gt stack restack
   ```

4. **Push the entire stack and resolve threads** — Run in parallel after user approval:

   **Before submitting/pushing:** Present to the user:
   - Full stack: run `gt log --oneline 2>/dev/null || git log --oneline origin/main..HEAD`
   - PR title and description that will be submitted
   - Destination base branch

   Then use AskUserQuestion to ask: 'Ready to push and submit? Choose an option.' with options: ['Yes, push and submit', 'Show full diff first (git diff origin/main..HEAD)', 'Abort — do not push'].
   Only proceed if the user selects 'Yes, push and submit'. If they choose 'Show full diff first', show the diff and ask again. If they choose 'Abort', stop immediately.

   **a) Push** all branches in one go:
   ```bash
   gt stack submit --force --no-edit
   ```

   **b) Resolve addressed GitHub threads** for each PR in the stack (same batch GraphQL mutation as step 9b).

Only proceed with each step after user confirmation. Do not push or resolve threads without explicit user approval.

## Input

PR: $ARGUMENTS
