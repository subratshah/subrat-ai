# Data → page mapping

The contract between fetched source data and rendered HTML. Keeps SKILL.md lean — read this
before generating any page.

## Status vocabulary (shared across all pages)

| status | color | chip class | meaning |
|---|---|---|---|
| `blocked` | red | `chip blocked` | stuck on someone/something external |
| `open` | amber | `chip open` | not started / unresolved |
| `in_progress` | blue (accent) | `chip in_progress` | actively being worked |
| `done` / `resolved` | green (signal) | `chip done` / `chip resolved` | finished — `done` for tasks, `resolved` for open-items |
| `at_risk` | orange | `chip at_risk` | on track but flagged |
| `fyi` | purple | `chip fyi` | informational only (e.g. config.html source-type tags) |

Never invent a new status value — every row's `data-status` must be one of the seven values above so
`app.js`'s filter buttons and `style.css`'s chip/filter-tab color rules apply without edits.

## ID prefix per page (the cross-ref backbone)

- `tasks.html` → `T<group>.<n>` — `T0.x` P0/urgent, `T1.x` high, `T2.x` medium, `T3.x`
  initiative-level. Group = priority, derived from Jira priority field / PR urgency labels. A
  task item that's PR-only (no Jira key, e.g. a standalone review comment) still gets a
  `T<group>.<n>` id; that id is stored in `snapshot.json`'s `prs[].id` field — exactly like a
  ticket's id lives in `tickets[].id` — and persists across syncs, never renumbered.
- `open-items.html` → `O<section>.<n>` — one number per divider section (`O1.x` cross-team asks,
  `O2.x` reviewer questions, `O3.x` design/product opens, `O4.x` eng decisions in flight).
- `memory.html` → `M<n>` (flat, monotonically increasing) or `M<n>.<m>` for closely related
  sub-facts discovered in the same sync.
- `status.html` → re-surfaces canonical items with an `s-` prefix on the DOM id
  (e.g. `id="s-T0.4"`) so the same T-id can appear on two pages without a duplicate DOM id; the
  visible id text links back to the canonical page (`<a href="tasks.html#T0.4">T0.4</a>`).
- `config.html` → `G1..` GitHub, `S1..` Slack, `J1..` Jira, `C1..` Confluence — one id per
  configured source-of-truth entry (a repo, a channel, an epic, a space/page). These assignments
  live in `snapshot.json`'s `config_entry_ids` map, keyed by a local id built from the source
  (`jira:<epic>`, `github:<owner/repo>`, `slack:<channel-id>`, `confluence:<space>:<page-id>`)
  mapping to the display id (`J1`/`G1`/`S1`/`C1`) — not re-derived from `config.md`'s list
  position each render, since that would let reordering/removing a source silently renumber the
  rest. New sources get new ids appended; existing ones never change.

IDs are assigned once and kept stable across re-syncs (an item that was `T1.2` stays `T1.2` even
if its status changes) — mint new ids only for genuinely new items, never renumber existing ones.
Persist task identity assignments in `snapshot.json.task_entry_ids`, keyed by canonical provider
identity such as `github:<owner>/<repo>:issue:<number>` or `github:<owner>/<repo>:pull:<number>`.
Keep completed records in `tickets`/`prs`; changing lifecycle status never removes their canonical
record or changes its ID. New records append after the highest suffix in their original priority
group, and missing priority defaults conservatively to T2.

## Entry-row shape (tasks.html / open-items.html / status.html)

```html
<div class="entries-grid">
  <div class="entry-row" data-status="blocked" data-source="github" id="T0.4">
    <span class="chevron"></span>
    <span class="entry-id">T0.4</span>
    <span class="entry-title">Kiruba review: queries.graphql feature-team slug for @hidden</span>
    <a class="entry-src" data-source-icon="github" href="https://github.com/OWNER/REPO/pull/123#discussion_r456" target="_blank" rel="noopener">#123</a>
    <span class="chip blocked">Blocked</span>
  </div>
  <div class="entry-body">
    <div class="bullet">Summary: One-line evidence-backed description of the item.</div>
    <div class="bullet">Author: Author Name</div>
    <div class="bullet">Timestamp: <time datetime="2026-07-31T09:15:00Z">31-Jul</time></div>
    <div class="bullet">Owner: <name></div>
    <div class="bullet"><a href="open-items.html#O2.1">#O2.1</a> — cross-ref if relevant.</div>
  </div>
</div>
```

