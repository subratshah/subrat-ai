---
name: plan-spec
description: >
  Interview the user to produce a complete feature spec before any coding begins. This
  skill should be used when the user says "let's spec this out", "write a spec", "what
  are the requirements", "help me think through this feature", "I need to plan a feature",
  or when starting a new feature, a significant change, or when requirements are unclear.
  Also trigger when the user asks to "define acceptance criteria", "capture requirements",
  or "interview me about this feature". Use when no PRD or spec exists yet and you need
  to write one from scratch. If a PRD already exists, use /subrat:plan-execution instead.
allowed-tools: [Read, Write, Glob, Grep, AskUserQuestion]
argument-hint: "[feature-name or description]"
---

# plan-spec: Interview → Spec → Fresh Session

Before writing a single line of code for a new feature, interview the user to surface
requirements, edge cases, and tradeoffs they haven't thought through yet. Then write a
complete spec.

## Instructions

1. **Start the interview** using the `AskUserQuestion` tool. Cover:
   - What problem does this solve and who is the user?
   - What does success look like (testable criteria)?
   - What are the edge cases and error states?
   - Cross-platform parity requirements (if applicable)?
   - Figma design available? Which nodes?
   - Jira ticket(s) involved?
   - Any dependencies on unreleased features or other engineers' work?
   - Performance or accessibility constraints?
   - What should explicitly NOT be built (scope boundaries)?

2. **Keep interviewing** until you have confident answers for all of the above. Dig into the hard parts.

3. **Write the spec** to `.claude/specs/[feature-name].md`:

```markdown
# Spec: [Feature Name]
Date: [ISO 8601]
Jira: [ticket]
Figma: [node URL if available]

## Problem
[One paragraph: what is broken or missing and why it matters]

## Success Criteria
- [ ] [Specific, testable outcome]

## Scope
**In:** [what will be built]
**Out:** [what will NOT be built]

## Technical Approach
[Architecture decisions, files to change, patterns to follow]

## Edge Cases
- [case] → [expected behavior]

## Open Questions
- [anything still unresolved]
```

4. **Tell the user** to start a **fresh Claude session** to implement:
   > "Spec written to `.claude/specs/[feature-name].md`. Start a new session and say: implement the spec at `.claude/specs/[feature-name].md`"

## Rules

- Never start implementation — this skill produces the spec only. Tell the user to open a fresh session to implement.
- Never write the spec file until the user has reviewed the draft in the conversation.
- Never fabricate requirements — only document what the user stated or confirmed.
