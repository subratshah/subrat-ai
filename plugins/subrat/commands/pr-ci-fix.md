---
description: Diagnose and fix CI failures on a GitHub PR locally. Use when CI is red, checks are failing, or Actions logs show compilation/lint/test errors.
argument-hint: "[pr-number|url]"
allowed-tools: [Bash, Read, Glob, Grep, Edit, Agent, TodoWrite, EnterWorktree, ExitWorktree, PushNotification]
---

- Current branch: !`git branch --show-current`
- Current PR: !`gh pr view --json number,title,url,statusCheckRollup 2>/dev/null | head -5`

Use the ci-fix agent to diagnose and fix CI failures.

## What it does

1. **Fetch** — gets all check runs + their conclusions from GitHub via `gh pr view`
2. **Filter logs** — greps raw CI output for root-cause patterns (not thousands of lines of noise)
3. **Categorize** — compilation error / ktlint / apiCheck / test failure / SonarQube
4. **Fix** — reads failing file, applies targeted fix (format, source change, API dump)
5. **Verify locally** — runs the relevant Gradle task before reporting; never claims fixed without evidence
6. **Report** — shows what failed, root cause, fix applied, verification result; does NOT auto-commit

## Failure types handled
- `compileDebugKotlin FAILED` — unresolved reference, type mismatch, wrong signature
- `ktlintCheck FAILED` → runs `ktlintFormat` to fix
- `apiCheck FAILED` → runs `apiDump` to regenerate
- `testDebugUnitTest FAILED` → reads test + source, fixes root cause
- `Harness StatusContext FAILURE` → detects `.harness.io` in `targetUrl`, diagnoses inline via the `harness_diagnose` MCP tool

## Key rules
- Uses `gh` CLI, not GitHub MCP (SAML SSO orgs block MCP tokens)
- Never force-pushes; creates a new commit for CI fixes
- Checks if failure is pre-existing on `main` before blaming your PR

Input: $ARGUMENTS
