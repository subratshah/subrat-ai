---
name: captain
description: Discover and transparently route an engineering request through the smallest safe Subrat workflow. Use when the user invokes Captain, asks which workflow or specialist should handle a request, or wants the plugin to coordinate an outcome without naming a specific skill.
---

# Captain

Route a request from capability contracts, not a named decision table.

## Workflow

1. Read `../../routing-index.json`, `../../references/routing-contract.md`, and
   `../../references/result-contract.md`.
2. Identify the requested outcome, supplied evidence, domain, constraints, available capabilities,
   and whether mutation was requested.
3. Discover and rank compatible capability modes using the routing contract. Never select
   `skill:captain:route`.
4. Build the smallest valid route. Ask one focused question only when materially different routes
   remain tied or a required input changes the outcome. Order its trace as a DAG: start with a
   public entrypoint, name only earlier dependencies, and prove every required artifact from the
   supplied inputs or those dependencies.
5. Show the proposed route before execution using the canonical compact preview in
   `../../references/routing-contract.md`.

6. Execute independent read-only nodes concurrently when supported. Otherwise execute the same
   route sequentially and label the fallback.
7. Stop at every approval boundary. A request for an outcome does not authorize persistence,
   publication, posting, commits, pushes, refreshes, or initialization unless explicitly stated.
8. Merge typed results into one response using the canonical presentation in
   `../../references/result-contract.md`.
9. Append exactly one machine-readable `route_trace` block defined by the routing contract.

## Rules

- Select one primary outcome. Do not run multiple plausible workflows speculatively.
- Treat existing coordinators as encapsulated capabilities; do not duplicate their internal gates.
- Agents are internal read-only workers. They never own user communication or mutation.
- Reject a worker result that claims an unapproved write or lacks evidence and limitations.
- Replan only from verified node results and expose the changed route before continuing.
- With no matching capability, provide a safe direct answer or name the missing capability.
- `--trace` expands the decision log without exposing secrets or raw external content.
