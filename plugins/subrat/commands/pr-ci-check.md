---
description: Run Android CI checks (ktlint + lint + test + apiDump) scoped to changed Gradle modules. Mirrors CI exactly. Reusable verification gate for PR pipelines.
argument-hint: "[:module-a :module-b]"
allowed-tools: [Bash, Read, Glob, Grep, Agent]
---

- Changed files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null`

Dispatches the `ci-check` agent with `$ARGUMENTS` to run Android CI checks scoped to changed Gradle modules. Mirrors what CI runs on every PR.

Pass optional space-separated module names (e.g. `:module-a :module-b`); if omitted, the agent auto-detects modules from the git diff.

## When to use
- Standalone verification before committing or raising a PR
- Called internally by `/subrat:pr-raise`, `/subrat:pr-comments-fix`, and `/subrat:pr-ci-fix`

Input: $ARGUMENTS
