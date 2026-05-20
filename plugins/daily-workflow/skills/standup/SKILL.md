---
name: standup
description: >
  Generate a daily standup (Done / Doing / Blockers) by pulling from all four sources:
  Jira, GitHub, Slack, and Confluence. Use when the user asks for their standup, daily
  update, morning update, or pastes a standup thread link. Also trigger when the user
  says "what did I work on yesterday", "help me write my standup", or shares a standup
  channel URL.
allowed-tools: [Bash, Read, Agent]
argument-hint: "[--post] [--dry-run]"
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

Fire all of the following in a single message so they run concurrently.

### Slack
```
slack_search_public(query="from:<@SLACK_USER_ID> after:LOOKBACK_DATE", limit=20)
```
For any result with `reply_count > 0` or that is itself a reply, call `slack_read_thread`
to get surrounding context.

### Jira
Two JQL queries via `searchJiraIssuesUsingJql` (`cloudId: "your-org.atlassian.net"`).
Request fields: `key`, `summary`, `status`, `issuetype`, `updated`, `comment`.

```jql
assignee = currentUser() AND updated >= -3d ORDER BY updated DESC
```
```jql
assignee = currentUser() AND status = "In Progress"
```

### GitHub
Via Bash using the `gh` CLI:

```bash
gh pr list --author "@me" --state all --limit 20 \
  --json number,title,state,url,updatedAt,reviews,mergedAt \
  | jq --arg since "LOOKBACK_DATE" '[.[] | select(.updatedAt >= $since)]'

gh search prs --reviewed-by "@me" --sort updated --limit 10 \
  --json number,title,url,updatedAt,state \
  | jq --arg since "LOOKBACK_DATE" '[.[] | select(.updatedAt >= $since)]'
```

### Confluence
```
searchConfluenceUsingCql(
  cloudId="your-org.atlassian.net",
  cql="contributor = currentUser() AND lastmodified >= \"LOOKBACK_DATE\" ORDER BY lastmodified DESC"
)
```
If nothing returned, skip silently.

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

## Step 4 — Format

```
**Done:**
• <https://your-org.atlassian.net/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <summary> (<https://github.com/GITHUB_ORG/GITHUB_REPO/pull/NNN|PR #NNN> — merged)

**Doing:**
• <https://your-org.atlassian.net/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <summary> (<https://github.com/GITHUB_ORG/GITHUB_REPO/pull/NNN|PR #NNN> — in review)

**Blockers:**
• <https://your-org.atlassian.net/browse/PROJECT_KEY-XXX|PROJECT_KEY-XXX>: <description> — waiting on <@SLACK_USER_ID|name> _(Slack)_
```

Where `PROJECT_KEY` and `REPO` come from the project config loaded in Step 0.

Formatting rules:
- `**Section:**` for headers (double asterisks — Slack MCP converts markdown bold).
- `•` bullet character, not `-`.
- No header or date line — start directly with `**Done:**`.
- Each bullet ≤ 15 words.
- Always hyperlink Jira keys and PR numbers.
- Always include PR state: `merged`, `in review`, `changes requested`, `approved`.
- Use `<@USERID|name>` for Slack mentions — never plain `@name`.
- If no blockers, write `None`.
- Use `_(Slack)_`, `_(Jira)_`, `_(GitHub)_` as source tags on blockers only.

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
