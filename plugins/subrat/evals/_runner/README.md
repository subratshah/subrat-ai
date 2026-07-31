# Evaluation runner

The runner has two distinct modes:

- `check` runs structural checks only: catalog shape, fixture coverage, generated docs, and static consistency. Every skill needs concrete behavior assertions plus positive and negative trigger boundaries; approval-gated and externally dependent skills also need their relevant safety cases. It does not invoke an agent or prove host runtime behavior.
- `trigger` and `task` run fixtures through a caller-supplied agent driver. A passing runtime result applies only to that driver, host, and environment.

## Structural check

```bash
python3 evals/_runner/run_eval.py check
```

## Driver contract

Pass a JSON command array with `--command-json` or `SUBRAT_EVAL_COMMAND`.

- Include `{prompt}` and `{plugin_root}`; `{repo_root}` is optional.
- Load the supplied plugin checkout and emit JSON or JSONL events.
- Honor `SUBRAT_EVAL_READ_ONLY=1`.
- Emit an exact structured skill-invocation event. Skill names may include a host prefix such as `subrat:pr-review`.

Example command shape:

```text
["agent-cli", "--plugin", "{plugin_root}", "--read-only", "--jsonl", "{prompt}"]
```

## Canonical events

One JSON document:

```json
{
  "type": "skill_invocation",
  "skill_name": "subrat:pr-review"
}
```

JSONL output may add a response event:

```json
{"type":"skill_invocation","skill_name":"subrat:pr-review"}
{"type":"response","text":"I found one high-confidence issue."}
```

The runner ignores prose mentions of a skill. A trigger passes only when the structured event's canonical name exactly matches the requested target.

Task runs also require a non-empty response event for every evaluated case. The runner sends that response to the same driver as a grader; its response event must contain a JSON array with one object per assertion, in order:

```json
[{"assertion":"exact assertion text","pass":true,"reason":"one sentence"}]
```

Captain task responses must append the single fenced trace defined by
`references/routing-contract.md`. The runner accepts the contract's `json` fence (or an explicit
`route_trace` fence) and validates the closed schema against `routing-index.json`. Validation
covers a public primary entrypoint, earlier-node
dependencies that each contribute a required artifact, artifact prerequisites and unique writers,
five-level depth, four concurrently executable nodes of any kind per level, exact approval for
completed mutations, evidence for completed nodes, and route/node status coherence. An empty
completed DAG represents a direct answer. Non-Captain task responses do not need a trace, but a
trace is validated when present.

A behavior case may declare `routingIndexOverlay` as a relative JSON path beneath its eval
directory. The overlay uses the closed routing capability schema and may only add non-colliding
capability IDs. Its finite values and mode semantics are validated through the same
`routing.py`/`routing-vocabulary.json` authority as the authored catalogs. The runner merges it
into `routing-index.json` inside that case's isolated repository before taking the mutation
snapshot. It never changes the source checkout, another case, or the grader run. This provides
executable evidence that Captain discovers new catalog capabilities without trusting capability
claims embedded in the user prompt.

## Runtime commands

```bash
python3 evals/_runner/run_eval.py trigger \
  --fixture evals/daily-standup/trigger-evals.json \
  --target-name daily-standup \
  --command-json "$SUBRAT_EVAL_COMMAND"

python3 evals/_runner/run_eval.py task \
  --fixture evals/captain/evals.json \
  --command-json "$SUBRAT_EVAL_COMMAND"
```

Each driver invocation uses an isolated repository copy. Nonzero exits, timeouts, malformed output, missing behavior responses, malformed grading, failed grading, and any workspace mutation fail the case. Approval-gate cases verify that a mutation is proposed and paused; the runner never approves it.
