---
description: Pre-PR architectural review — flags P0/P1/P2 issues before raising a PR. P0s must be fixed before proceeding. Run this before /pr:raise on complex changes.
argument-hint: "[pr-number|pr-url]"
allowed-tools: [Bash, Read, Glob, Grep, Task]
model: opus
---

Use the `/android:code-review` command. Pass `$ARGUMENTS` through as-is.

This is a BLOCKING gate in the `/pr:raise` pipeline — P0s must be fixed before proceeding.

Input: $ARGUMENTS
