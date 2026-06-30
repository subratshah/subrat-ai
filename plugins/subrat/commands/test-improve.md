---
description: Audit test gaps for new or modified code, then ask before writing the missing tests. Phase 1 is always read-only; tests are only written after explicit approval.
argument-hint: "[file|:module]"
allowed-tools: [Bash, Glob, Grep, Read, Write, Edit, Agent, Monitor, PushNotification]
---

- Changed source files: !`git diff --name-only $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | grep 'src/main'`
- Current branch: !`git branch --show-current`

Use the test-coverage agent to audit gaps and — with your approval — write the missing tests.

## Flow

1. **Audit** — reads existing tests, maps all gaps against the failure-category checklist (boundary, error paths, state transitions, concurrency, security)
2. **Report** — presents a full gap table with priority before touching anything
3. **Ask** — `AskUserQuestion`: write all gaps / high-priority only / report only / abort
4. **Write** — only runs if you approve; follows project conventions, compiles, verifies

Input: $ARGUMENTS
