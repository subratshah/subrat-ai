# Invoking digests from another skill

Author the user-facing plan/spec/review/analysis directly as a self-contained digest and
validate it before reporting the step done. Do not require a Markdown source for new callers.
Keep any durable internal state in the calling skill's required store, but do not make that file the
user-facing authoring surface.

## Slug convention

The calling skill's short name is a **prefix** on the slug, so multiple skills can
render for the same feature without colliding:

- `plan-spec` -> `spec-<feature>`
- `plan-lld` -> `lld-<feature>`
- `plan-platform-parity` -> `parity-<scope>`
- `plan-execution` -> `execution-plan` (single fixed file, no dynamic name needed)
- `plan-ticket` -> `ticket-<parent>` preview before Jira writes
- `pr-review` -> `pr-review-<id>` draft before GitHub posting

## Author, then validate

```sh
Use `digest.md`, inline the shared `digest-app.js` and `submit-handler.js`, and write the
self-contained file under the digest output root.
```

Run the `submit-pipeline.md` pre-flight first and pass its loopback URL through `--submit-url` so the
digest's Send control can round-trip to this session. If the receiver is unavailable,
the artifact falls back to clipboard/manual copy.

Treat a validation failure as blocking: do not report the artifact as done or point the user at it
until the self-contained HTML checks pass.
