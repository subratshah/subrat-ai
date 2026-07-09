---
name: plan-artifact
description: Turn a plan or set of options into an interactive HTML artifact the user annotates in-browser, then read their feedback back on your next turn — closes the plan-review loop without leaving the browser or retyping comments as chat text. Use for planning-heavy asks — architecture option comparisons, UI/UX trade-off discussions, multi-choice decisions with pros/cons, "which approach should we take" questions, or any plan with 2+ distinct options worth annotating individually. Trigger on "lay out the options as something I can comment on", "make this plan interactive", "let me annotate the plan", "turn this into something I can mark up", "show me the trade-offs so I can react to each one". Do NOT use for a simple single-path plan with no real decision points — write that as normal plan-mode text instead.
allowed-tools: [Write, Bash, Read]
argument-hint: "[plan or options description]"
---

# Plan Artifact

Render a plan as a self-contained interactive HTML file instead of markdown, so the user can drop inline comments on individual sections/options, and you can read those comments back next turn. This is a two-turn loop: **generate → user annotates in browser → you read feedback → revise**.

## When to use this skill

Use when the plan has real decision points worth reacting to individually:
- Architecture options ("do we go with approach A, B, or C")
- UI/UX comparisons (multiple layout or flow directions)
- Multi-choice trade-off discussions (buy vs. build, sync vs. async, etc.)

Skip it for a single-path plan with no branching choices — just write that as normal plan-mode text. Don't reach for this skill just because a plan is long; reach for it because a plan has parts a human would want to react to individually rather than approve/reject wholesale.

## Feedback mechanism (v1 — the one mechanism, no ambiguity)

**Copy-and-paste back into chat.** This is the only mechanism in v1. Do not offer alternatives or leave it open-ended in the generated HTML.

1. Every annotation the user adds is kept in an in-memory array and mirrored to `localStorage` (so it survives an accidental reload of the same file).
2. A single **"Copy feedback JSON"** button serializes that array to the clipboard as JSON (same clipboard pattern as the `playground` skill).
3. The page's on-page instructions tell the user, verbatim: *"Click 'Copy feedback JSON', then paste it back into chat."*
4. On your next turn, you do **not** poll any file. You wait for the user to paste the JSON (or summarize it) into chat, then parse it and act on it.

Do not implement a `download` flow (requires a manual save dialog every time) and do not implement a feedback-file write-back (a static HTML file cannot write to disk, and asking the user to "save to this exact path" is unreliable across browsers/OSes). Paste-back is the only reliable zero-setup option — use it exclusively.

## How to generate the HTML

1. Pick a slug from the plan topic (kebab-case, short).
2. Find the next free index for that slug under `.claude/plan-artifacts/` (start at `1`).
3. Write the file to `.claude/plan-artifacts/<slug>-<n>.html` with `Write`. Create the directory first if needed (`mkdir -p .claude/plan-artifacts`).
4. Structure the content to fit what the plan actually is — don't force every plan into the same shape:
   - A short heading + one-paragraph framing at the top (no comment affordance needed here).
   - Each option as its own **card** (heading, description, pros/cons list) — one comment affordance per card.
   - If comparing structured attributes across options, add a **comparison table** — one comment affordance per row.
   - Any freestanding paragraph that represents a distinct claim or recommendation also gets its own comment affordance.
