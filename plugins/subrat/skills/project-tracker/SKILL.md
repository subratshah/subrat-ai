---
name: project-tracker
description: Read, initialize, or refresh a six-page initiative tracker from Jira, GitHub, Slack, and Confluence.
---

# Project tracker

Read `../../references/result-contract.md`, `../../references/project-config.md`, and
`../../references/four-source-search.md`, then [the data mapping](references/data-mapping.md). Use
the explicit initiative request or readable tracker configuration; normalize its slug to kebab-case,
reject separators/traversal, and never persist a run selection as a global default. Strip the
`MM-DD_` directory prefix before matching. Resolve one `.agents/MM-DD_<slug>/` directory
automatically. If multiple exact matches exist, or a candidate contains the requested slug (or
shares two whole hyphen-separated tokens), present candidates and require an explicit choice;
never merge them.

## Modes

- **read**: Read only the resolved `.agents/MM-DD_<slug>/tracker/config.md` and
  `.agents/MM-DD_<slug>/.cache/snapshot.json`; report freshness from cached facts.
  `tracker/config.md` is the sole canonical configuration file, stored beside the six HTML pages.
  A missing cache is `blocked` and suggests initialize.
- **initialize**: Collect source configuration, preview the canonical
  `.agents/MM-DD_<slug>/tracker/config.md`, snapshot, six pages, and shared assets, then require
  exact mutation approval before concurrent fetch, schema-v2 build, render to
  `.agents/MM-DD_<slug>/tracker/`, validation, and atomic write.
- **refresh**: Preview source/artifact scope and require exact approval; render output remains
  `.agents/MM-DD_<slug>/tracker/`, including the canonical `config.md`; lock with
  `scripts/refresh_lock.py`; version-check and fetch changed sources concurrently; preserve stale
  last-known-good records; preview delta; then atomically render and validate before releasing the
  owned lock. A fresh competing lock returns cache; stale-lock recovery needs a preview and approval.

Before initializing or refreshing, read [the snapshot and rendering contract](references/snapshot-contract.md).
Follow `../../references/tool-fallbacks.md`; if every source is unavailable, report limitations
without a health verdict. Return the shared result envelope with artifact paths, evidence, freshness,
and a one-line delta.
