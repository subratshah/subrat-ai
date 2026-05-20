---
description: Add and improve unit test coverage for new or modified code on the current branch. Writes missing tests following project conventions, compiles, and verifies they pass.
argument-hint: "[file|:module]"
allowed-tools: [Bash, Glob, Grep, Read, Write, Edit, Agent]
---

- Changed source files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | grep 'src/main'`
- Current branch: !`git branch --show-current`

Use the test-coverage agent to add and improve unit test coverage.

## When to use
- **This command** — write missing tests for changed code
- **`/testing:test-audit`** — read-only gap analysis before writing tests

Input: $ARGUMENTS
