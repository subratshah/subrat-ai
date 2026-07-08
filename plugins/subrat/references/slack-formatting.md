# Slack Output Formatting

Referenced by: `daily-standup`, `project-status`.

Rules for formatting skill output that will be posted or pasted into Slack.

---

## Headers

Use `**Section:**` (double asterisks) for section headers. The Slack MCP converts markdown bold correctly; do not use `#` headings in messages.

Example: `**Done:**`, `**Doing:**`, `**Blockers:**`

## Bullets

Use the `•` character, not `-` or `*`.

Keep each bullet to 15 words or fewer.

## Hyperlinks

Use Slack's link syntax everywhere — never bare URLs, never plain ticket/PR numbers.

- Jira tickets: `<https://<jira_cloud_id>/browse/PROJ-123|PROJ-123>`
- GitHub PRs: `<https://github.com/ORG/REPO/pull/NNN|PR #NNN>`
- Confluence pages: `<https://<jira_cloud_id>/wiki/spaces/.../pages/NNN|Page title>`
- Slack channels: `<#CHANNEL_ID>` (never plain `#channel-name`)

Read `jira_cloud_id` from `.claude/project-config.md`; default to `your-org.atlassian.net` if absent.

## User mentions

Use `<@USERID|display_name>` — never plain `@name`. Obtain the user ID from `slack_read_user_profile` or from search results.

## Source tags

Append source tags on blocker bullets and cross-source references so the reader knows where the signal came from:

`_(Slack)_`, `_(Jira)_`, `_(GitHub)_`, `_(Confluence)_`

Use source tags on blockers only, not on routine done/doing bullets.

## PR state labels

When referencing a pull request, always include its current state inline:

`merged`, `in review`, `changes requested`, `approved`, `open`

## Empty sections

If a section has no items, write `None` rather than omitting the section entirely (keeps the format consistent for readers).

## Plain-text fallback

When the user asks to copy rather than post, strip all Slack link syntax and markdown:

```
Done:
• PROJ-123: Summary (PR #42 — merged)

Doing:
• PROJ-124: Summary (PR #43 — in review)

Blockers:
• None
```
