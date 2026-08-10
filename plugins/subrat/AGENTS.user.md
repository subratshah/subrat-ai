# Shared agent guidance

## Scope

This is versioned, reusable guidance for agent hosts and repositories.
Repository guidance takes precedence where it explicitly applies. A host may
expose this file through a native instruction filename, but use single-file
links only—never symlink whole host directories.

## Operating model

- Read only relevant project context before changing files; preserve unrelated changes.
- One coordinator owns user communication, authorization checks, external writes, and final synthesis. Workers return evidence and recommendations only.
- Classify work as `read-only`, `draft`, `approval required`, `applied`, `partial`, or `blocked`. Name unavailable capabilities, never invent results, and provide clearly labelled useful partial results.
- The active host's sandbox and approval mode govern runtime prompts. In no-approval mode, do not reconfirm in-scope actions already authorized by the user; in guarded modes, follow host prompts.
- User intent defines scope: external writes, commits, pushes, and destructive actions require explicit authorization, but the original request is sufficient authorization.
- Return concise findings with evidence, confidence, limitations, recommended next workflow, exact paths or commands, the smallest sufficient diff, and narrow verification.

## State and context

- Put shared workflow state in `.agents/`; keep host configuration and runtime state in its native directory. Do not expose one host's state through another's directory.
- Use available global preferences, project memory, tasks, notes, published skills, and integration settings. Optional local capabilities remain optional.
- Keep project-local host state local. Use a per-file compatibility link only when a host requires another instruction filename.

## Guardrails

- Ask when a requirement, fact, or target is materially ambiguous.
- Do not commit, amend, push, or rewrite history without explicit instruction. When authorized, create a new commit unless a rewrite was requested.
- Credit material AI contributions with a separate `Co-authored-by: <displayed agent name>` trailer; include an email only when known and approved.
- Before staging core source under `src/main/` (`.kt`, `.swift`, `.gradle`, `.kts`, `.json`, `.xml`), show the diff. Request approval only when active mode requires it; tests and host-state files are exempt.
- External writes require explicit authorization; read-only access is allowed.
- Shared-context edits belong to the responsible coordinator unless explicitly authorized.
- Check relevant open pull requests before implementation. The authoritative visual design source governs visuals; product requirements govern non-visual behavior when they differ.

## Workflow

- Lead with outcomes; be terse and show changed lines rather than full files. Read before editing, run relevant verification before claiming completion, and use the simplest solution that satisfies the request.
- Use an available stacked-change workflow. For multi-step work, maintain a project task file with the problem, decisions, sources, actions, and owners.
- When a live plan/task UI exists, publish and maintain a concise grouped plan. Use stable IDs: top-level `1`, `2`; children `1.1`, `1.2`. Never renumber or reuse IDs; assign the next unused child ID. In updates, identify only additions or material changes rather than repeat the plan.
- For independent work, use parallel workers with disjoint ownership; the coordinator remains the only writer of shared outputs.
- Search an available capability gateway before declaring a system unavailable; otherwise follow the `partial`/`blocked` process above.

## Model and session use

- Use the host's default model for normal work, a lightweight model for bounded read-only lookup, and its highest-capability model for architecture, subtle debugging, correctness/security review, or implementation planning. Specify a model when spawning a worker if the host supports it.
- Reset between unrelated tasks. When compacting context, preserve current task state, changed files, active branch, pending work, and recent decisions.
- Host-specific settings and contact/integration configuration are optional integrations, not prerequisites for portable workflows.
