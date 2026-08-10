# Artifact contract

Classify checklist tasks as **Approve / Change / Defer**; design or HLD changes as **Approve /
Revise / Out of scope**; diagnosis as **Accept evidence / Needs verification / Exclude**; status as
**Acknowledge / Update / Defer**; meetings as **Confirm / Correct / Follow up**; and other sections
as **Approve / Change / Defer**.

Prefer source-authored hierarchical IDs such as `1`, `1.1`, and `2.3`; reject duplicates. Keep
execution state separate from review decisions, label generated numbers as artifact-local review
IDs, and show revision markers only for explicit `changed` and `new` source states.

Each item also carries an optional, reviewer-entered verification note (how to confirm the item is
actually done) separate from the approve/change/defer decision. It is never parsed from the source
Markdown, is not required for any decision, and is included in generated feedback text only for
items where the reviewer filled it in.

The stable `<slug>.html` has inline CSS, JavaScript, and encoded plan data; later renders atomically
replace it. It makes no external requests, includes no executable source content, defaults all items
to the approval-equivalent decision, and requires notes for changes before copying. Manual feedback
is never silently regenerated. Clipboard or storage failures leave a usable local/manual fallback.

If writing or browser access is unavailable, collect the same decisions in chat and return `partial`.
Never publish, upload, commit, share, or embed secrets in an artifact automatically.
