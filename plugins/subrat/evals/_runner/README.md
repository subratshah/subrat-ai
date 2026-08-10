# Evaluation runner

Fixture and workflow changes are recorded in the plugin [release history](../../../CHANGELOG.md).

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

Captain responses may include the compact, human-readable route defined by
`references/routing-contract.md`. The runner grades the response assertions; it does not impose a
route graph, artifact DAG, or generated routing inventory.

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
