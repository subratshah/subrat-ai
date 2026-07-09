---
description: "Typed entry point for a deep design/UI review — dispatches the design-staff agent against a Figma link, screenshot reference, or UI description. Not auto-invoked: design-staff needs rendered UI/Figma context, not a code diff, so this only fires when called by name."
disable-model-invocation: true
allowed-tools: [Agent, Read]
argument-hint: "[figma-link|screenshot-path|ui-description]"
---

## Goal

Dispatch the `design-staff` agent for a deep design/UI review — design-system compliance, visual hierarchy, accessibility, and Figma/spec parity. This command is deliberately excluded from `/subrat:pr-review`'s auto-routing and from model auto-invocation: design review needs rendered UI or a Figma reference to judge, not a code diff, so it only runs when invoked explicitly by name.

## Step 1: Gather context

Read `$ARGUMENTS`. It may be a Figma link, a path to a screenshot, or a plain-text UI description. If `$ARGUMENTS` is empty, ask what should be reviewed (a Figma frame, a screenshot, or a description of the screen/flow) before dispatching.

## Step 2: Dispatch design-staff

Dispatch the `design-staff` agent (via the `Agent` tool) with `$ARGUMENTS` as the context to review. Pass through any Figma link or screenshot path as-is — `design-staff` does not fetch Figma itself, so if deeper Figma parity is needed, note that the `figma` MCP plugin's design skills should be used first to pull the relevant frame/tokens before dispatch.

## Step 3: Relay findings

Return the agent's findings as-is (Summary → Strengths → Critical → Recommendations → Questions). Do not reformat into the code-review pipeline's shape — this is a design review, not a code review.

Input: $ARGUMENTS
