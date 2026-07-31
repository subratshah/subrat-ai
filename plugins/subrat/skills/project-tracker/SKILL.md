---
name: project-tracker
description: Read, initialize, or refresh a six-page initiative tracker from Jira, GitHub, Slack, and Confluence.
---

# Project tracker

Operate one initiative tracker through an explicit mode. Read
`../../references/result-contract.md`, `../../references/project-config.md`, and
`../../references/four-source-search.md`. Read `references/data-mapping.md` before rendering.

## Request

```yaml
mode: read | initialize | refresh
initiative: <name or epic key>
slug: <validated kebab-case>
sourceScope: []
artifactScope: []
mutationAuthorization: none | exact-approved-scope
```

Resolve the initiative from the explicit request, then readable tracker configuration. Ask when
neither identifies it. A selection made for this run is never persisted as a global default.
Normalize the slug to kebab-case, reject path separators and traversal, and ask before using a slug
that belongs to a different initiative.

## Modes

### `read`

- Read only `.claude/<slug>/config.md` and `.claude/<slug>/.cache/snapshot.json`.
- Report the snapshot timestamp and freshness of every configured source.
- Synthesize from cached facts only. Do not version-check, fetch, render, create, lock, or write.
- If the cache is missing, return `blocked` and suggest `project-tracker:initialize`.

### `initialize`

1. Collect the Jira, GitHub, Slack, Confluence, people, and keyword configuration.
2. Preview the config, snapshot, and these pages under `.claude/<slug>/docs/`: `status.html`,
   `tasks.html`, `open-items.html`, `memory.html`, `meetings.html`, and `config.html`.
3. Return `approval-required` until the user approves those exact paths and changes.
4. With `mutationAuthorization: exact-approved-scope`, fetch the configured sources concurrently,
   build the snapshot, render from it, validate all artifacts, and write atomically.

### `refresh`

1. Preview the source scope and require exact approval before fetching or writing.
2. Acquire `.claude/<slug>/.cache/refresh.lock/` with `scripts/refresh_lock.py`.
3. Version-check configured sources concurrently and fetch only changed content.
4. Preserve last known-good records when a source fails and mark them stale. Record a successful
   empty response as `No activity`.
5. Diff and preview the snapshot and page changes. Return `approval-required` until the artifact
   changes are approved.
6. Atomically replace the snapshot, render all six pages from that snapshot only, validate them,
   then release the lock owned by this refresh.

A fresh competing lock (younger than 30 minutes) returns the current cache and does not start a
second refresh. A stale lock requires a recovery preview and explicit confirmation before calling
`recover_stale_lock`. Never release a lock owned by another refresh.

## Snapshot and rendering

- The snapshot is the sole structured source; this skill is its sole writer.
- Normalize stable ticket, pull-request, open-item, decision, risk, meeting, memory, source, and
  configuration identifiers. Never renumber existing identifiers.
- Store durable facts and meeting recaps, never raw message dumps.
- Escape dynamic text, allow only safe HTTPS external links, and verify JSON parsing, all pages,
  internal links, unresolved tokens, and link safety.

## Fallback

Follow `../../references/tool-fallbacks.md`. Preserve cached records for an unavailable external
source. If every source is unavailable, report limitations and do not issue a health verdict. If
file or browser access is unavailable, return proposed artifact paths without claiming generation.

Return the shared result envelope with artifact paths, source evidence, freshness limitations, and
one-line delta.
