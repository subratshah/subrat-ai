# Skill authoring

Skills are the portable capability unit. A canonical `SKILL.md` is a small entry point: explain the
outcome, the latitude a capable model has, any authority-or-harm boundary, and which references are
useful in which conditions. Aim for 50 lines or fewer; this is a review heuristic, not a validator.

Use Agent Skills frontmatter: `name` and `description` are required; `license`, `compatibility`,
`metadata`, and `allowed-tools` are optional. Keep host-specific controls out of the canonical file.

Put detailed procedures, examples, templates, host notes, and domain rubrics in focused references.
Link each reference with the condition that makes it useful. References add expertise; they do not
turn a skill into a fixed execution script.

## Repository guardrails

Before applying a skill, read applicable repository guidance (`AGENTS.md`, `CLAUDE.md`, or an
equivalent host instruction file) and honor active host hooks. They override skill defaults. Skills
must not weaken, duplicate, or invent repository policy; when guidance and a skill differ, follow the
repository rule and report the conflict only when it blocks the requested outcome.

## Portability

Keep canonical skills host-neutral and self-contained under `skills/<name>/`. Host manifests may
discover a skill, but must not own its behavior. A release is portable when every supported host can
discover the same skill body and any unavailable capability is reported honestly.

## Lifecycle

Promote a repeated, validated approach into a skill only when it has a clear trigger, a reusable
outcome, and a concise entry point. Add outcome-focused evaluation coverage and update the generated
discovery list. Retire or merge a skill when it duplicates another skill, has no current trigger, or
its behavior is better represented as an optional reference.