Every card header contains exactly one `.entry-src` carrying `data-source-icon` matching the
record's `source`. Render it as a safe HTTPS `<a>` when `source_url` exists, otherwise as a
non-interactive `<span>`. For GitHub, show only the first issue/PR/project number (`#123`); for
Slack, show only the first channel (`#channel-name`) when attribution mentions multiple channels.
Repository-only config records without an item number retain the repository name. Never use a
generic `Source`, `Issue`, `PR`, or provider-only label. This keeps attribution in one place and
distinguishes Jira from Confluence without guessing from a shared hostname.
Card details never repeat `Source:`. They render `Summary:`, optional `Author:`, and `Timestamp:`
in that order. Include `Author:` only when the snapshot contains an evidence-backed author; omit
the whole line otherwise. Keep `source_timestamp` unchanged in `<time datetime="...">` and show
its date as `DD-Mmm` using a three-letter English month abbreviation (for example, `03-Aug`).
`data-source` is always one of `github`/`slack`/`jira`/`confluence`/`office` — a ticket is always
`jira`, a PR is always `github`; an `open_items[]` entry varies by where it originated. `office`
covers Outlook/Microsoft 365 email evidence. Disclosure and
filtering behavior are handled entirely by `assets/app.js` — never add a per-page `<script>`.
At load, `app.js` replaces the visual chevron with a native full-row disclosure button, including
an item-specific accessible name, `aria-expanded`, and an `aria-controls` link to the body. Every
expandable row has exactly one non-empty `.chevron`, `.entry-id`, and `.entry-title`. Source and
cross-reference links remain independently operable and never toggle the disclosure. Keep each
row directly followed by its `.entry-body` so this relationship stays valid.

## Memory entry shape (memory.html — shared expandable card pattern)

```html
<div class="entries-grid">
  <div class="entry-row" data-status="fyi" data-source="slack" id="M14">
    <span class="chevron"></span><span class="entry-id">M14</span>
    <span class="entry-title">One-line durable fact headline</span>
    <a class="entry-src" data-source-icon="slack" href="https://.enterprise.slack.com/archives/CHANNEL/MESSAGE">#channel-name</a>
    <span class="chip fyi">Fact</span>
  </div>
  <div class="entry-body">
    <div class="bullet">Summary: One-sentence durable-fact abstract.</div>
    <div class="bullet">Author: Author Name</div>
    <div class="bullet">Timestamp: <time datetime="2026-07-31T09:15:00Z">31-Jul</time></div>
    <div class="bullet">Full write-up point one.</div>
    <div class="bullet">Full write-up point two.</div>
  </div>
</div>
```

The leading metadata bullets are `Summary:`, optional `Author:`, and `Timestamp:` in that order.
The header names the source channel and the details do not repeat it. Memory omits the Source
filter because its records are durable facts, but per-entry header attribution remains required.
Derive the channel and author from fetched message/PR metadata — never fabricate either.

Add `expanded` to the newest 1-2 fact rows on each generation so the dashboard opens with the
latest context visible; older facts stay collapsed. **Merge, never overwrite** — memory accumulates
across syncs; re-running the skill must not delete or renumber prior `M`-ids.

## Config entry shape (config.html)

One entry-row-style block per `snapshot.json.config_entries[]` record (`G/S/J/C` ids). Its body
starts with `Summary:`, optional `Author:`, and `Timestamp (last verified):`, followed by "what to
filter on" detail. Config records normally omit Author because a repository/channel configuration
has no single author. Source appears only in the card header. Plain `.bullet-list` blocks hold the
keyword list and people roster. The records render the canonical tracker-local `config.md` while
`config_entry_ids` preserves stable IDs (see below).

## Page-by-page content rules

- **tasks.html** — Jira epic children + gated PRs (a PR counts only if it references an
  epic-child Jira key in its title/branch/body — do not include unrelated PRs from the repo).
  Group entries under `.sechead` dividers by `T0`/`T1`/`T2`/`T3`. Filter tabs (same unified set as
  open-items.html — see below): `blocked / open,at_risk,fyi / in_progress / done,resolved`.
- **open-items.html** — things blocked on *someone else's* action (cross-team asks, PR-reviewer
  questions still awaiting reply, design/product questions, eng decisions in flight). Never
  duplicate a tasks.html item here — if an item is genuinely both, it belongs on whichever side
  currently blocks progress. Filter tabs (same unified set as tasks.html):
  `blocked / open,at_risk,fyi / in_progress / done,resolved`.
