# Conversation workbench layout

Reusable rules for warm agent-to-user HTML digests. This reference is self-contained;
generated demos are optional examples and are not dependencies.

## Layout

- Use a bounded desktop workbench canvas of `var(--workbench)` (`1180px`) by default. At that width a
  `.wide` card spans ~1104px and a regular card ~538px, so a `.wide` card is always genuinely wider
  than a regular one. Never cap `.wide` with its own `max-width`: that inverts the two and strands
  empty space to the right. Bound the prose inside it with `--measure` instead — including prose
  nested in `<details>` or a callout — so tables, code and comparison panes can still use the full span.
- Wider layouts are opt-in only when the content clearly benefits.
- Keep generous spacing, clear borders, and flexible columns without empty decorative structure.
- Keep the left sidebar for orientation: short context, page index, general feedback, status, and Send at the bottom.
- Use a warm paper/panel palette, serif display headings, sans body text, and mono metadata.

## Composition

- Lead with “What matters” and a concise summary.
- Use one visual thesis and the smallest fitting module: window, flow, comparison, code/diff, callout, or editor.
- Keep plan decisions and execution items visible. Only supporting evidence may use disclosure.
- Use bordered surfaces for meaningful comparisons, not decoration.
- Use inline SVG for abstract relationships; real images only as evidence.
- Avoid decorative motion and fake browser shells.

## Width choices

- Reading: narrow prose-first measure.
- Balanced: moderate content width.
- Bounded Workbench: default, `var(--workbench)` = `1180px`.
- Expansive/Full canvas: opt-in for genuinely wide content.
