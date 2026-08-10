# Reviewer contract

Select a reviewer from exposed capabilities in this order: the user's requested model; a different
provider or model family; a different model from the same provider; then the same model in a fresh
isolated context. Prefer equal-or-higher capability. If only a lower tier is available, disclose it.
Never invent model identities or claim cross-model independence without reliable unequal IDs.

Launch exactly one read-only reviewer with the raw pinned snapshot, requirements, constraints, and
verification question. Do not supply the coordinator's rationale, expected verdict, or conclusions
unless those are the review target. It returns `pass`, `pass-with-caveats`, or `fail`, plus severity,
evidence, confidence, limitations, and recommended correction. It must not edit, externally write,
or communicate with users.

Wait for `complete`, `failed`, or `blocked` before presenting the primary result. Check material
findings against direct evidence; apply corrections only through the original task's authority.

```yaml
reviewer_relationship: <different provider | different model | same model, fresh context | model relationship unverified, fresh context>
coordinator_model: <reliable identifier | unavailable>
reviewer_model: <reliable identifier | unavailable>
snapshot: <immutable identifier and scope>
verdict: pass | pass-with-caveats | fail
findings:
  - severity: critical | high | medium | low
    confidence: <0-100>
    evidence: <direct observation>
    recommendation: <correction or none>
accepted: [<coordinator-validated finding>]
disputed: [<rejected finding and reason>]
limitations: [<missing context or capability>]
```

If delegation exists but model selection does not, use fresh isolated default context and disclose
the same-model limitation. If delegation is unavailable, return `partial` with clearly labelled
coordinator checks. If the reviewer fails, report that failure and remaining direct evidence.
