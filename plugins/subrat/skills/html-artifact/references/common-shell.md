# Common artifact shell

Every HTML artifact uses the same structural shell, regardless of whether it is a digest,
inspect surface, or wireframe. The content module may vary; navigation and page framing do not.

```html
<div class="artifact-shell">
  <aside class="artifact-sidebar" aria-label="Page navigation">
    <p class="eyebrow">Artifact type</p>
    <h1 class="rail-title">Short title</h1>
    <nav class="artifact-index" aria-label="On this page">
      <ol class="toc"><li><a href="#section-id"><span class="dot" aria-hidden="true"></span><span class="label">Section title</span></a></li></ol>
    </nav>
  </aside>
  <main class="artifact-main">
    <header class="artifact-hero">...</header>
    <div class="artifact-grid"><article id="section-id" class="artifact-card">...</article></div>
  </main>
</div>
```

- Keep the main canvas bounded to 1720px on wide screens; collapse the rail above the content below 900px.
- The sidebar contains a visible “On this page” index with one link per major section and stable targets.
- Use `.artifact-grid` for repeated sections. It renders two cards per row; use `wide` only when needed.
- Use kind-specific classes inside this shell; they are content modules, not alternate page frames.
- Keep shared tokens, typography, focus states, responsive collapse, and print rules from `theme.css`.
- A read-only page may omit Send controls, but never omit the navigation shell or index.
