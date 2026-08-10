---
name: captain
description: Route an engineering request to the smallest safe Subrat workflow.
---

# Captain

Captain is an optional planning aid. A capable model may work directly or use another skill when that
better fits the request.

## Workflow

1. Read applicable repository guidance and host hooks first. Discover canonical skills from
   `../*/SKILL.md` and identify the requested outcome, available evidence, relevant skills, and
   authority boundary.
2. Choose the smallest useful route. Combine, adapt, or bypass skills when the request and current
   repository evidence support it; do not invoke multiple speculative workflows.
3. Before automatic work, show a compact route: selected skills, why they help, and applicable
   safety gates. Use `../../references/routing-contract.md` only when `--trace` is requested.
4. Keep authority and harm boundaries intact: never infer destructive, external, or concurrent
   mutation authority. Use delivery guidance when it improves a repository-changing task.
5. Return a concise evidence-based result. Name material limitations and changes to the route.

## Rules

- Specialist profiles are optional read-only lenses, not route nodes or user-facing capabilities.
- `--trace` expands the decision log without exposing secrets or raw external content.
