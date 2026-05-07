---
description: Diagnose and fix Harness pipeline failures. Pass a Harness execution URL to investigate CI failures from .harness.io.
argument-hint: "<harness-execution-url>"
allowed-tools: [Bash, Read, Glob, Grep, WebFetch, WebSearch, Task]
---

- Current branch: !`git branch --show-current`
- Current PR: !`gh pr view --json number,title,statusCheckRollup 2>/dev/null | jq '{number,title,harness_failures:[.statusCheckRollup[]|select(.__typename=="StatusContext" and (.state=="FAILURE" or .conclusion=="FAILURE"))|{name:.context,url:.targetUrl}]}' 2>/dev/null || echo "No PR found"`

Use the harness-agent to diagnose Harness pipeline failures.

## What it does

1. **Identify** — extracts account, org, project, pipeline, execution, and stage from the Harness URL
2. **Check Confluence first** — searches -internal Harness/SonarQube docs for known solutions
3. **Check Slack if needed** — searches #harness-onboarding-support and #help-dpp-harness-pipelines for similar issues
4. **Diagnose** — identifies root cause: coverage gate, quality gate, config issue, permission issue
5. **Fix guidance** — provides step-by-step resolution with escalation path if self-resolution isn't possible

## Usage

```
/pr:harness <url>    # Investigate a specific Harness execution URL
/pr:harness          # Auto-detect Harness failures from current PR's status checks
```

If no URL is provided, reads the current PR's `statusCheckRollup` and finds any `StatusContext` entries with `targetUrl` pointing to `.harness.io`.

## Output format

Follows the structured Action Plan Template:
- Issue Summary → Problem Description → Root Cause → Information Sources → Solution Steps → Documentation References → Alternative Approaches → Escalation Path

Input: $ARGUMENTS
