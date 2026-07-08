# Four-Source Parallel Fetch

Referenced by: `daily-standup`, `project-status`.

Both skills pull data from Jira, Confluence, Slack, and GitHub. This file describes the shared scaffold — tool choice, concurrency rule, and de-duplication logic. Each skill supplies its own queries and lookback window.

---

## Concurrency rule

Fire all four source fetches in a single message so they run concurrently. Do not serialize them — the results are independent and waiting for one before starting the next adds unnecessary latency.

---

## Tool mapping per source

### Jira

Use `mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql` for structured queries where you know the JQL (assignee, status, date range).

Use `mcp__plugin_atlassian_atlassian__search` (Rovo Search) for keyword/initiative-based searches where JQL is not appropriate.

Read `jira_cloud_id` from `.claude/project-config.md`; default to `your-org.atlassian.net` if absent.

### Confluence

Use `mcp__plugin_atlassian_atlassian__search` with a CQL fragment or keyword, filtered to `type = page` and scoped by `lastmodified` date. Use the same `jira_cloud_id` value — Confluence and Jira share the Atlassian cloud instance.

If no results are returned, skip silently (do not surface an error).

### Slack

Use `mcp__plugin_slack_slack__slack_search_public` with an `after:<YYYY-MM-DD>` modifier to restrict to the lookback window. For any result with `reply_count > 0` or that is itself a reply, call `slack_read_thread` to get full context.

### GitHub

Use the `gh` CLI via Bash. Common patterns:

```bash
# PRs authored by the current user
gh pr list --author "@me" --state all --limit 20 \
  --json number,title,state,url,updatedAt,reviews,mergedAt \
  | jq --arg since "LOOKBACK_DATE" '[.[] | select(.updatedAt >= $since)]'

# PRs reviewed by the current user
gh search prs --reviewed-by "@me" --sort updated --limit 10 \
  --json number,title,url,updatedAt,state \
  | jq --arg since "LOOKBACK_DATE" '[.[] | select(.updatedAt >= $since)]'

# Initiative keyword search (for status tracking)
gh pr list --state all --search "<keywords>" \
  --json number,title,state,url,updatedAt,mergedAt
gh issue list --search "<keywords>" \
  --json number,title,state,url,updatedAt
```

GitHub org and repo are auto-detected from `git remote get-url origin` — never stored in config.

---

## De-duplication

After all four sources return results, merge items that represent the same unit of work:

1. **Jira key is the canonical ID.** If a GitHub PR description or Slack message mentions a Jira key, collapse into one bullet attributed to the Jira ticket.
2. **No Jira key?** Use the GitHub PR number as the identifier.
3. **Slack-only** discussions get their own bullet only when they represent substantive work (decision, blocker, announcement) — not casual chat.

Filter all results to the lookback window before de-duplicating.
