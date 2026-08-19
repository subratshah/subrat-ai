# Design foundation

Use these as design references, not runtime dependencies:

- [Using Claude Code: The unreasonable effectiveness of HTML](https://claude.com/blog/using-claude-code-the-unreasonable-effectiveness-of-html)
- [f-labs agent-html-skills](https://github.com/f-labs-io/agent-html-skills/tree/main/plugins/html-skills)
- [plannotator effective-html](https://github.com/plannotator/effective-html) — especially its low-fidelity `html-wireframe` boundary from higher-fidelity prototypes

This skill ships one digest shell, one inspect surface, and one low-fidelity wireframe surface:

- `assets/theme.css` — the shared digest shell. Warm paper (`--paper:#faf8f5`), near-black ink,
  a single terracotta accent (`--accent:#e48a68`), Georgia display headings over Arial body, one
  700px measure. Its layout is one two-column page frame shared by every kind: a sticky left rail
  holding the page index (`.toc`, one entry per section, with scroll-spy `aria-current` and a state
  dot that picks up the section's decision color) and a single reading column. `.digest`,
  `.artifact-shell`, and the legacy `.shell` are three names for that one implementation — they
  differ only in canvas width, so a layout fix lands on all three at once. It also carries the
  inspect vocabulary every kind shares — `.chip` decision buttons, `.note-wrap` inputs,
  `.filter-group`, `.pill`, and the sticky `.submitbar`. Digests and inspect artifacts both use it,
  so a reader learns the navigation once.

The rail is `--rail` (288px) wide and the reading canvas is capped per kind (`--canvas`, up to
`--workbench` for wide surfaces). When the viewport gets short the rail's index scrolls on its own
so the submit control stays pinned and reachable. Under the narrow breakpoint the frame collapses:
the rail becomes a short index above the content and the reading column goes full width. Printing
drops the rail and all controls and leaves the document.

Keep the same color tokens, typography, spacing, cards, focus states, responsive collapse, and
print rules within each system. Adapt layout to the content (report, comparison, timeline, review,
or explainer) without creating a new visual language per document.

References are inspiration only: do not fetch remote CSS, fonts, JavaScript,
images, or templates into generated artifacts.
