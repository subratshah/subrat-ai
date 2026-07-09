# evals/_runner

A minimal, dependency-free runner that executes the `evals.json` /
`trigger-evals.json` fixtures already checked in under
`plugins/subrat/skills/*/evals/` and `plugins/subrat/evals/<name>/`, plus a
standalone cross-cutting consistency check.

Adapted (trimmed) from skill-creator's eval runner
(`~/.claude/plugins/cache/*/skill-creator*/skills/skill-creator/scripts/run_eval.py`).
This does not reimplement skill-creator's full benchmark/loop/description-tuning
suite — just enough to actually execute what's already sitting in this repo's
eval fixtures, which today are only ever read manually.

## Files

- `run_eval.py` — the runner. Three modes: `trigger`, `task`, `consistency`.
- `manifest_consistency.py` — standalone structural check (no `claude` CLI
  needed, no fixture required). Can be run directly or via `run_eval.py consistency`.
- `manifest-consistency.json` — documents the consistency check as a fixture,
  consistent with how every other eval in this plugin is documented.

## Usage

```bash
# Trigger accuracy: does asking `claude -p <query>` actually invoke the skill?
python3 evals/_runner/run_eval.py trigger \
  --fixture skills/daily-standup/evals/trigger-evals.json \
  --target-name daily-standup

# Task/output quality: run each prompt, then LLM-grade the response against
# that case's assertions.
python3 evals/_runner/run_eval.py task \
  --fixture evals/ask-em/evals.json

# Cross-cutting consistency check — no fixture args needed, safe to re-run
# at any point (e.g. after a later phase of a multi-phase migration).
python3 evals/_runner/run_eval.py consistency
# or directly:
python3 evals/_runner/manifest_consistency.py --json
```

Requires the `claude` CLI on PATH for `trigger`/`task` modes.
`consistency` mode has no external dependency and runs in milliseconds.

## What "consistency" checks

See `manifest_consistency.py` docstring and `manifest-consistency.json` for
the exact assertions. In short:

1. No two artifacts under `commands/`, `skills/*/SKILL.md`, `agents/` share a
   `name` — except the intentional command+agent thin-wrapper pattern
   (e.g. `commands/pr-raise.md` dispatching `agents/pr-raise.md`), which is
   allowed and common in this plugin. Any collision involving a **skill**
   name is always flagged.
2. Every agent name mentioned in dispatch/routing prose (e.g. "dispatch the
   `ci-check` agent") in any command or skill resolves to a real
   `agents/<name>.md` file.

This is intentionally re-runnable in isolation — later phases of a larger
migration (renaming/deleting agents, splitting skills, etc.) are expected to
re-run it to catch drift they introduce.

## Known limitations (by design — "lightweight")

- `trigger` mode uses `claude -p --output-format json` (final result only)
  and does a substring check for the target name, rather than watching
  live stream events for a `Skill` tool_use block like skill-creator's
  runner does. This is simpler but less precise; port
  `run_single_query()` from skill-creator's `run_eval.py` if higher
  fidelity is needed later.
- `task` mode's grading step is a single LLM-judge call per case (no
  multi-sample voting, no separate grader/analyzer/comparator agent files
  like skill-creator has). Good enough for spot-checking; not a rigorous
  benchmark harness.
- No `run_loop.py` / description auto-tuning / eval-viewer HTML — out of
  scope for this runner. If subrat needs those later, port them from
  skill-creator's `scripts/` the same way this runner was adapted.
