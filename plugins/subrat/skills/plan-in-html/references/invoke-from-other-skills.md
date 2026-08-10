# Invoking plan-in-html from another skill

After writing your Markdown output file, render it to a companion HTML artifact and
validate it before reporting the step done.

## Slug convention

The calling skill's short name is a **prefix** on the slug, so multiple skills can
render for the same feature without colliding:

- `plan-spec` -> `spec-<feature>`
- `plan-lld` -> `lld-<feature>`
- `plan-parity` -> `parity-<scope>`
- `plan-execution` -> `execution-plan` (single fixed file, no dynamic name needed)

## Render, then validate

```sh
python3 plugins/subrat/skills/plan-in-html/scripts/render_plan_artifact.py \
  <source.md> --output-root .agents/plan-artifacts --project <project> \
  --thread-title <thread-title> --agent <agent> --slug <prefix>-<slug>
python3 plugins/subrat/skills/plan-in-html/scripts/validate_plan_artifact.py \
  .agents/plan-artifacts/<prefix>-<slug>.html
```

Treat a validation failure as blocking: do not report the render as done, and do not
point the user at the HTML file, until `validate_plan_artifact.py` exits clean.