- **memory.html** — durable facts that don't expire when a ticket closes (architecture decisions,
  confirmed API behavior, historical context), rendered with the same expandable card pattern as
  Tasks and Meetings. Not a task, not a to-do — if it would go stale when a PR merges, it belongs
  in tasks.html instead. Render `<h2 class="sechead" id="facts">Durable Facts</h2>` immediately
  before the grid and only `<a href="#facts">Durable Facts</a>` in the static outline.
- **meetings.html** — deduped recaps rendered as chronological expandable `.entry-row` /
  `.entry-body` pairs. Use `id="section-<n>"`, the meeting date as `.entry-id`, its title as
  `.entry-title`, and a purple `chip fyi` labelled `Recap` (or `RCA` / `QA` where clearer).
  Place the concise recap bullets in `.entry-body`, with the same `Summary:`, optional `Author:`,
  and `Timestamp:` prefix used by Memory; use the standard Status filter set. Render
  `<h2 class="sechead" id="meeting-recaps">Meeting recaps</h2>` immediately before the grid and
  only `<a href="#meeting-recaps">Meeting recaps</a>` in the static outline.
- **status.html** — landing page. `.tilegrid` contains exactly four filter-aligned stat cards in
  order: `Blocked`, `Open`, `In Progress`, `Done`. Derive them from raw
  `snapshot.json.counts_by_status`: Blocked = `blocked`; Open = `open + at_risk + fyi`; In
  Progress = `in_progress`; Done = `done + resolved`. Give each tile its matching
  `blocked`/`open`/`in_progress`/`done` class so the shared stylesheet applies the corresponding
  subtle background, border, and text color. Each tile is a native link with the corresponding
  `data-status-filter` value (`blocked`, `open,at_risk,fyi`, `in_progress`, or `done,resolved`), an
  accessible action/count label, and an exact `tasks.html?status=...` destination containing no
  other query or fragment. Activating it navigates to Tasks, where the matching sidebar Status
  filter is active and every other facet is cleared. Retain canonical completed task records so
  the Done destination renders the same count as its tile. Follow with a **curated** re-surfaced list (only `blocked`/`at_risk` +
  open P0 items, `s-`-prefixed, linking to the canonical page), and the changelog (from the
  snapshot diff — added/removed/status-changed since last sync). Never enumerate the full item
  list here — that's what tasks.html/open-items.html are for. Resolve every `s-<id>` row from its
  canonical snapshot record and render identical title, status, source, source reference, source
  timestamp, and summary values. Split multi-provider changelog events into one record per source.
- **config.html** — the canonical tracker-local `config.md` manifest, rendered as entry rows and grouped by source type. It is the single configuration source and resides beside the six HTML pages.

Status filter-section markup (`{{FILTER_SECTION}}`; required on every page — `assets/app.js`
wires click handlers off `.filter-tab` + `data-filter`, `style.css` styles `.active`):

```html
<div>
  <div class="sidebar-label sidebar-filter-label">Status <button class="filter-reset" data-reset-facet="status" aria-label="Clear Status filter" title="Reset Status filter">↺</button></div>
  <div class="sidebar-filters" id="filter-tabs" data-facet="status">
    <button class="filter-tab" data-filter="blocked"><span class="filter-icon status-icon" aria-hidden="true">✕</span>Blocked</button>
    <button class="filter-tab" data-filter="open,at_risk,fyi"><span class="filter-icon status-icon" aria-hidden="true">○</span>Open</button>
    <button class="filter-tab" data-filter="in_progress"><span class="filter-icon status-icon" aria-hidden="true">◐</span>In Progress</button>
    <button class="filter-tab" data-filter="done,resolved"><span class="filter-icon status-icon" aria-hidden="true">✓</span>Done</button>
  </div>
</div>
```

On a fresh URL with no facet query state, no status filter is selected and every row is visible.
The ↺ control beside Status clears that facet. Every page shares this unified list — the exact
four buttons, in this fixed order: `blocked / open,at_risk,fyi / in_progress / done,resolved`.
Combined values match any underlying status. A page whose data never populates a value shows zero
rows when clicked; do not prune the list per page.

## Source filter tab markup (status/tasks/open-items only)

A second, independent `{{SOURCE_FILTER_SECTION}}` — GitHub / Slack / Jira / Confluence / Office — appears
above the Status group on status.html, tasks.html, and open-items.html. Memory, Meetings, and
Config omit the entire Source group. Its container carries `data-facet="source"` (the Status
container carries `data-facet="status"`) so `assets/app.js` can select the matching row attribute:

