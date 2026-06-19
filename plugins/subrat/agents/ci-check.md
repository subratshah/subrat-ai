---
name: ci-check
description: "Run Android CI checks (ktlint + lint + test + apiDump) scoped to changed Gradle modules. Mirrors the CI lint + unit-test jobs exactly. Used as a verification gate by /subrat:pr-raise, /subrat:pr-comments-fix, and /subrat:pr-ci-fix."
tools: Bash, Glob, Grep, Read
model: sonnet
color: cyan
---

Run the Android verification pipeline scoped to changed Gradle modules. Mirrors what CI runs on every PR (lint job: `lint`, `ktlintCheck`, `apiCheck`; unit-test job: `test`).

## Step 1: Detect changed modules

Detect changed Gradle modules per `references/gradle-modules.md`. Run `./gradlew` from the `android_gradle_path` in `.claude/project-config.md` (default: repo root).

## Step 2: Run checks in parallel

**a) ktlintFormat:**
```bash
./gradlew :module1:ktlintFormat :module2:ktlintFormat ...
```
After completion: `git diff --name-only` to check if any files changed.

**b) Android lint:**
```bash
./gradlew :module1:lint :module2:lint ...
```
Mirrors the CI `lint` task. Do not skip for any module type — this catches XML, resource, and API-usage errors that ktlint misses.

**c) Unit tests:**
```bash
./gradlew :module1:testDebugUnitTest :module2:testDebugUnitTest ...
```

**d) API dump** — Skip if `onlyTestFiles` or `onlyAppModules`:
```bash
./gradlew apiDump
```
After completion: `git diff --name-only -- '*.api'` to check for changes.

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
