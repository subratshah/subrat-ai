---
description: Run Android CI checks (ktlint + lint + test + apiDump) scoped to changed Gradle modules. Mirrors CI exactly. Reusable verification gate for PR pipelines.
argument-hint: "[:module-a :module-b]"
allowed-tools: [Bash, Read, Glob, Grep]
category: ci-verification
tags: [ci, lint, test, api-dump, gradle, android, verification]
keywords: [continuous integration, ktlint, unit tests, android lint, api verification]
workflow_stage: verification
check_types: [ktlint, android-lint, unit-tests, api-dump]
scope: gradle-modules
used_by: [pr:raise, pr:comments-fix, pr:ci-fix]
---

- Changed files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`

Use the ci-check agent to run Android CI checks scoped to changed modules. Mirrors what CI runs on every PR.

## When to use
- Standalone verification before committing or raising a PR
- Called internally by `/pr:raise`, `/pr:comments-fix`, and `/pr:ci-fix`

Input: $ARGUMENTS

## Input

`$ARGUMENTS` — optional space-separated module list (e.g. `:module-a :module-b`).
If omitted, auto-detect from git diff.

## Steps

### 1. Detect changed modules

If `$ARGUMENTS` provides module names, use those directly. Otherwise auto-detect:

**a) Parse module mapping from `settings.gradle.kts`:**
```bash
grep 'include\|project' settings.gradle.kts
```
Find the `settings.gradle.kts` file by searching from the repo root.
Build a path-to-module map from the include statements.
If parsing fails, report it and stop — do not use any hardcoded fallback list.

**b) Get changed files:**
```bash
git diff --name-only $(git merge-base HEAD origin/main)..HEAD
```
If on a Graphite stack, use the parent branch instead of `origin/main`:
```bash
gt log --short 2>/dev/null  # detect parent
git diff --name-only $(git merge-base HEAD origin/${PARENT_BRANCH})..HEAD
```
Map changed file paths to Gradle modules.

**c) Classify changes:**
- `onlyTestFiles` = true if every changed file is under `src/test/`
- `onlyAppModules` = true if every changed module is an app module
- `hasLibraryModules` = true if any changed module is a library

### 2. Run checks in parallel

**a) ktlintFormat:**
```bash
./gradlew :module1:ktlintFormat :module2:ktlintFormat ...
```
After completion, check if ktlint modified any files: `git diff --name-only`

**b) Android lint:**
```bash
./gradlew :module1:lint :module2:lint ...
```
Mirrors the CI `lint` task. Do NOT skip for any module type — catches XML, resource, and API-usage errors that ktlint misses.

**c) Unit tests:**
```bash
./gradlew :module1:testDebugUnitTest :module2:testDebugUnitTest ...
```

**d) API dump** — Skip if `onlyTestFiles` or `onlyAppModules`:
```bash
./gradlew apiDump
```
After completion, check for `.api` changes: `git diff --name-only -- '*.api'`

### 3. Post-check actions

- If **ktlintFormat changed files** → re-run unit tests to confirm no breakage
- If **apiDump changed `.api` files** → stage them: `git add **/*.api`
- If **any check fails** → stop and report. Do NOT proceed.

### 4. Report results

| Check | Modules | Result |
|-------|---------|--------|
| ktlintFormat | `:module-a`, `:module-b` | Pass (0 files changed) |
| Android lint | `:module-a`, `:module-b` | Pass |
| Unit tests | `:module-a`, `:module-b` | Pass (42 tests) |
| API dump | — | Skipped (test-only changes) |
