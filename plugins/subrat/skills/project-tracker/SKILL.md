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
2. Preview the config, snapshot, these pages under `.claude/<slug>/docs/`: `status.html`,
   `tasks.html`, `open-items.html`, `memory.html`, `meetings.html`, and `config.html`; and the
   shared `style.css`, `app.js`, `theme.js`, and `icons/*.svg` artifacts.
3. Return `approval-required` until the user approves those exact paths and changes.
4. With `mutationAuthorization: exact-approved-scope`, fetch the configured sources concurrently,
   build a schema-v2 snapshot, render from it, validate all artifacts, and write atomically.

### `refresh`

1. Preview the source scope and require exact approval before fetching or writing.
2. Acquire `.claude/<slug>/.cache/refresh.lock/` with `scripts/refresh_lock.py`.
3. Version-check configured sources concurrently and fetch only changed content.
4. Preserve last known-good records when a source fails and mark them stale. Record a successful
   empty response as `No activity`.
5. Migrate legacy records to the schema-v2 provenance contract below. Backfill metadata from the
   fetched source; never disguise `generated_at` as a source timestamp or invent provenance.
6. Diff and preview the snapshot, page, shared-asset, and icon changes. Return
   `approval-required` until the artifact changes are approved.
7. Atomically replace the snapshot, render all six pages from that snapshot only, copy the
   authoritative shared assets and local icons unchanged, validate them, then release the lock
   owned by this refresh.

A fresh competing lock (younger than 30 minutes) returns the current cache and does not start a
second refresh. A stale lock requires a recovery preview and explicit confirmation before calling
`recover_stale_lock`. Never release a lock owned by another refresh.

## Snapshot and rendering

- The snapshot is the sole structured source; this skill is its sole writer.
- Normalize stable ticket, pull-request, open-item, decision, risk, meeting, memory, source, and
  configuration identifiers. Never renumber existing identifiers.
- Retain `task_entry_ids`, keyed by canonical provider identity, so active and completed task IDs
  survive status changes, source reordering, and temporary disappearance. Backfill the map before
  importing historical completed records; mint new IDs only after each priority group's maximum.
- Write `schema_version: 2`. Every renderable record in `tickets`, `prs`, `open_items`, `decisions`,
  `risks`, `meetings`, `memory`, `changelog`, and `config_entries` must contain:
  - `source`: exactly one of `github`, `slack`, `jira`, or `confluence`;
  - `source_ref`: a non-empty, human-readable locator specific enough to find the evidence;
  - `source_url`: the canonical safe HTTPS permalink when the provider supplies one, otherwise
    omit it rather than inventing a URL;
  - `source_timestamp`: the evidence event/update time as RFC 3339 with an explicit timezone;
  - `author`: the provider's human-readable author name when available; omit the field when the
    provider evidence has no single defensible author rather than rendering an unknown value;
  - `summary`: a concise, non-empty, evidence-backed description distinct from the title.
- Keep `generated_at`, per-source `last_checked`/`last_fetched`, and config-entry
  `source_timestamp` semantics distinct. `generated_at` is tracker generation time; content-record
  `source_timestamp` is evidence time; a config entry uses the most recent successful verification
  time and is labelled `Timestamp (last verified)` when rendered.
- Materialize configured sources as `config_entries`; retain `config_entry_ids` solely for stable
  identifier assignment. Each configured repo, project, channel, epic, page, or space is one
  renderable config record with the same required provenance fields.
- Legacy snapshots remain readable. For display only, fall back from `summary` to `detail` or
  `change`, from `source_timestamp` to `updated_at` or `date`, and from `source_url` to `issue_url`.
  Render an unavailable marker for any remaining gap. Initialize and refresh must backfill from
  source evidence and may write only a complete schema-v2 snapshot.
- Store durable facts and meeting recaps, never raw message dumps.
- Render source attribution once in each card header, never again in card details. The header uses
  only the first GitHub item number or first Slack channel from `source_ref`, not a generic
  `Source`, `Issue`, `PR`, or provider-only label. Repository-only config cards retain their
  repository name. Render each entry body in this order: `Summary`, optional `Author`,
  `Timestamp`, then collection-specific metadata. Preserve the full RFC 3339 value in the
  `<time datetime>` attribute while displaying its date as `DD-Mmm` (for example, `03-Aug`). Re-surfaced
  `status.html` rows inherit canonical author and provenance rather than copying another record.
- Render exactly four Status callouts aligned with the filter groups: Blocked, Open
  (`open + at_risk + fyi`), In Progress, and Done (`done + resolved`). Apply the matching subtle
  semantic color treatment to each callout. Render them as native links carrying the matching
  `data-status-filter` value and an accessible action/count label. Each link navigates to
  `tasks.html` with only the corresponding Status query parameter, clearing every other facet.
  Retain canonical completed records so the Done destination renders the same count as its tile.
- Copy `assets/style.css`, `assets/app.js`, `assets/theme.js`, and every `assets/icons/*.svg` into
  the rendered docs as approved artifacts. Asset byte drift is an artifact delta even when the
  snapshot is unchanged; generated pages must never inline or fork these shared files.
- Escape dynamic text, allow only safe HTTPS external links, and verify JSON parsing, all pages,
  internal links, unresolved tokens, link safety, schema-v2 metadata completeness, RFC 3339
  timestamps, canonical row uniqueness, status-page parity, section-only static outlines,
  filter-feedback hooks, icon completeness, and a remote-CSS allowlist limited to the approved
  GitHub and Slack favicon URLs. Run
  `python3 scripts/validate_tracker.py --snapshot <snapshot.json> --docs <docs-dir>` after render.

## Fallback

Follow `../../references/tool-fallbacks.md`. Preserve cached records for an unavailable external
source. If every source is unavailable, report limitations and do not issue a health verdict. If
file or browser access is unavailable, return proposed artifact paths without claiming generation.

Return the shared result envelope with artifact paths, source evidence, freshness limitations, and
one-line delta.
