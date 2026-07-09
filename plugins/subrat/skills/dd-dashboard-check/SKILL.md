---
name: dd-dashboard-check
description: Analyse any Datadog dashboard health — reads the dashboard's widgets, runs current (24h) vs baseline (7-14d) comparisons, and outputs a ✅/⚠️/🔴 health card with deltas. Pass a dashboard URL or omit to reuse the last one. Use when checking ramp health, release stability, or any monitored feature.
argument-hint: "[dashboard-url] [--baseline <Nd>] [--slack <channel-id>]"
allowed-tools: [mcp__plugin_datadog_mcp__get_datadog_dashboard, mcp__plugin_datadog_mcp__aggregate_rum_events, mcp__plugin_datadog_mcp__aggregate_spans, mcp__plugin_datadog_mcp__get_datadog_metric, mcp__plugin_slack_slack__slack_send_message, Bash]
---

## Goal

Read any Datadog dashboard, extract its widget queries and thresholds, compare current (last 24h) vs baseline (7-14d ago), and output a structured health card. Generic — works for RUM, APM, or metric dashboards.

---

## Prerequisite

This skill requires the Datadog MCP server (`plugin:datadog:mcp`) to be connected. Before Step 1,
verify the Datadog tools (e.g. `get_datadog_dashboard`) are available. If they are not — rather
than failing partway through with a confusing tool-not-found error — stop immediately and tell the
user clearly: "The Datadog MCP server isn't connected. Please connect/authorize it (see the
`datadog:ddsetup` skill) before running this again."

---

## Step 1 — Resolve Dashboard

Parse arguments:
- If a URL is passed (contains `/dashboard/`): extract dashboard ID from path segment and hostname as site
- If a bare ID is passed (no `/`): use it directly, default site to `app.datadoghq.com`
- If no argument: `cat ~/.subrat/last-dd-dashboard 2>/dev/null` → format is `<site>/<id>`
- If still nothing: ask "Which Datadog dashboard URL should I analyse?"

Parse `--baseline <Nd>` if provided (e.g. `--baseline 21d`) — default is `14d`.
Parse `--slack <channel-id>` if provided — store for Step 5.

---

## Step 2 — Read Dashboard

Call `get_datadog_dashboard` with the resolved dashboard ID, `include_widgets=true`.

From the response, extract:
- `title` — dashboard name for output header
- `template_variables` — note any env/app/version filters and their defaults
- For each widget (including nested widgets inside group widgets):
  - Parent group `title` (use as section header; "Ungrouped" if top-level)
  - Widget `title`
  - All `queries` entries: capture `data_source`, `search.query`, `compute` (aggregation + metric), `group_by`
  - `conditional_formats` on `query_value` widgets: extract green/yellow/red thresholds and comparators
  - Widget `type` (`query_value`, `timeseries`, `query_table` — only compare `query_value` widgets; skip pure timeseries)

Build a list of **comparable widgets**: those with `type: query_value` that have at least one `queries` entry. These are the ones with scalar values that can be compared current vs baseline.

---

## Step 3 — Run Comparisons in Parallel

For each comparable widget, identify the primary data source and run both windows simultaneously:

**Current window**: `from=now-24h`, `to=now`
**Baseline window**: `from=now-{baseline}`, `to=now-{baseline/2}` (e.g. `now-14d` to `now-7d`)

**RUM widgets** (`data_source: rum`):
- Use `aggregate_rum_events` with the widget's `search.query`, `compute` (aggregation + field), and `group_by`
- If the widget formula involves two queries (e.g. `100 - (q1/q2)*100`): run both sub-queries and compute the formula client-side

**Metric widgets** (`data_source: metrics`):
- Use `get_datadog_metric` with `response_format=scalar` and the widget's raw query string

**APM/trace widgets** (`data_source: trace_search`):
- Use `aggregate_spans` with the widget's filters and compute

If a widget's query is too complex to replicate (e.g. multi-step formulas with >2 sub-queries), note it as "— (complex formula)" and skip the comparison.

---

## Step 4 — Score and Format

For each widget with both current and baseline values:

**Apply thresholds** (from `conditional_formats` if present):
- Match comparator (`>`, `>=`, `<`, `<=`) and value against current result
- Status emoji: ✅ green palette, ⚠️ yellow palette, ‼️ red palette, ➖ no threshold available

