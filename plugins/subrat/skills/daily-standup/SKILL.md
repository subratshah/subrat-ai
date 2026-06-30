---
name: daily-standup
description: >
  Generate a daily standup (Done / Doing / Blockers) by pulling from Jira, GitHub, Slack,
  and Confluence. Use when the user asks for their standup, daily update, morning update,
  or pastes a standup thread link. Also trigger on "good morning", "what did I work on
  yesterday", "what did I do today", "write up my day", "help me write my standup",
  "dm update", "write my update", "what have I been working on", "draft my standup",
  or sharing a standup channel URL. Trigger even if the user just says "standup" alone.
allowed-tools: [Bash, Read, Agent, PushNotification, CronCreate, CronDelete, mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql, mcp__plugin_atlassian_atlassian__atlassianUserInfo, mcp__plugin_atlassian_atlassian__searchConfluenceUsingCql, mcp__plugin_slack_slack__slack_search_public, mcp__plugin_slack_slack__slack_read_user_profile, mcp__plugin_slack_slack__slack_read_channel, mcp__plugin_slack_slack__slack_send_message]
argument-hint: "[--post] [--dry-run] [--schedule] [--unschedule <job-id>]"
---

## Goal

Produce a concise standup draft that honestly represents work across Jira, GitHub, Slack,
and Confluence — without duplication and with clear blocker signals. Then offer to post
it directly to the team standup thread.

---

## Step 0 — Load config (lazy)

**Auto-detect GitHub org and repo:**
```bash
git remote get-url origin 2>/dev/null
```
Parse to extract `GITHUB_ORG` and `GITHUB_REPO` (SSH or HTTPS format).
If not a GitHub URL, ask: "What is your GitHub repo URL?" — save nothing, just use for this session.

**Read `.claude/project-config.md`.** For each missing field, ask and save before continuing:

- `jira_project_key` missing → ask: "What is your Jira project key? (e.g. KAMIKAZE)"
- `slack_standup_channel_id` missing → ask: "What is your Slack standup channel ID? (right-click channel → View details → scroll to bottom)"

After collecting any missing value, append it to `.claude/project-config.md`:
- If the file doesn't exist, create it with the value under `## Required`
- If it exists, append the new key under the appropriate section

---

## Step 1 — Identity (run all three in parallel)

1. `slack_read_user_profile` (no user_id) → capture `user_id` and `display_name`.
2. `mcp__plugin_atlassian_atlassian__atlassianUserInfo` → capture Jira `accountId`.
3. `gh api user --jq '.login'` via Bash → capture GitHub username.

Compute the lookback window:
- Default: 3 calendar days (catches Monday → Friday work).
- `LOOKBACK_DATE` = today minus 3 days, formatted `YYYY-MM-DD`.

---

## Step 2 — Parallel data fetch (all four sources in one turn)

Fetch from all four sources in parallel as described in `references/four-source-search.md`.

The standup-specific queries to use:

### Slack
```
slack_search_public(query="from:<@SLACK_USER_ID> after:LOOKBACK_DATE", limit=20)
```

### Jira
Two JQL queries via `searchJiraIssuesUsingJql`. Read `jira_cloud_id` from `.claude/project-config.md` (default `your-org.atlassian.net`).
Request fields: `key`, `summary`, `status`, `issuetype`, `updated`, `comment`.

```jql
assignee = currentUser() AND updated >= -3d ORDER BY updated DESC
```
```jql
assignee = currentUser() AND status = "In Progress"
```

### GitHub
Standard PR author + reviewer queries from `references/four-source-search.md`, using `LOOKBACK_DATE`.

### Confluence
```
searchConfluenceUsingCql(
  cloudId=<jira_cloud_id>,
  cql="contributor = currentUser() AND lastmodified >= \"LOOKBACK_DATE\" ORDER BY lastmodified DESC"
)
```

---

## Step 3 — Synthesise

### Cross-reference and de-duplicate

Merge same unit of work appearing across sources into one bullet:
1. **Jira key is the canonical ID**. If a GitHub PR or Slack message mentions a Jira key, collapse into one bullet.
2. **No Jira key?** Use the GitHub PR number as the identifier.
3. **Slack-only** discussions get a bullet only if they represent substantive work.

