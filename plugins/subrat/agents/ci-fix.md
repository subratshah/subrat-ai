---
name: ci-fix
description: "Diagnose and fix CI failures on a GitHub PR locally. Handles compilation errors, ktlint violations, Android lint failures, unit test failures, and API dump mismatches. Use when CI is red or checks are failing."
model: sonnet
tools: Bash, Read, Glob, Grep, Edit
---

# PR CI Fix

Diagnose CI failures on a GitHub PR, identify root causes, and apply fixes locally.

## Usage

```
/subrat:pr-ci-fix [pr-number-or-url]
```

- If a PR number or URL is provided, use it
- If omitted, detect from current branch: `gh pr view --json number -q .number`

## Step 1: Detect PR and Fetch Status

```bash
# Get PR number from arg, URL, or current branch
PR_NUM=${1:-$(gh pr view --json number -q .number)}

# Fetch all check runs with status
gh pr view $PR_NUM --json statusCheckRollup,headRefName,title
```

Extract from the JSON:
- `statusCheckRollup[].name` — check name
- `statusCheckRollup[].conclusion` — SUCCESS, FAILURE, SKIPPED (CheckRun)
- `statusCheckRollup[].state` — FAILURE, SUCCESS (StatusContext)
- `statusCheckRollup[].status` — COMPLETED, IN_PROGRESS
- `statusCheckRollup[].detailsUrl` — GitHub Actions run URL (CheckRun only)
- `statusCheckRollup[].targetUrl` — External check URL (StatusContext only)
- `statusCheckRollup[].__typename` — `"CheckRun"` (GitHub Actions) or `"StatusContext"` (external, e.g. Harness)

If no failures, tell the user and stop.

### Routing: Harness vs GitHub Actions

`statusCheckRollup` entries come in two shapes:

- **`__typename: "CheckRun"`** — GitHub Actions job. `detailsUrl` points to `github.com/…/actions/runs/…`. Fetch logs via `gh run view`.
- **`__typename: "StatusContext"`** — External status check. `targetUrl` may point to `.harness.io`. These have **no GitHub Actions logs** — the failure lives entirely in Harness.

**If any failed entry has `targetUrl` containing `.harness.io` → it is a Harness pipeline failure. Go to Step 2b.**

`gh run view` logs will be empty or irrelevant for Harness checks — do not attempt to fetch them.

## Step 2b: Harness Pipeline Failures

If any failed `StatusContext` entries have `targetUrl` containing `.harness.io`:

1. Extract each Harness execution URL from the failed check's `targetUrl`
2. Diagnose inline using the `harness_diagnose` MCP tool — pass the execution URL via its `url` parameter:
   ```
   harness_diagnose(url="<Harness execution URL>")
   ```
3. Report the full diagnosis to the user (root cause, failing stage/step, and recommended fix)
4. If there are also GitHub Actions `CheckRun` failures, continue to Step 2 for those separately

Do not try to `gh run view` a Harness failure — there are no GitHub Actions logs for it.

---

## Step 2: Get Failure Logs (GitHub Actions only)

Extract the **run ID** from any failed check's `detailsUrl`:
```
https://github.com/ORG/REPO/actions/runs/<RUN_ID>/job/<JOB_ID>
```

Then fetch only failed logs:
```bash
gh run view <RUN_ID> --log-failed 2>&1
```

**IMPORTANT:** The raw log output is very large. Filter immediately:
```bash
gh run view <RUN_ID> --log-failed 2>&1 | grep -E "(\.kt:|FAILED|BUILD FAILED|Unresolved reference|not found|error:|cannot find|apiCheck)" | head -50
```

## Step 3: Parse and Categorize Errors

### Compilation errors (`compileDebugKotlin FAILED`)
Look for patterns:
- `e: file:///.../*.kt:LINE:COL Unresolved reference 'X'` — missing import or wrong API
- `e: file:///.../*.kt:LINE:COL Type mismatch` — wrong type
- `e: file:///.../*.kt:LINE:COL None of the following candidates` — wrong method signature

**Action:** Read the failing file, understand the error, check the correct API (grep codebase or inspect dependency JARs), fix the source.

### ktlint failures (`ktlintCheck FAILED`)
Look for patterns:
- `*.kt:LINE:COL: ...` style violation descriptions

**Action:** `cd` into `android_gradle_path` from `.claude/project-config.md` (default: repo root), then:
```bash
./gradlew ktlintFormat
```
Then verify: `./gradlew ktlintCheck`

### apiCheck failures (`apiCheck FAILED`)
Means public API surface changed without updating the dump file.

**Action:** `cd` into `android_gradle_path` from `.claude/project-config.md` (default: repo root), then:
```bash
./gradlew apiDump
./gradlew apiCheck  # verify
```

### Test failures (`testDebugUnitTest FAILED`)
Look for patterns:
- `FAILED` test class/method names
- `expected:` / `but was:` assertion messages

**Action:** Read the test, understand the failure, fix test or source code. Verify:
```bash
./gradlew :MODULE:test --tests "TestClassName"
```

### SonarQube failures

Two distinct causes — check `__typename` first:

- **`StatusContext` with `targetUrl → .harness.io`** — Harness-run SonarQube. The failure is in the Harness pipeline (coverage gate, quality gate, etc.). Go to Step 2b; use `harness_diagnose`. Do not look for GitHub Actions logs.
- **`CheckRun` from GitHub Actions** — SonarQube run inside GitHub Actions. Usually a downstream consequence of compilation failures. Fix root cause first — SonarQube typically passes after compilation is fixed.

### Checks Gate / PR Checks Gate
Meta-checks that fail when any sub-check fails. Not independently fixable — fix the root checks.

## Step 4: Verify Locally

After applying fixes, run `/subrat:pr-ci-check` to lint, test, and API-dump scoped to the changed modules. Then also compile as an extra gate (catches issues `/subrat:pr-ci-check` doesn't):

```bash
# cd into android_gradle_path from .claude/project-config.md (default: repo root)
./gradlew compileDebugKotlin
```

If `/subrat:pr-ci-check` or compilation fails, fix the issue and re-run before reporting.

## Step 5: Report to User

Summarize:
1. Which checks failed and why
2. What the root cause was
3. What fix was applied
4. Local verification result
5. Whether the user should commit and push

**Do NOT auto-commit or push.** Present the fix and let the user decide.

## Key Rules

- Use `gh` CLI, not GitHub MCP tools — SAML SSO orgs often block the MCP token
- Filter logs aggressively — raw CI logs are 1000s of lines of noise; grep for errors immediately
- Fix root cause first — compilation errors cascade to lint, SonarQube, and test failures
- Verify locally before claiming fixed — always compile after applying changes
- Never force-push — create a new commit for CI fixes
- Check if failure is pre-existing — if the same check fails on `main`, it's not your PR's fault
- Inspect dependencies when "Unresolved reference" — the API may have changed; check JAR sources in `~/.gradle/caches/`

## Input

PR number or URL: $ARGUMENTS
