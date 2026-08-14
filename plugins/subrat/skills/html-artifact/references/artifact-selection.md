# Artifact selection

Detect the kind from what the user needs to *do* with the page, not from the topic. Choose one.

| Signal in the request | Kind | Reference |
|---|---|---|
| Read, understand, digest, or respond to a long report, specification, review, investigation, comparison, explainer, timeline, or status write-up | Digest | [digest](digest.md) |
| Approve, revise, defer, accept, or comment on the numbered items of a new plan, HLD change list, diagnosis, status table, review, or meeting minutes | Digest | [digest](digest.md) |
| Arrange, reorder, score, weigh, tune, check off, or edit on the page and send the outcome back | Inspect | [inspect](inspect.md) |
| Show a low-fidelity wireframe, screen layout, navigation concept, responsive structure, or bounded UI flow before implementation | Wireframe | [wireframe](wireframe.md) |

Tie-breakers:

- Long-form output is a digest whether it is read-only or includes a few contextual
  questions. Use its editable sections only when feedback would help; do not manufacture controls.
- Only choose inspect when a structured result is genuinely needed back; a page nobody submits
  should have been a digest.
- One artifact per request. When two kinds seem to fit, produce the one the user's next action
  requires and mention the other rather than writing both.

High-fidelity prototypes, production-ready UI, and diagrams are not Wireframe requests. Route them to an appropriate specialized workflow or clarify the requested fidelity; do not silently present a polished prototype as a low-fidelity wireframe.

Skip artifacts entirely when the user asks for a direct answer, when the answer is a single simple
decision, or when the work is implementation of something already approved.
