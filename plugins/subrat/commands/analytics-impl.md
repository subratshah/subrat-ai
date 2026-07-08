---
description: Turn an analytics spec doc (local file or Confluence page) into a mapped, verified event-tracking implementation. Phase 1 maps the spec to exact code locations; code is only written after explicit approval.
argument-hint: "[spec-file|confluence-url] [ios-path]"
allowed-tools: [Bash, Glob, Grep, Read, Write, Edit, Agent, PushNotification, mcp__plugin_atlassian_atlassian__getConfluencePage, mcp__plugin_atlassian_atlassian__fetch]
---

- Current branch: !`git branch --show-current`

Use the analytics-staff agent in **implementation mode** to map the analytics spec to exact code locations and — with your approval — write the events.

## Flow

1. **Load spec** — reads the local file at the given path, or fetches the Confluence page; parses events, properties, and trigger conditions
2. **Map** — locates the exact files/call-sites for each event (event class, interface method + trait + impl + NoOp, VM/Composable wiring) and presents an implementation map (`spec event → file:line → what to add`)
3. **iOS parity (optional)** — if a second arg (iOS repo/file path) is given, cross-checks names/properties/values against iOS
4. **Ask** — `AskUserQuestion`: write all / write selected / plan only / abort
5. **Write** — only runs if you approve; follows project conventions, compile-verifies, and never commits

Input: $ARGUMENTS
