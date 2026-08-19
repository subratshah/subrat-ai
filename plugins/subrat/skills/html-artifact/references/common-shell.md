# Common artifact shell

Every HTML artifact uses the same structural shell, regardless of whether it is a digest,
inspect surface, or wireframe. The content module may vary; navigation and page framing do not.

```html
<div class="artifact-shell">
  <aside class="artifact-sidebar" aria-label="Page navigation">
    <p class="eyebrow">Artifact type</p>
    <h1 class="rail-title">Short title</h1>
    <nav class="artifact-index" aria-label="On this page">
      <ol class="toc"><li><a href="#section-id" data-target="section-id"><span class="dot" aria-hidden="true"></span><span class="label">Section title</span></a></li></ol>
    </nav>
    <div class="artifact-submit">
      <button class="primary" type="button" data-submit>Send / copy feedback</button>
      <p class="note">Copies the compact payload before callback delivery.</p>
      <p class="status" data-status role="status"></p>
    </div>
  </aside>
  <main class="artifact-main">
    <header class="artifact-hero">...</header>
    <div class="artifact-grid"><article id="section-id" class="artifact-card">...</article></div>
  </main>
</div>
```

- Keep the main canvas bounded to the `--workbench` width (`1180px`) on wide screens; collapse the
  rail above the content below 900px. Keep the page index in a scrollable `.artifact-index` so Send
  stays reachable on short viewports.
- The sidebar contains a visible “On this page” index with one link per major section and stable targets.
  Give each link `data-target="<section id>"`; `inspect-app.js` keys its scroll-spy and rail state dots
  off that attribute, and silently does nothing without it.
- Use `.artifact-grid` for repeated sections. It renders two cards per row; use `wide` only when needed.
- Use kind-specific classes inside this shell; they are content modules, not alternate page frames.
- Set `data-artifact="<absolute generated file path>"` on `<body>`, and `data-kind` when a helper
  cannot infer the kind. `submit-handler.js` reads them in its single `artifactEnvelope(kind, data)`
  helper — the one place any collector fills the payload envelope; without `data-artifact` it falls
  back to the document title, which no receiver check can match.
- Keep shared tokens, typography, focus states, responsive collapse, and print rules from `theme.css`.
- Every generated artifact keeps one Send / copy CTA at the bottom of the left sidebar. It uses
  `submitToAgent` or the digest equivalent, so the same compact payload is copied before callback
  delivery and remains available when callback delivery fails.