**Compute delta**:
- Absolute delta: `current - baseline`
- Relative: `(current - baseline) / baseline * 100`
- Trend direction: `↑` = worsened (moved toward red), `↓` = improved, `↔` = flat (<0.1pp / <1fps / <5% relative)
- Bold current AND baseline values when Status is ‼️ or ⚠️

**Output format**:
```
── <Dashboard Title> — Health Check ─────────────────────────────
  Current: last 24h  |  Baseline: <baseline window>
  Dashboard: <full URL>

Computed metrics:
| Metric | Current (24h) | Baseline (7-14d) | Trend | Status |
|---|---|---|---|---|
| Crash-Free Views | 99.964% | 99.966% | ↔ flat | ✅ |
| Error-Free Views | **88.88%** | **86.41%** | ↑ +2.5pp | ‼️ |
| Frozen-Frame-Free | **94.42%** | **94.41%** | ↔ flat | ‼️ |
| Long-Task-Free | **48.36%** | **51.10%** | ↑ -2.7pp | ‼️ |
| Network Error-Free | **97.86%** | **97.94%** | ↔ flat | ‼️ |
| Avg FPS | 54.87fps | 55.41fps | ↑ -0.5fps | ⚠️ |
| P95 Load Time | **761ms** | **611ms** | ↑ +24.6% | ‼️ |
| Crash-Free Sessions | 99.785% | — | — | ✅ |

── Final Verdict ─────────────────────────────────────────────────
  <2-sentence plain-English summary: overall health signal and the
   one metric that moved most significantly vs baseline, if any>
```

Group widgets by their dashboard section. Render one table per group, or a single merged table if the dashboard has no groups. Skip timeseries-only widgets (no scalar to compare).

---

## Step 5 — Confirm What to Share

Before posting to Slack or handing the result to the user, ask what they want to share:
- **Full metrics report** — the complete health card from Step 4, as-is (all groups, every metric, thresholds, verdict).
- **Ramp readout** — a condensed, Slack-ready summary framed around overall stability. Leads with
  the headline (no significant change / regression detected), describes the delta vs. the
  comparison window in plain language, and does NOT enumerate individual red/yellow metrics by
  name or value unless the verdict is that the ramp itself caused a NEW regression — a metric
  that was already red/flat across earlier comparison windows is described as "stable" or folded
  into "no significant change," not called out.

Ask via a direct question (or `AskUserQuestion` if available) with these two options. Generate the
chosen format:
- **Full metrics report** → reuse Step 4's table + verdict verbatim.
- **Ramp readout** → draft a short paragraph (3-5 sentences), matching the tone of prior team
  updates in the target channel (short, direct, plain-English) — headline first, what's flat,
  any genuine ramp-caused delta, then a one-line bottom-line on whether the ramp should continue.

Carry the chosen output into Step 6 (Slack post) and Step 7's confirmation. If `--slack` was not
passed, just present the chosen format to the user in chat.

---

## Step 6 — Post to Slack (optional)

If `--slack <channel-id>` was passed, post the output chosen in Step 5 (full metrics report or
ramp readout — not necessarily the raw Step 4 table) using the Slack MCP tool:

```
slack_send_message(
  channel_id="<channel-id>",
  message="<CHOSEN_OUTPUT>"
)
```

Pass `CHOSEN_OUTPUT` as-is (multi-line, with its own quotes/backticks) — the MCP tool call takes
it as a normal string parameter, so there is no manual JSON-escaping step to get wrong. Do not
hand-build a JSON payload or shell out via `curl`/`Bash` for this. If the call fails, print the
error but do not fail the skill.

---

## Step 7 — Persist Last Dashboard

```bash
mkdir -p ~/.subrat
echo "<site>/<dashboard-id>" > ~/.subrat/last-dd-dashboard
```

Confirm to the user: "Dashboard saved as default — next run of `/subrat:dd-dashboard-check` will reuse `<id>`."

---

## Examples

```
/subrat:dd-dashboard-check https://.datadoghq.com/dashboard/qcg-tj2-ad2
/subrat:dd-dashboard-check                          # reuse last dashboard
/subrat:dd-dashboard-check https://app.datadoghq.com/dashboard/abc-123 --baseline 21d
/subrat:dd-dashboard-check https://.datadoghq.com/dashboard/qcg-tj2-ad2 --slack D088R69KJTT
```
