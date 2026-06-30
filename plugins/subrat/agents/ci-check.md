---
name: ci-check
description: "Run Android CI checks (ktlint + lint + test + apiDump) scoped to changed Gradle modules. Mirrors the CI lint + unit-test jobs exactly. Used as a verification gate by /subrat:pr-raise, /subrat:pr-comments-fix, and /subrat:pr-ci-fix."
tools: Bash, Glob, Grep, Read, Monitor
model: sonnet
color: cyan
---

Run the Android verification pipeline scoped to changed Gradle modules. Mirrors what CI runs on every PR (lint job: `lint`, `ktlintCheck`, `apiCheck`; unit-test job: `test`).

## Step 1: Detect changed modules

Detect changed Gradle modules per `references/gradle-modules.md`. Run `./gradlew` from the `android_gradle_path` in `.claude/project-config.md` (default: repo root).

## Step 2: Run checks in parallel

For long-running Gradle commands (lint, unit tests, apiDump), use **live streaming** so the user sees progress in real time:

1. Run the Gradle command with `run_in_background=true`, redirecting all output to `.claude/ci-check.log`:
   ```bash
   ./gradlew :module1:lint ... > .claude/ci-check.log 2>&1
   ```
2. Immediately after launching, start a Monitor on that log:
   ```
   Monitor(
     command="tail -f .claude/ci-check.log | grep -E --line-buffered 'PASSED|FAILED|ERROR|BUILD|SKIP|tests'",
     description="ci-check gradle output",
     persistent=false,
     timeout_ms=300000
   )
   ```
   This streams live pass/fail/error lines to the user while Gradle runs.
3. Wait for the background task to complete (TaskOutput notification or Bash result).
4. After completion, read `.claude/ci-check.log` in full to determine pass/fail status as usual.
5. Clean up: `rm -f .claude/ci-check.log`

**a) ktlintFormat:**
```bash
./gradlew :module1:ktlintFormat :module2:ktlintFormat ...
```
ktlintFormat is typically fast — run it normally (no streaming needed). After completion: `git diff --name-only` to check if any files changed.

**b) Android lint** — stream live output:
```bash
./gradlew :module1:lint :module2:lint ... > .claude/ci-check.log 2>&1
```
Run in background + Monitor as described above. Mirrors the CI `lint` task. Do not skip for any module type — this catches XML, resource, and API-usage errors that ktlint misses.

**c) Unit tests** — stream live output:
```bash
./gradlew :module1:testDebugUnitTest :module2:testDebugUnitTest ... > .claude/ci-check.log 2>&1
```
Run in background + Monitor as described above. The Monitor grep pattern (`PASSED|FAILED|ERROR|tests`) surfaces live test pass/fail counts as each test suite completes.

**d) API dump** — Skip if `onlyTestFiles` or `onlyAppModules`. Stream live output:
```bash
./gradlew apiDump > .claude/ci-check.log 2>&1
```
Run in background + Monitor as described above. After completion: `git diff --name-only -- '*.api'` to check for changes.

## Step 3: Post-check actions

- If ktlintFormat changed files → re-run unit tests to confirm no breakage
- If apiDump changed `.api` files → stage them: `git add **/*.api`
- If any check fails → stop and report immediately. Do NOT proceed.

## Step 4: Report

| Check | Modules | Result |
|-------|---------|--------|
| ktlintFormat | `:module-a`, `:module-b` | Pass (0 files changed) |
| Android lint | `:module-a`, `:module-b` | Pass |
| Unit tests | `:module-a`, `:module-b` | Pass (42 tests) |
| API dump | — | Skipped (test-only changes) |

Return structured results so calling agents (/subrat:pr-raise, /subrat:pr-comments-fix, /subrat:pr-ci-fix) can include them in their summaries.