5. Every annotatable unit needs a stable `id` and a small "💬 Comment" button next to it. Clicking it toggles a tiny inline `<textarea>` + "Add" button under that unit. Submitting appends `{ targetId, targetLabel, text, timestamp }` to the in-memory array, mirrors to `localStorage`, and shows a small "✓ noted" tag on that unit (don't hide the button — allow multiple comments per unit).
6. Inline all CSS and JS in the one file. No external fonts, no CDNs, no build step.
   - Dark theme: dark background (`#14161a`-ish), light text (`#e8e8ea`-ish), one accent color for buttons/links.
   - System font stack for body text (`-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`), monospace stack for any code/config snippets.
   - Clear typographic hierarchy: page title > option/card headings > body text > meta text. Generous spacing, not cramped.
   - Option cards get a visible border/background so they read as distinct, comparable units.
7. Put the **"Copy feedback JSON"** button in a small fixed footer bar, always visible while scrolling, with the on-page instruction text next to it: *"Click Copy, then paste the result back into chat."* Add a live counter of how many comments have been added so the user knows there's something to copy.
8. Open it: `open .claude/plan-artifacts/<slug>-<n>.html`.

## Minimal template shape

```html
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  :root { --bg:#14161a; --panel:#1c1f26; --text:#e8e8ea; --muted:#9a9ea6; --accent:#6ea8fe; --border:#2a2e37; }
  body { background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; margin:0; padding:32px 24px 96px; line-height:1.5; }
  h1 { font-size:1.6rem; margin-bottom:4px; }
  .framing { color:var(--muted); max-width:64ch; margin-bottom:32px; }
  .card { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:20px; margin-bottom:20px; }
  .card h2 { margin-top:0; font-size:1.1rem; }
  .comment-btn { background:none; border:1px solid var(--border); color:var(--muted); border-radius:6px; padding:2px 10px; font-size:0.8rem; cursor:pointer; }
  .comment-box { display:none; margin-top:10px; }
  .comment-box textarea { width:100%; box-sizing:border-box; background:#10121600; background:#0f1115; color:var(--text); border:1px solid var(--border); border-radius:6px; padding:8px; font-family:inherit; }
  .noted { color:var(--accent); font-size:0.75rem; margin-left:8px; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  td, th { border:1px solid var(--border); padding:8px 10px; text-align:left; }
  .footer { position:fixed; bottom:0; left:0; right:0; background:var(--panel); border-top:1px solid var(--border); padding:12px 24px; display:flex; align-items:center; gap:12px; }
  .footer button { background:var(--accent); color:#0b0d10; border:none; border-radius:6px; padding:8px 16px; font-weight:600; cursor:pointer; }
  .footer .hint { color:var(--muted); font-size:0.85rem; }
</style>
</head>
<body>
  <h1>&lt;plan title&gt;</h1>
  <p class="framing">&lt;one paragraph framing&gt;</p>

  <div class="card" id="opt-a">
    <h2>Option A: &lt;name&gt; <button class="comment-btn" onclick="toggleBox('opt-a')">💬 Comment</button></h2>
    <p>&lt;description, pros/cons&gt;</p>
    <div class="comment-box" id="box-opt-a">
      <textarea id="ta-opt-a" rows="2" placeholder="Your note on Option A..."></textarea>
      <button class="comment-btn" onclick="addComment('opt-a','Option A')">Add</button>
    </div>
  </div>

  <!-- repeat per option / row / paragraph -->

  <div class="footer">
    <button onclick="copyFeedback()">Copy feedback JSON</button>
    <span class="hint">Click Copy, then paste the result back into chat. (<span id="count">0</span> comments)</span>
  </div>

<script>
  const KEY = 'plan-artifact-feedback';
  let feedback = JSON.parse(localStorage.getItem(KEY) || '[]');
  updateCount();

  function toggleBox(id) {
    const box = document.getElementById('box-' + id);
    box.style.display = box.style.display === 'block' ? 'none' : 'block';
  }

  function addComment(id, label) {
    const ta = document.getElementById('ta-' + id);
    const text = ta.value.trim();
    if (!text) return;
    feedback.push({ targetId: id, targetLabel: label, text, timestamp: new Date().toISOString() });
    localStorage.setItem(KEY, JSON.stringify(feedback));
    ta.value = '';
    toggleBox(id);
    const card = document.getElementById(id);
    const tag = document.createElement('span');
    tag.className = 'noted';
    tag.textContent = '✓ noted';
    card.querySelector('h2').appendChild(tag);
    updateCount();
  }

  function updateCount() {
    document.getElementById('count').textContent = feedback.length;
  }

  function copyFeedback() {
    navigator.clipboard.writeText(JSON.stringify(feedback, null, 2)).then(() => {
      event.target.textContent = 'Copied!';
      setTimeout(() => { event.target.textContent = 'Copy feedback JSON'; }, 1500);
    });
  }
</script>
</body>
</html>
```

Adapt structure (cards vs. table rows vs. plain paragraphs) to the actual plan content — the template above is a shape to follow, not a fixed layout.

## Reading feedback back (next turn)

1. Do not poll a file path — there is none in v1.
2. When the user pastes the copied JSON (or a summary of it) into chat, parse each `{ targetId, targetLabel, text, timestamp }` entry.
3. Map each `targetId`/`targetLabel` back to the section of the plan it refers to, and revise that section directly — don't just acknowledge the comment, act on it.
4. If a revision is significant, regenerate a new artifact at `<slug>-<n+1>.html` rather than overwriting the old one, so the annotation history isn't lost.

## Explicitly out of scope for v1

- No client-server app, no live-reload, no websocket sync between the browser and the agent process.
- No feedback-file write-back or "save to this exact path" instructions — paste-back only.
- No design-system matching to a target app's real UI framework (Compose, SwiftUI, etc.) — this is for planning/option-comparison content, not literal UI mockups. If the user wants a mockup that matches their app's actual design system, that's a different task.
- Not wired into `plan-lld` or `plan-spec` — invoke this skill directly when a plan warrants it.

## Rules

- Always write to `.claude/plan-artifacts/`, never elsewhere.
- One HTML file per generation; never overwrite a prior artifact — increment `<n>` instead.
- Every annotatable unit must have its own comment affordance — don't lump multiple options behind one shared textarea.
- Keep the file self-contained: inline CSS/JS only, zero external requests.
- Don't claim you've "seen" the user's feedback until they've actually pasted it into chat.
