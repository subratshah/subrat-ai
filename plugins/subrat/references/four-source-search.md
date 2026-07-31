# Four-Source Parallel Fetch

Referenced by: `daily-standup`, `project-status`, `project-tracker:initialize`,
`project-tracker:refresh`, and `engg-manager:live-synthesis`.

Referencing workflows pull data from Jira, Confluence, Slack, and GitHub. This file defines the
shared concurrency, source selection, and de-duplication rules; each workflow supplies its own
queries and lookback window.

Cached/read modes must not use this fetch contract. An unavailable source is a failure, not an empty
result; preserve and label known cached facts when the caller owns a cache. A successful empty
response is `No activity`.

---

## Concurrency rule

Fire all four source fetches in a single message so they run concurrently. Do not serialize them — the results are independent and waiting for one before starting the next adds unnecessary latency.

---

## Source mapping

| Source | Preferred access | Fallback / follow-up | Filter |
|---|---|---|---|
| Jira | `searchJiraIssuesUsingJql` for known structured queries | `search` for keyword or initiative sweeps | Resolve `jira_cloud_id` through `project-config.md`. |
| Confluence | `search` with CQL or keywords | No result is an empty source, not an error. | `type = page`; scope by `lastmodified`; use the Jira cloud ID. |
| Slack | `slack_search_public` | Read a thread when a result has replies or is a reply. | Add `after:<YYYY-MM-DD>`. |
| GitHub | `gh pr list`, `gh search prs`, or `gh issue list` | Detect org/repo from `git remote get-url origin`; never store it in config. | Request only needed fields; filter `updatedAt` to the lookback window. |

---

## De-duplication

After all four sources return, filter to the lookback window and merge items that represent the
same unit of work:

1. **Jira key is the canonical ID.** If a GitHub PR description or Slack message mentions a Jira key, collapse into one bullet attributed to the Jira ticket.
2. **No Jira key?** Use the GitHub PR number as the identifier.
3. **Slack-only** discussions get their own bullet only when they represent substantive work (decision, blocker, announcement) — not casual chat.
