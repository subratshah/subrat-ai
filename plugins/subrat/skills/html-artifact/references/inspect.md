# Inspect artifacts

Use when the user's next move is a set of choices, positions, weights, or edits that a page captures
better than chat.

## Output foundation

Retain `.shell`, `.sidebar`, and `.card` only as compatibility classes for the shared inspect helper.
Emit each review target as `<article class="artifact-card card" id="s{n}" data-title="…">` and
reuse `.chip`, `.note-wrap`, `.filter-group`, and `.pill` rather than inventing controls. Define
colors, type, and spacing once in `:root`, meet WCAG AA on body text, give every
control a visible focus state, and stay legible when printed.
- Inline [`../assets/inspect-app.js`](../assets/inspect-app.js) when the artifact is a sequence of
  reviewable sections; it wires scroll-spy, the rail state dots, per-section decisions, and Submit
  against the markup contract above. Write bespoke logic only for kinds it does not cover.
- Convey status by label or shape as well as color. Use real `<table>`, `<pre><code>`, and inline
  `<svg>` so values stay selectable; size SVG shapes to their labels or wrap variable-length text
  in `<foreignObject>`.

## Interaction rules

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
originating task can consume the result without guessing. `inspect-app.js` reads it from
`<body data-kind="…">` and falls back to `inspect`.
