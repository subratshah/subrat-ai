# Invoking Markdown artifacts from another skill

Author the user-facing or durable document directly as an `md-artifact`, then validate it before
reporting the step done. Do not require a separate Markdown source for new callers. Keep any durable
internal state in the calling skill's required store, but do not make that file the user-facing
authoring surface.

## Type by semantics

Route by what the caller produces, not by its name:

- A plan of work (execution, handoff, ticket breakdown, LLD change list) → **Plan** type.
- An investigation/spec/recommendation (feature spec, parity comparison) → **Analysis** type.
- Reusable findings about a fixed subject (diff, PR, design, test result) → **Review** type.

## Slug convention

The calling skill's short name is a **prefix** on the slug, so multiple skills can emit for the same
feature without colliding:

- `plan-execution` -> `execution-plan` (single fixed file, no dynamic name)
- `plan-handoff` -> `plan-<initiative>` (the live task plan)
- `plan-lld` -> `lld-<feature>`
- `plan-spec` -> `spec-<feature>`
- `plan-platform-parity` -> `parity-<scope>`
- `plan-ticket` -> `ticket-<parent>`
- `project-status` -> `plan-<initiative>` (the engineering plan; the `/status/` state file is separate)

## Author, then validate

1. Open `../../../references/agent-artifacts.md` and copy the chosen kind's template verbatim.
2. Write the file at `.agents/MM-DD_<initiative>/MM-DD_<type>_<slug>.md`.
3. Fill only the fields the reference defines; do not add sections.
4. Confirm field-for-field match with the reference before reporting the step done.

A validation mismatch is blocking: do not report the artifact as done or point the user at it until
the template check passes.