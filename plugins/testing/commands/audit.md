---
description: Analyze test suites for gaps, failure scenarios, and missing coverage. Identifies untested paths, boundary conditions, and risk areas — without writing any code.
argument-hint: "[file|module|--all]"
allowed-tools: [Bash, Glob, Grep, Read, Agent]
---

- Changed files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | grep -E '\.(kt|swift)$'`
- Current branch: !`git branch --show-current`

Use the audit agent to analyze test suites for gaps and missing coverage.

## When to use
- **This command** — read-only audit: find gaps without writing tests
- **`/testing:coverage`** — after the audit: actually write the missing tests

Input: $ARGUMENTS
