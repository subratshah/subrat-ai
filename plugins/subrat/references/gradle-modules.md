# Detect changed Gradle modules

Shared procedure for scoping Gradle work to only the modules a branch touched. Referenced by
`pr-ci-check`, `pr-raise`, `pr-comments-fix`, `pr-rebase`, and `pr-branch-size`.

If module names are provided as arguments, use those directly. Otherwise auto-detect:

**a) Parse the module map from `settings.gradle.kts`.**
```bash
grep 'include\|project' settings.gradle.kts
```
Find `settings.gradle.kts` by searching from the repo root, then build a path-to-module map from
the include statements. If parsing fails, report it and stop rather than guessing — a hardcoded
module list would silently go stale as the project changes.

**b) Get the changed files** relative to the base branch.
```bash
git diff --name-only $(git merge-base HEAD origin/main)..HEAD
```
On a Graphite stack, diff against the parent branch (the one directly below in the stack) instead
of `origin/main`, so you only see this branch's own changes:
```bash
gt log --short 2>/dev/null            # identify the parent branch
git diff --name-only $(git merge-base HEAD origin/${PARENT_BRANCH})..HEAD
```
Map each changed path to its Gradle module using the map from (a).

**c) Classify the change set** — downstream steps use these flags to skip irrelevant work:
- `onlyTestFiles` — every changed file is under `src/test/`
- `onlyAppModules` — every changed module is an app module
- `hasLibraryModules` — any changed module is a library

**Gradle working directory:** run `./gradlew` from the path in `android_gradle_path`
(project-config), defaulting to the repo root if unset. See `references/project-config.md`.
