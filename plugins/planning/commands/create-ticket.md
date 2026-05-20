---
description: Analyze a Jira ticket, find iOS reference tickets, run a codebase gap analysis, design a story breakdown, then create child Jira stories with AC, SP, and assignee — all set to Defined.
argument-hint: "<jira-ticket-key-or-url>"
allowed-tools: [Bash, Read, Agent]
---

- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md found"`
- Current user email: !`git config user.email 2>/dev/null || echo "unknown"`

Use the create-ticket agent to run the full ticket breakdown pipeline.

## What this does
1. Fetch the Jira ticket + any linked Confluence requirements doc
2. Search for related iOS reference tickets (DTSCLENG project)
3. Launch a codebase gap analysis (Explore subagent)
4. Design 2-4 stories: src changes + tests bundled, ~500-700 lines each
5. Present the breakdown table for your approval
6. Create child stories: description (no AC) + AC field (ADF format) + SP + labels + assignee + Defined

## Notes
- AC goes into the AC field only — never in the description
- Transition to Defined requires AC passed in the transition's `fields` (not a separate edit call)
- Stories are created sequentially to avoid Jira rate limits
- Run with a Jira ticket key (e.g. `KAMIKAZE-351`) or a full Jira URL

Input: $ARGUMENTS
