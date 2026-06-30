---
name: plan-parity
description: >
  Compare Android implementation against iOS, Figma, and Confluence for parity gaps.
  Launches 5 parallel reads, builds a verified gap table, fixes one gap at a time with
  individual commits. Pass --recheck to re-verify previously open gaps only.
  This skill should be used when the user says "check parity", "parity check",
  "cross-check my implementation", "compare android to ios", "does android match ios",
  "check my UI against figma", "are there any gaps in my implementation", "verify parity",
  "cross-check gaps", "what's different between android and ios", "is Android parity
  complete", "check parity for [feature]", or passes --recheck to re-verify open gaps.
  Distinct from plan-lld (which designs a new implementation from requirements) —
  plan-parity compares an existing implementation against reference sources (iOS, Figma, Confluence).
allowed-tools: [Bash, Read, Glob, Grep, Edit, Write, Agent, AskUserQuestion, mcp__plugin_atlassian_atlassian__search, mcp__plugin_figma_figma__get_design_context]
argument-hint: "[scope|--recheck] (e.g. 'payment card', 'emoji'. Auto-detected from branch if omitted)"
---

- Current branch: !`git branch --show-current`
- Changed files: !`git diff --name-only origin/main...HEAD -- '*.kt' 2>/dev/null | head -20`
- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md"`

## When to Use

Use **this skill** (`plan-parity`) to compare your Android implementation against iOS, Figma designs, and Confluence specs — finds parity gaps across sources.

Use `git diff delivery/main..HEAD` directly to compare against a delivery branch — finds missing code vs the prototype.

---

Compare Android implementation against iOS, legacy Android, Figma designs, and Confluence specs.

## Steps

### 1. Identify scope

In priority order:
1. If `--recheck` is passed → **incremental mode**: read the previous cross-check from `.claude/agent-memory/cross-check/<scope>.md` and re-verify only the gaps that were still open. Skip steps 2–3 and go straight to step 4 with the saved gap list.
2. If a scope argument is provided (e.g. "payment card") → focus on those files
3. If no scope → auto-detect from the branch name (e.g. `feature/payment-card` → "payment card", `feature/emoji` → "emoji")
4. If branch name doesn't map to a clear scope → use `git diff origin/main...HEAD --name-only -- '*.kt'` to find all changed files

### 2. Read all sources in parallel

Launch 5 parallel reads — they are fully independent:

**a) Android implementation:**
Read every changed VM and View file in the scope.

**b) iOS implementation:**
Read `ios_path` from `.claude/project-config.md`. If not set, ask: "What is the path to your iOS packages directory? (or skip)" — if provided, save it to config before continuing.

**c) Legacy Android:**
Read `android_path` from `.claude/project-config.md`. If not set, ask: "What is the relative path to legacy Android views? (or skip)" — if provided, save it to config before continuing.

**d) Figma designs:**
Read `figma_file_key` from `.claude/project-config.md`. If not set, ask: "What is your Figma file key? (from figma.com/design/<KEY>/..., or skip)" — if provided, save it to config before continuing.
Use `get_design_context` for relevant Figma nodes. Compare these specific properties:
- **Spacing:** padding, margins, gaps between elements (in dp)
- **Color tokens:** background, text, icon fill — match against design token names, not raw hex
- **Typography:** font family, weight, size, line height — match against text styles
- **Icons:** icon names and sizes
- **Component variants:** which component variant is used

**e) Confluence specs:**
Search Confluence for the feature page and any related specs using `mcp__plugin_atlassian_atlassian__search`.

### 3. Build parity table with inline verification

For each function/property/UI element, build the table row AND verify the gap in the same pass. Before adding any row as a gap:
- Grep/read the actual code to confirm the mismatch exists
- Check if values already match (e.g. flag names, constant values)
- Check if the gap is moot (e.g. feature is hidden behind a flag on both platforms)

Only confirmed gaps make it into the table. Include a **Source of Truth** column indicating which source is authoritative for that gap:

| # | Function/Element | Android | Legacy Android | iOS | Figma | Source of Truth | Severity |
|---|------------------|---------|----------------|-----|-------|-----------------|----------|
| 1 | Heart icon color | `Color.Red` | `@color/heart` | `.red` | `semantic/icon/danger` | Figma | P1 |
| 2 | `formatAmount()` | Missing | Present | Present | N/A | iOS (behavior parity) | P0 |

Source of truth guidance:
- **Figma** → UI layout, spacing, colors, typography, component usage
- **iOS** → behavior parity, business logic, feature completeness
- **Confluence** → business rules, edge cases, acceptance criteria
- **Legacy Android** → backward compatibility, existing behavior

For each gap, also show the **actual code/design snippet** from the source of truth so the fix is clear:
```
Gap #2: formatAmount() missing in Android
Source of truth: iOS
iOS code (PaymentCardViewModel.swift:45):
    func formatAmount(_ cents: Int) -> String {
        CurrencyFormatter.format(cents, currency: .usd)
    }
```

### 4. Fix one at a time
- Present the gap summary to the user
- Ask which gap to fix first (AskUserQuestion)
- Apply the fix, then **commit it** before moving to the next gap
- Ask the user for the next gap after each commit
- If a gap turns out to be already correct after deeper inspection, say so and move on
- Never batch multiple fixes — one fix, one commit, then next

### 5. Save results

Write the cross-check summary to `.claude/agent-memory/cross-check/<scope>.md` (e.g. `payment-card.md`, `emoji.md`):

```markdown
# Cross-Check: <scope>
Date: <ISO 8601>
Branch: <branch name>

## Fixes Applied
- #2 `formatAmount()` — added in PaymentCardViewModel.kt (commit abc123)

## False Alarms
- #3 Heart icon color — already matches Figma token after inspection

## Open Gaps
- #5 Missing animation on card expand — P1, deferred to <TICKET-XXX>

## Re-check Command
Run `/subrat:plan-parity --recheck` to re-verify open gaps.
```

## Rules

- Never commit a parity fix without user confirmation — always show the diff first.
- Do not modify iOS source files — read-only comparison only.
- Never work on more than one gap at a time; complete and confirm each before moving to the next.

Input: $ARGUMENTS