```html
<div>
  <div class="sidebar-label sidebar-filter-label">Source <button class="filter-reset" data-reset-facet="source" aria-label="Clear Source filter" title="Reset Source filter">↺</button></div>
  <div class="sidebar-filters" id="source-filter-tabs" data-facet="source">
    <button class="filter-tab" data-filter="github"><span class="filter-icon" aria-hidden="true"></span>GitHub</button>
    <button class="filter-tab" data-filter="slack"><span class="filter-icon" aria-hidden="true"></span>Slack</button>
    <button class="filter-tab" data-filter="jira"><span class="filter-icon" aria-hidden="true"></span>Jira</button>
    <button class="filter-tab" data-filter="confluence"><span class="filter-icon" aria-hidden="true"></span>Confluence</button>
    <button class="filter-tab" data-filter="office"><span class="filter-icon" aria-hidden="true"></span>Office</button>
  </div>
</div>
```

On a fresh URL with no facet query state, no Source filter is selected. Button order is always
**GitHub, Slack, Jira, Confluence, Office** — fixed, not alphabetical, and not pruned to sources
present. `office` covers Outlook/Microsoft 365 email evidence and reuses the `source-microsoft.svg`
icon. Source and Status combine via **AND**; e.g. Blocked + Jira shows only blocked Jira records.

Navigation icons and Jira/Confluence/Microsoft source icons are local SVGs in `assets/icons/`,
copied to `tracker/icons/` on render. Navigation uses ordinary CSS background images—not masks—so
the icons render in Zed Preview; theme-aware filters keep them muted normally and white for the
active view. GitHub and Slack intentionally use their former Google S2
favicon URLs through `--icon-github` and `--icon-slack`; those two exact HTTPS URLs are the only
remote CSS assets allowed. Source headers use `data-source-icon`, and Jira and Confluence remain
visually distinct.

## Filter state and feedback

- The shell renders exactly one `.filter-results[role="status"]`, one `[data-filter-empty]`, and
  one `[data-clear-filters]` action on every page. Counts refer to `.entry-row` records, not tiles
  or static prose.
- Active facets are encoded as exact `status` and `source` query parameters. `app.js` propagates
  them to same-directory tracker `.html` links while preserving fragments. Values that do not
  exactly match a fixed filter button are ignored.
- A carried Source parameter is retained but ignored on Memory, Meetings, and Config because those
  pages omit the Source facet; it becomes active again on a page that supports Source filtering.
- Direct entry-row fragments override conflicting active filters so canonical cross-references
  always reveal and expand their target.
- A zero-match result shows the shared empty state and Clear filters action; per-facet ↺ controls
  clear only their own query parameter.

## Section and outline contract

- Every row-bearing group has one `.sechead[id]` before its `.entries-grid`. Static
  `{{OUTLINE_ITEMS}}` contains only links to those section headings, in content order; never emit
  an entry-row link in the generated HTML.
- `app.js` generates item-level links only for the active section and hides details/sections that
  do not match the current filters.
- Required section IDs are Tasks `T0`/`T1`/`T2`/`T3` when present; Open Items `O1`–`O4`; Status
  `tiles`/`resurfaced`/`changelog`; Memory `facts`; Meetings `meeting-recaps`; Config
  `github`/`slack`/`jira`/`confluence`/`people`.

## `tracker/config.md` manifest shape (data-source registry)

```markdown
---
initiative: <name>
slug: <slug>
purpose: data-source manifest for project-tracker (machine/skill-consumed, not prose)
last_updated: <date>
---

## Jira
- Epic: <KEY> — <one-line description>
- Project: <KEY>, JQL override (optional): `<jql>`
- Keywords: `<kw1>`, `<kw2>`

## GitHub
- `<owner>/<repo>` — branch `<branch>` (optional PR filter: only PRs referencing an epic-child key)

## Slack
- `#<channel>` — `<channel-id>` — <purpose>
- Search keywords: `<kw1>`, `<kw2>`

## Confluence
- Space `<KEY>` page `<id>` (<title>)

## People
- <name> — <role>
```

## `snapshot.json` shape

Rendering reads exclusively from `snapshot.json` — never re-derive HTML content by re-fetching
mid-render. Fetch → normalize → write `snapshot.json` → render is a strict pipeline; rendering
never talks to Jira/GitHub/Slack/Confluence directly. The authoritative schema-v2 provenance
contract is in SKILL.md under "Snapshot and rendering".