### Bucket assignment

| Bucket | Signals |
|--------|---------|
| **Done** | Jira status Done/Closed/Resolved · GitHub PR merged · Slack: "merged", "shipped" |
| **Doing** | Jira status In Progress · GitHub PR open with recent activity |
| **Blockers** | Jira status Blocked · PR with "changes requested" and no new commits · Unanswered Slack question >4h |

An item appears in one bucket only. If signals conflict, trust the most recent.

---

## Step 3.5 — Notify (after synthesis, before presenting)

Once Done / Doing / Blockers are finalized, fire a notification so the user knows their standup is ready before they see the draft:

```
PushNotification(
  message="Standup ready — Done: <N items>, Doing: <M items>, Blockers: <K items>",
  status="proactive"
)
```

Use the actual counts from the synthesis above (e.g. "Done: 2 items, Doing: 1 item, Blockers: 0"). Then proceed to formatting.

---

## Step 4 — Format

Format the output per `references/slack-formatting.md`.

No header or date line — start directly with `**Done:**`. `PROJECT_KEY` and `REPO` come from the project config loaded in Step 0.

Output shape:

```
**Done:**
• <https://<jira_cloud_id>/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <summary> (<https://github.com/GITHUB_ORG/GITHUB_REPO/pull/NNN|PR #NNN> — merged)

**Doing:**
• <https://<jira_cloud_id>/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <summary> (<https://github.com/GITHUB_ORG/GITHUB_REPO/pull/NNN|PR #NNN> — in review)

**Blockers:**
• <https://<jira_cloud_id>/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <description> — waiting on <@SLACK_USER_ID|name> _(Slack)_
```

---

## Step 5 — Present and post

### Flag handling
- `--post` — skip the prompt and post directly after generating
- `--dry-run` — generate only, do not offer to post

### Flow

1. Show the draft to the user.
2. Unless `--post` was passed, ask:
   > "Here's your standup. What would you like to do?"
   > - **Post it** — I'll send it to your standup channel thread
   > - **Copy it** — I'll format it as plain text for easy copying
3. If posting: read the standup channel: `slack_read_channel(channel_id=STANDUP_CHANNEL_ID, limit=5)`.
   Use the most recent message as the thread target.
   Tell the user: _"Found today's standup thread (posted at HH:MM). Post there?"_
4. Only after confirmation:
   ```
   slack_send_message(
     channel_id=STANDUP_CHANNEL_ID,
     thread_ts="<most_recent_message_ts>",
     message="<formatted standup>"
   )
   ```

### Scheduling flags

#### `--schedule`

If the user invokes the skill with `--schedule`, create a recurring cron job that posts the standup automatically each weekday morning:

```
CronCreate(
  cron="0 9 * * 1-5",
  prompt="/subrat:daily-standup --post",
  recurring=true
)
```

Confirm the job ID returned by CronCreate: _"Scheduled — job ID: `<id>`. Your standup will be generated and posted Mon–Fri at 9 AM. Recurring jobs auto-expire after 7 days; re-run `--schedule` to renew."_

#### `--unschedule <job-id>`

If the user invokes the skill with `--unschedule <job-id>`, cancel the scheduled job:

```
CronDelete(id=<job-id>)
```

Confirm: _"Cancelled — standup schedule `<job-id>` removed."_

> **Note:** Recurring jobs created with `CronCreate(recurring=true)` auto-expire after 7 days. Re-run `/subrat:daily-standup --schedule` before expiry to renew.

---

### Plain text format (for "Copy it")

Strip all markdown and Slack link syntax:

```
Done:
• PROJ-123: Summary (PR #42 — merged)

Doing:
• PROJ-124: Summary (PR #43 — in review)

Blockers:
• None
```

---

## Rules

- Never post to Slack without explicit user confirmation unless `--post` was passed as an argument.
- Never fabricate work items — only report what was actually found in Jira, GitHub, Slack, or Confluence.
- Always de-duplicate by Jira key before bucketing; a work item appears in exactly one bucket.
- If all four sources return empty results, say so — do not invent activity from memory.
