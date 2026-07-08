---
name: project-snapshot
description: Give a quick, point-in-time delivery-health snapshot of a single initiative — no history, just "how does this look right now." Defaults to the last initiative you asked about if none is named this time. Use when the user asks "how's it going", "how's the checkout initiative doing", "quick status on X", "what's at risk with X", or gives a bare status ask with no named initiative. Also invoked by /subrat:ask-em as its fallback when no more specific workflow matches. Distinct from project-status, which accumulates a state file and reports deltas/changes over time — this skill never persists history, it's a fresh look each time.
allowed-tools: [Bash, Read, Agent, AskUserQuestion]
argument-hint: "[initiative]"
---

## Goal

Produce a synthesized, read-only delivery-health snapshot for exactly one initiative — whichever one is named this time, or the last one asked about.

## Step 1: Determine the Target Initiative

- If an initiative is named in this request, use it and persist it as `initiative` in `.claude/project-config.md` (overwrite any prior value).
- Otherwise, read the persisted `initiative` value from `.claude/project-config.md`. If unset, ask once: "Which initiative should I check? (name or Jira epic key)" — then persist the answer.

## Step 2: Dispatch the engg-manager Agent

Dispatch the `engg-manager` agent (via the `Agent` tool) with the target initiative name plus `jira_project_key`/`jira_cloud_id` from config. The agent does its own fetch-per-source + synthesis internally.

## Step 3: Present the Briefing

Present the returned briefing verbatim to the user.

## Rules

- If the briefing includes a draft external action (e.g. a status post), do NOT send it — surface it to the user for approval per the plugin's guardrails.
- The agent is read-only; never call a write-capable tool yourself on its behalf.
- Keep `initiative` in sync — if the user names a different initiative mid-conversation, update the persisted value.
