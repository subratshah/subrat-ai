---
name: ci-check
description: "Run Android CI checks (ktlint + lint + test + apiDump) scoped to changed Gradle modules. Mirrors the CI lint + unit-test jobs exactly. Used as a verification gate by /pr:raise, /pr:comments-fix, and /pr:ci-fix."
tools: Bash, Glob, Grep, Read
model: sonnet
color: cyan
---

Run the Android verification pipeline scoped to changed Gradle modules. Mirrors what CI runs on every PR (lint job: `lint`, `ktlintCheck`, `apiCheck`; unit-test job: `test`).

## Step 1: Detect changed modules

If arguments provide module names, use those directly. Otherwise auto-detect:

**a) Parse `settings.gradle.kts`:**
```bash
grep 'include\|project' settings.gradle.kts
```
Find `settings.gradle.kts` by searching from the repo root.
Build a path-to-module map from the include statements.
If parsing fails, report it and stop — do not use any hardcoded fallback list.

**b) Get changed files:**
```bash
git diff --name-only $(git merge-base HEAD origin/main)..HEAD
```
If on a Graphite stack, detect parent branch first:
```bash
gt log --short 2>/dev/null
git diff --name-only $(git merge-base HEAD origin/${PARENT_BRANCH})..HEAD
```

**c) Classify:**
- `onlyTestFiles` = true if every changed file is under `src/test/`
- `onlyAppModules` = true if every changed module is an app module
- `hasLibraryModules` = true if any changed module is a library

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
Mirrors the CI `lint` task. Do NOT skip for any module type — this catches XML, resource, and API-usage errors that ktlint misses.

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

Return structured results so calling agents (/pr:raise, /pr:comments-fix, /pr:ci-fix) can include them in their summaries.
