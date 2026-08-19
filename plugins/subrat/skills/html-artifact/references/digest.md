# Digests

Use for agent-to-user long-form communication that would be difficult to scan or retain in chat:
reports, specifications, investigations, comparisons, explainers, timelines, and status write-ups.
The page is read-first. It may also collect lightweight edits and answers without turning the whole
document into a form.

## Digest construction

- Inline `../assets/theme.css`, `../assets/submit-handler.js`, and
  `../assets/digest-app.js`; keep digest-specific `.digest-*` classes inside the shared shell.
- Use the warm decision-brief surface from `theme.css`: `.digest`, `.digest-sidebar`,
  `.digest-main`, `.digest-hero`, `.digest-grid`, and `.digest-card`.
  Give the rail a short orienting sentence, a page index in a `<nav class="artifact-index">` so it
  scrolls instead of pushing Send off-screen, keep the main column spacious, and use `.wide` only for
  a genuinely central conclusion. The desktop default is the bounded workbench width (`--workbench`,
  `1180px`); use a narrower prose measure only when the material is genuinely prose-first. Do not
  fall back to the older dense digest rail/cards for new digests. Mobile layout is out of scope for
  this surface.

## Make long material easy to retain

- Lead with a compact **What matters** section: conclusion, consequences, decisions needed, and
  next action. Do not merely reproduce the source introduction.
- Put supporting evidence, logs, code, exhaustive lists, and background after the summary. Use
  native `<details>` for secondary depth while keeping information necessary to understand the
  conclusion visible.
- Choose a **visual thesis** before composing (for example, trace a request, compare tradeoffs,
  review a change, or explain a decision). Let that thesis determine the page's primary visual
  module; do not add a module merely for decoration.
- Prefer the smallest fitting structure: comparison table or comparison cards for repeated fields
  and alternatives, a flow or timeline for ordered relationships, a code/diff panel for exact
  implementation details, an editor for direct manipulation, a callout for one important caveat,
  and prose for a single argument. Use at most one primary visual module per section and usually
  one to three modules in the document. Preserve evidence needed to trust the summary; compression
  must not erase uncertainty or material caveats.
- Use a navigable reading hierarchy, short sections, descriptive headings, real tables and code
  blocks, visible focus states, and print-safe rules from the shared visual foundation. Inline SVG is
  the default for abstract flows/relationships. Images are evidence only: use a real image or
  screenshot when it conveys evidence that text/SVG cannot, and never fetch remote assets.
- Apply semantic color consistently: terracotta for action/focus, olive for good/approved, and red
  for risk/blocking states. Keep blue for subject-specific meaning only; do not use color as the
  sole signal.
- The `.workbench-window`/`.workbench-chrome` treatment is allowed only around an embedded working surface such as
  code, a comparison, a flow, or an editor. It must not frame the whole artifact or become a fake
  browser shell. Code/diff panels show the smallest relevant excerpt, with a nearby callout when
  context is needed. Avoid decorative motion; native disclosure and direct controls are enough.
- Follow `references/digest-workbench-layout.md` for the locked layout rules: bounded `--workbench`
  desktop canvas, generous spacing, clear bordered surfaces, selectable layout options when width
  is a decision, direct visual comparison, and warm/calm presentation. Keep content flexible without
  adding empty structure.

## Digest feedback schema

Direct HTML remains content-shaped; the following `data-*` attributes let one shared helper collect
feedback consistently:

- An editable section uses a stable `data-feedback-section="<id>"` container with
  `data-feedback-title="<label>"`. Put the editable plain-text control inside it as
  `data-feedback-input`. Set its initial `value` to the displayed text. An explicit Edit control may
  reveal it, but the polished reading view stays primary.
- A question uses a `<fieldset data-question="<id>" data-question-label="<label>">`. Use radio
  inputs for one exclusive answer, checkboxes for independently selectable answers, and a text
  input or textarea for an open answer. Every input has `data-answer` and an associated `<label>`.
  Questions may sit beside the relevant section or in one final questions panel.
- Preselect the recommended radio answer when there is one. Do not preselect checkboxes unless the
  content already establishes those independent choices.
- Give the shared sidebar CTA `data-digest-submit` and one live region
  marked `data-digest-status`. For every editable digest, put a textarea marked
  `data-digest-general-feedback` at the bottom of `.digest-sidebar`, followed by the
  control and status. It returns `generalFeedback` only when non-empty.

The helper submits this envelope through `submitToAgent`:

```js
{
  skill: 'html-artifact',
  kind: 'digest',
  artifact: '<absolute generated file path>',
  version: 1,
  data: {
    sections: [{ id: 'finding-2', title: 'Finding 2', feedback: '...' }],
    answers: [{ id: 'rollout', label: 'Rollout', value: 'gradual' }],
    generalFeedback: 'Keep the recommendation, but simplify rollout steps.'
  }
}
```

`sections` contains only editable controls whose current value differs from the initial value.
Edits are feedback for the agent to interpret, not instructions to replace source text. `answers`
contains only answered questions; checkbox values are arrays. Do not resend the document body or
unchanged section text.

Receiver success or failure is shown only as a brief toast.
