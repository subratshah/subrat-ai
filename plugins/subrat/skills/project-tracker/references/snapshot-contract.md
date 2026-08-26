# Snapshot and rendering contract

The schema-v2 snapshot is the sole structured source and this skill is its sole writer. Preserve
stable ticket, PR, open-item, decision, risk, meeting, memory, source, and configuration IDs.
Retain `task_entry_ids` and `config_entry_ids` so IDs survive state and ordering changes; backfill
before importing historical records and mint IDs only after each priority group's maximum.

Every renderable record in `tickets`, `prs`, `open_items`, `decisions`, `risks`, `meetings`,
`memory`, `changelog`, and `config_entries` needs one valid source (`github`, `slack`, `jira`, or
`confluence`), non-empty `source_ref`, safe canonical `source_url` when supplied, RFC 3339
`source_timestamp`, available `author`, and non-empty evidence-backed `summary`. Keep generation,
fetch, evidence, and config-verification timestamps distinct. Legacy snapshots are display-only:
fall back to legacy fields and mark remaining gaps unavailable; initialize/refresh must backfill
source evidence before writing schema-v2.

Store durable facts and meeting recaps, not raw message dumps. Render source attribution once in
each card header; show `Summary`, optional `Author`, `Timestamp`, then collection metadata. Keep
full RFC 3339 in `<time datetime>` and display `DD-Mmm`.

Render exactly four linked status callouts: Blocked; Open (`open + at_risk + fyi`); In Progress; and
Done (`done + resolved`). Each filters `tasks.html` by its sole status and canonical completed rows
must preserve Done parity. Copy authoritative CSS, JS, theme, and SVG assets unchanged. Escape
dynamic text, allow safe HTTPS links only, and validate JSON, pages, links, tokens, provenance,
timestamps, row uniqueness, status parity, filtering hooks, icons, and approved remote favicon URLs:

Every rendered tracker contains `tracker/config.md` as the single canonical configuration file,
stored beside the six HTML pages.

```sh
python3 scripts/validate_tracker.py \
  --snapshot <snapshot.json> \
  --tracker <tracker-dir> \
  --config <tracker-dir>/config.md
```
