---
description: Route engineering-management questions to the right subrat/atlassian/det-ai workflow, or fall back to a point-in-time delivery-health snapshot of your current initiative when no single workflow fits.
allowed-tools: [Bash, Read, Glob, Grep, Skill, AskUserQuestion]
argument-hint: "[question|initiative]"
---

- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md"`

## Goal

Be the single entry point for engineering-management work: route to the right existing skill when the user's intent matches one, or invoke the `project-snapshot` skill for a quick point-in-time status check when it doesn't.

## Step 1: Classify Intent

Read `$ARGUMENTS`. If empty or clearly a bare status ask ("how's it going", "what's at risk", "give me the picture"), go to Step 3 (invoke `project-snapshot`). Otherwise match against the routing table below.

## Step 2: Route to a Known Workflow

| Intent | Route to |
|---|---|
| Single-initiative status over time / "what changed" | `subrat:project-status` |
| Personal standup / "what did I do" | `subrat:daily-standup` |
| Leadership / exec status report | `atlassian:generate-status-report` |
| Accomplishments / review / brag doc | `my-report` |
| Break down / size an epic into tickets | `subrat:plan-ticket` (+ `subrat:plan-lld` for gaps, `det-ai:estimate-prd` for effort) |
| PRD/spec → backlog | `atlassian:spec-to-backlog` or `subrat:plan-execution` |
| Feature blast-radius / impact | `det-ai:analyse-feature-impact` |
| PR / Graphite-stack review health | `subrat:pr-status`, `subrat:pr-branch-size` |
| Release readiness / what shipped | `det-ai:release-intelligence` |
| Feature / ramp / stability health | `subrat:dd-dashboard-check` |
| Meeting notes → action items | `atlassian:capture-tasks-from-meeting-notes` |
| Bug triage | `atlassian:triage-issue` |
| Cross-team context / doc search | `atlassian:search-company-knowledge` |
| Throughput / productivity metrics | `det-ai:track-metrics` |

If ambiguous between two or more routes, use `AskUserQuestion` to disambiguate rather than guessing. Once routed, invoke that skill/command directly and stop — do not also run `project-snapshot`.

## Step 3: Fall Back to a Project Snapshot

Invoke the `project-snapshot` skill (via the `Skill` tool) with `$ARGUMENTS` as context. That skill owns determining which initiative to check (explicitly named, or the last one asked about), dispatching the `engg-manager` agent, and presenting the briefing.

## Rules

- Never run both a routed skill AND `project-snapshot` for the same request — Step 1 picks exactly one path.
- Any write the snapshot surfaces (Jira comment, Slack post) is drafted, never sent, without explicit user approval.

Input: $ARGUMENTS
