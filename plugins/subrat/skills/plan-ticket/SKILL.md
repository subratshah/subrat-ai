---
name: plan-ticket
description: >
  Break a parent Jira ticket into sized child stories and create them in Jira. This skill
  should be used when the user says "break down this ticket", "split PROJ-123 into stories",
  "plan this ticket", "create child stories for this epic", "decompose this Jira", "size and
  split this ticket", or provides a Jira ticket key/URL and asks for a breakdown. Fetches the
  ticket and any linked Confluence pages, runs a codebase gap analysis, designs a ~500-700
  line story split, shows a preview table, then creates all child stories with AC and story
  points set to Defined — after explicit user approval.
allowed-tools: [Read, Bash, Glob, Grep, Agent, mcp__plugin_atlassian_atlassian__atlassianUserInfo, mcp__plugin_atlassian_atlassian__getJiraIssue, mcp__plugin_atlassian_atlassian__getConfluencePage, mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql, mcp__plugin_atlassian_atlassian__createJiraIssue, mcp__plugin_atlassian_atlassian__editJiraIssue, mcp__plugin_atlassian_atlassian__transitionJiraIssue]
argument-hint: "<jira-ticket-key-or-url>"
---

- Project config: !`cat .claude/project-config.md 2>/dev/null || echo "No project-config.md found"`
- Current user email: !`git config user.email 2>/dev/null || echo "unknown"`

## Step 0 — Parse Input + Load Config

Extract the Jira ticket key from `$ARGUMENTS`:
- URL format: `https://<host>/browse/KAMIKAZE-351` → key = `KAMIKAZE-351`
- Bare key: `KAMIKAZE-351`

Read project-config.md and extract:
- `jira_cloud_id` (fallback: `your-org.atlassian.net`)
- `parent` or epic key (fallback: ask user)
- `labels` (fallback: `["app_redesign", "android"]`)

**Run these in parallel:**
- `atlassianUserInfo()` → get `accountId` for auto-assign
- `getJiraIssue(cloudId, issueKey, responseContentFormat: "markdown")` → full ticket details

---

## Step 1 — Fetch Requirements + iOS Reference Tickets

From the ticket description, extract:
1. **Confluence URLs** (pattern: `<host>/wiki/...` or `wiki/spaces/...`) → `getConfluencePage(cloudId, pageId, contentFormat: "markdown")` for each
2. **iOS ticket keys** (pattern: `DTSCLENG-XXXX`) → `getJiraIssue(cloudId, key)` for each found

**In parallel**, search for related iOS tickets:
```
searchJiraIssuesUsingJql(
  cloudId,
  jql: 'project = DTSCLENG AND summary ~ "<keyword>" ORDER BY created DESC',
  maxResults: 8,
  fields: ["summary", "status", "description"]
)
```
Extract `<keyword>` from the ticket summary (e.g. "analytics", "emoji", "feed redesign", "VPV").

Present the 3-5 most relevant iOS tickets with a one-line relevance note each.

---

## Step 2 — Codebase Gap Analysis

Launch an **Explore subagent** (model: haiku):

Provide it:
- The Confluence requirements body (full event/property list)
- The ticket deliverables section
- The working directory (from project-config or current dir)

Ask it to classify each requirement as:
- ✅ Already implemented — interface method exists AND is wired to call sites
- ⚠️ Partial — exists but missing new properties, event classes, or call sites
- ❌ Missing — no implementation exists at all

Ask it to group gaps by concern:
- **Event schema** (new properties on existing event data classes)
- **New methods** (new interface methods + event classes + traits + impl + NoOp)
- **VM/Composable wiring** (call sites not yet added)
- **Tests** (test classes missing or incomplete)

Return a structured gap report with file paths for each gap.

---

## Step 3 — Design Story Breakdown

Using the gap analysis groups, design 2-4 stories.

**Story design rules:**
- **Bundle src + tests** per concern by default (separate test story only if user explicitly requests)
- **~500-700 lines** per PR (rough estimates: 1 method ≈ 8 lines, 1 event class ≈ 25 lines, 1 test ≈ 20 lines)
- **Prefer independent** stories — minimize blocking dependencies
- **Description = Context + Deliverables only** — NO Acceptance Criteria section
- **AC = bullet list** — goes into `customfield_12533` (ADF) during transition, not description

