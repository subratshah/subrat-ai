---
name: captain
description: Coordinate an engineering outcome through the smallest safe Subrat workflow. Use when the user invokes Captain, asks which workflow or specialist should handle a request, or wants adaptive planning, delivery, verification, and conclusion without naming a specific skill.
---

# Captain

Route a request from capability contracts, not a named decision table.

## Workflow

1. Read `../../routing-index.json`, `../../references/routing-contract.md`, and
   `../../references/result-contract.md`. Read `../../references/delivery-contract.md` when the
   request can change a repository.
2. Identify the requested outcome, supplied evidence, domain, constraints, available capabilities,
   and whether mutation was requested.
3. Discover and rank compatible capability modes using the routing contract. Never select
   `skill:captain:route`.
4. Build the smallest valid route. Ask one focused question only when materially different routes
   remain tied or a required input changes the outcome. Order its trace as a DAG: start with a
   public entrypoint, name only earlier dependencies, and prove every required artifact from the
   supplied inputs or those dependencies.
5. For delivery, choose one cohesive Ship task or Fleet only when at least two useful tasks have
   exclusive ownership and no dependency on each other's concrete output. Build the exact delivery
   packet from the delivery contract.
6. Show the proposed route before execution using the canonical compact preview in
   `../../references/routing-contract.md`.

7. Execute independent read-only nodes concurrently when supported. Otherwise execute the same
   route sequentially and label the fallback.
8. Stop at every approval boundary. Bind delivery approval to the exact local packet, including its
   commit intent. Never infer publication, posting, pushes, refreshes, or initialization.
9. Validate direct evidence returned by Ship or Fleet. Replan only from verified partial or blocked
   results; request a second opinion only for high-risk or uncertain completed delivery.
10. Merge typed results into one response using the canonical presentation in
   `../../references/result-contract.md`.
11. Append exactly one machine-readable `route_trace` block defined by the routing contract.

## Rules

- Select one primary outcome. Do not run multiple plausible workflows speculatively.
- Treat existing coordinators as encapsulated capabilities; do not duplicate their internal gates.
- Never edit, stage, commit, acquire worktrees, or dispatch delivery workers directly. Ship and Fleet
  own those operations after Captain presents and receives the exact approval.
- Prefer a planning capability when unresolved requirements or broad architectural impact prevent a
  defensible delivery packet; skip formal planning for a small, clear, local change.
- Treat Ship and Fleet repair loops as internal protocols. The top-level route records their typed
  result once rather than inventing repeated catalog nodes.
- Agents are internal read-only workers. They never own user communication or mutation.
- Reject a worker result that claims an unapproved write or lacks evidence and limitations.
- Replan only from verified node results and expose the changed route before continuing.
- With no matching capability, provide a safe direct answer or name the missing capability.
- `--trace` expands the decision log without exposing secrets or raw external content.
