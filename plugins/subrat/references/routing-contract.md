# Adaptive routing

Filesystem skill discovery is metadata, not an execution controller. A model may select, combine,
adapt, or bypass skills when that better serves the requested outcome and repository evidence.

Repository guidance and host hooks override this contract. Never infer authority for destructive or
external writes, handling secrets, security-sensitive changes, or concurrent mutation ownership.

## Visible route

Before automatic work, show a compact human route:

```text
Route: <selected skills or direct work>
Why: <outcome and useful expertise>
Mode: <read-only | mutation-capable>
Gate: <none | exact approval required>
```

Name a material adaptation, missing capability, or limitation. Do not create a DAG, manufacture
artifacts, or invoke speculative workflows only to satisfy the route.

## Trace

With `--trace`, add a machine-readable explanation containing the selected skills, supplied evidence,
applicable safety gates, adaptations, and limitations. Exclude secrets and raw external content.
