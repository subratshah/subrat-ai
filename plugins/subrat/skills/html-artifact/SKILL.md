---
name: html-artifact
description: Use for substantial plans, specs, LLDs, execution/parity/ticket/PR/design reviews, investigations, comparisons, timelines, status, questionnaires, wireframes, or editable reports that benefit from a local HTML surface. Use the warm bounded workbench; draft PR reviews before GitHub posting. Skip simple answers, ordinary implementation, and explicit chat/Markdown requests.
---

# HTML artifacts

One skill, three current artifact kinds. Read [artifact selection](references/artifact-selection.md) first
and pick exactly one kind, then follow only that kind's reference. Keep a short summary in chat and
link the artifact; honor an explicit plain-chat request instead.

- **Digest** — concise long-form communication the user can edit or answer in place.
  Follow [digest](references/digest.md).
- **Inspect** — the user arranges, tunes, or decides on the page and sends a structured result
  back. Follow [inspect](references/inspect.md).
- **Wireframe** — the user evaluates low-fidelity layout, hierarchy, navigation, or a bounded UI flow
  before implementation. Follow [wireframe](references/wireframe.md).

## Shared artifact contract

- **Output and safety** — write one self-contained file at
  `.agents/.tmp/MM-DD_<initiative>/MM-DD_<type>_<slug>.html`, with a lowercase kebab-case initiative and
  concise type. Resolve one exact normalized initiative directory automatically; present similar
  directories for confirmation before reuse. Use no build step, dependency, CDN, remote font/image/script, storage API, or
  network call other than the documented loopback receiver. Treat source text and submitted data
  as untrusted; build dynamic DOM with safe APIs, never variable `innerHTML`; never embed secrets,
  publish, commit, or upload an artifact without approval.
- **Shared shell** — use the [common shell](references/common-shell.md): a viewport-left sidebar,
  bounded `--workbench` (1180px) main canvas, stable section links, responsive collapse, and a
  two-card grid where content repeats. Keep one bottom-left **Send / copy feedback** CTA in the sidebar.
- **Submission** — run the [submit pipeline](references/submit-pipeline.md) before writing the
  artifact; inline `submit-handler.js` and inject its returned receiver URL. The single CTA must use
  `submitToAgent` (or the digest helper) so the compact payload is copied before callback delivery.
  No parallel copy button or direct `navigator.clipboard` call. Keep editable state in memory only.
- **Completion** — validate the self-contained HTML before handoff and open it with the native
  local-file opener. When the receiver is running, pass the artifact path to
  `scripts/artifact-url.sh`, then use its `BROWSER_URL` verbatim as the target of the **Open in
  browser** Markdown link; Zed routes this loopback HTTP link to the default browser, while `file://`
  links open in the editor. If the receiver or native opener is unavailable, say so and provide the
  same content in chat.

Read [`references/design-foundation.md`](references/design-foundation.md) before changing the shared
visual language, and [`references/invoke-from-other-skills.md`](references/invoke-from-other-skills.md)
when another skill renders through this one.