For each story, draft:
- Summary: `[AND] <verb phrase> (src)` or `[AND] <verb phrase> + tests`
- Description: `## Context\n...\n\n## Deliverables\n- ...\n- ...`
- AC bullet list (5-10 items)
- Story points (1=tiny, 2=small, 3=medium, 5=large, 8=very large)

Present the breakdown as a table and **wait for explicit approval**:

```
Here's the breakdown plan:

| # | Summary | ~Lines | SP | Dependencies |
|---|---|---|---|---|
| 1 | [AND] Wire card VM analytics (src) | ~480 | 5 | None |
| 2 | [AND] Add 13 emoji tracker methods (src) | ~510 | 5 | None |
| 3 | [AND] Analytics unit tests | ~490 | 3 | #1 + #2 |

Reply "go" to create all tickets, or tell me what to change.
```

Do not proceed until the user replies affirmatively.

---

## Step 4 — Create Stories (Sequential)

For each story in order (sequential — do not parallelize to avoid Jira rate limits):

### 4a. Create the issue
```
createJiraIssue(
  cloudId: "<from-config>",
  projectKey: "<from-ticket-key>",
  issueTypeName: "Story",
  summary: "<story-summary>",
  parent: "<epic-key-from-config>",
  description: "<markdown: Context + Deliverables only — NO 'Acceptance Criteria' section>",
  contentFormat: "markdown",
  additional_fields: {
    "customfield_10333": <story-points>,
    "labels": <labels-from-config>
  }
)
```

### 4b. Assign to current user
```
editJiraIssue(
  cloudId, issueIdOrKey: "<new-key>",
  fields: { "assignee": { "accountId": "<current-user-accountId>" } }
)
```

### 4c. Transition to Defined with AC in ADF format

The Defined transition (ID `11`) requires `customfield_12533` (AC) to be non-empty — pass it inside the transition's `fields` parameter, not as a separate `editJiraIssue` call. Sending AC after the transition will fail because the field is required at transition time.

AC must be in ADF format (not markdown). Use this structure:
```json
{
  "type": "doc",
  "version": 1,
  "content": [{
    "type": "bulletList",
    "content": [
      {
        "type": "listItem",
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": "<ac item text>"}]}]
      }
    ]
  }]
}
```

Call:
```
transitionJiraIssue(
  cloudId, issueIdOrKey: "<new-key>",
  transition: { "id": "11" },
  fields: {
    "customfield_12533": <ac-adf-object>
  }
)
```

If the transition fails with "Please fill in the Acceptance Criteria field", verify AC is non-empty and in valid ADF format.

---

## Step 5 — Report

After all stories are created, print a summary:

```
✅ Created N stories under <epic-key>:

| Ticket | Summary | SP | Status |
|---|---|---|---|
| KAMIKAZE-388 | [AND] ... | 5 | Defined |
| KAMIKAZE-389 | [AND] ... | 5 | Defined |

Assignee: Subrat Shah
iOS references: DTSCLENG-1600, DTSCLENG-1774

⚠️  Out of scope for these stories (flag for separate tickets):
- <event or feature that was excluded>
```

---

## Reference: Jira Field IDs

| Field | Jira Field ID | Notes |
|---|---|---|
| Story Points | `customfield_10333` | Integer |
| Acceptance Criteria | `customfield_12533` | ADF format only — never markdown |
| Defined transition | ID `11` | Requires AC to be non-empty; pass inside transition `fields` |
| Labels | `labels` | Array of strings |
| Assignee | `assignee.accountId` | Use `atlassianUserInfo()` to get current user |
| Parent (Epic) | `parent` | Pass as `{ "key": "KAMIKAZE-329" }` or just the key string |

## Reference: AC ADF Template

Minimal valid ADF for a bullet-list AC (replace `<text>` entries):

```json
{
  "type": "doc",
  "version": 1,
  "content": [{
    "type": "bulletList",
    "content": [
      {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Acceptance criterion 1"}]}]},
      {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Acceptance criterion 2"}]}]}
    ]
  }]
}
```

## Rules

- Never create Jira tickets without showing the user a full preview of all tickets and getting explicit confirmation.
- Never set tickets to Defined status without user approval.
- Never guess Acceptance Criteria or story points when requirements are unclear — ask.

Input: $ARGUMENTS
