# Wireframes

Use for low-fidelity UI structure and flow exploration before implementation: screen hierarchy,
content grouping, navigation, responsive structure, and a small set of interaction states.

## Wireframe construction

- Do not create production source files, a component library, or a second artifact for the same
  request.
- Use semantic HTML, visible labels, keyboard-accessible controls, visible focus states, responsive
  layout, and an honest empty/loading/error state when the requested flow needs one.

## Fidelity boundary

A wireframe is intentionally unfinished. Optimize for deciding *what goes where* and *how the user
moves through the flow*, not for visual polish.

- Use a restrained structural palette, simple borders, whitespace, labels, and clear state markers.
- Prefer representative placeholder content over brand artwork, remote images, custom fonts, or
  production-ready visual treatments.
- Show only the screens, regions, and states needed to answer the stated question.
- Use bounded in-memory interactions such as tab changes, disclosure, drawer open/close, screen or
  flow switching, and selected states. Do not simulate backend behavior or pretend data is live.
- Keep copy and controls explicit about illustrative status when realistic content could be mistaken
  for production data.
- Do not claim production readiness, final visual design, design-system compliance, or implementation
  authorization. A wireframe review is a design input, not a source edit approval.

## Structure and accessibility

- Start with a short framing header: the flow being explored, the decision to make, and the states
  included.
- Use a clear primary canvas with optional supporting notes or flow legend. Do not frame the entire
  document as a fake browser or application shell; window chrome is allowed only around the embedded
  wireframe surface.
- Use real headings, landmarks, buttons, links, form labels, fieldsets, tables, and lists where they
  describe the proposed UI. Pair color or icons with text and state attributes.
- Make the smallest responsive layout credible: define what stacks, scrolls, collapses, or remains
  visible at narrow widths. Do not add unrelated responsive variants.
- Avoid decorative animation and interaction that does not answer the wireframe's decision question.

## Feedback contract

Return only changed annotations, selected flow/state choices, and general feedback. Use this
envelope:

```js
{
  skill: 'html-artifact',
  kind: 'wireframe',
  artifact: '<absolute generated file path>',
  version: 1,
  data: {
    selections: [{ id: 'mobile-nav', label: 'Mobile navigation', value: 'bottom-tabs' }],
    annotations: [{ id: 'checkout-summary', text: 'Keep totals visible while scrolling.' }],
    generalFeedback: 'Prefer the compact layout for the first implementation.'
  }
}
```

A wireframe may inform a later plan; it does not itself authorize implementation, commits,
publication, or external writes.

## References

The low-fidelity boundary is informed by [plannotator/effective-html](https://github.com/plannotator/effective-html),
especially its `html-wireframe` distinction from higher-fidelity prototypes. It is a design reference
only; do not fetch or copy its runtime assets or introduce a dependency.
