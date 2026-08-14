# Inspect artifacts

Use when the user's next move is a set of choices, positions, weights, or edits that a page captures
better than chat. Before writing the artifact, run the receiver pre-flight in
[the submit pipeline](submit-pipeline.md) and inject the returned URL verbatim as
`window.__SUBRAT_SUBMIT_URL__`; without one, the same artifact falls back to clipboard paste-back.

Inline [`../assets/submit-handler.js`](../assets/submit-handler.js) inside a `<script>` block and
give the page exactly one Submit control that calls `submitToAgent(payload)`.

## Output foundation

Use the shared shell contract in [common-shell](common-shell.md). Use the canonical
`.artifact-shell`, `.artifact-sidebar`, `.artifact-index`, `.artifact-main`, and `.artifact-card`
classes; retain `.shell`, `.sidebar`, and `.card` only as compatibility classes for the shared
inspect helper.

- Write one self-contained `.html` file as
  `.agents/.tmp/<initiative>/MM-DD_inspect_<slug>.html`. Inline CSS and JS, no build step, no CDN, no remote fonts,
  images, or scripts.
- Build DOM with `textContent` and `createElement`; never assign `innerHTML` from a variable,
  source text, or user input.
- No `localStorage`, `sessionStorage`, `IndexedDB`, or any network call other than the submit POST.
  State lives in memory; Submit is the persistence step.
- Use the shared inspect shell in `../assets/theme.css`: a two-column `.artifact-shell` with a sticky
  left `.artifact-sidebar` page index and one `.artifact-main` column. Emit one `.toc` entry per section, keep every
  section as `<article class="artifact-card card" id="s{n}" data-title="…">`, and reuse `.chip`, `.note-wrap`,
  `.filter-group`, `.pill`, and `.submitbar` rather than inventing controls. Define colors, type,
  and spacing once in `:root`, meet WCAG AA on body text, give every control a visible focus state,
  and stay legible when printed. The stylesheet already handles the sub-900px collapse.
- Inline [`../assets/inspect-app.js`](../assets/inspect-app.js) when the artifact is a sequence of
  reviewable sections; it wires scroll-spy, the rail state dots, per-section decisions, and Submit
  against the markup contract above. Write bespoke logic only for kinds it does not cover.
- Convey status by label or shape as well as color. Use real `<table>`, `<pre><code>`, and inline
  `<svg>` so values stay selectable.
- Size SVG shapes to their labels, or wrap variable-length text in `<foreignObject>`; plain `<text>`
  does not wrap.
- Show a last-updated timestamp on artifacts a user may revisit.

## Interaction rules

- Exactly one Submit control per artifact. No parallel "copy as prompt" button, and no direct
  `navigator.clipboard.writeText` call — use `submitToAgent` or `copyToClipboard` so the fallback
  chain stays intact.
- The artifact opens pre-populated with what the user already provided, and it must be usable
  without a submit: reading it should carry value on its own.
- Keep destructive controls out. An artifact edits its own in-memory model, never repository files.

## Artifact kinds

| Kind | Use when | Submitted data |
|---|---|---|
| `mind-map` | branching exploration, hypotheses, concept structure | node tree with parents and labels |
| `board` | staged or grouped items the user reorders | columns with ordered item IDs |
| `checklist` | test passes, release or review steps | per-item state and notes |
| `matrix` | weighted comparison of named candidates | criteria, weights, scores, chosen option |
| `playground` | tuning numeric or enum parameters | final parameter values |
| `editor` | one-off structured text or config editing | edited document and changed fields |

Pick the closest kind, set it as `kind` in the payload, and shape `data` to the row above so the
originating task can consume the result without guessing.
