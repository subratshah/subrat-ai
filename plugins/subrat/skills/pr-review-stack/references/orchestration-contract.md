# Orchestration contract

## Task model
Use stable `RV-<pr>` IDs and optional `INT-STACK`. Create one visible spawned task for each active PR and keep dependency-blocked work dormant in the concise plan. Give each active task exclusive worktree, report, and cache ownership.

## Scheduling
After overview approval, use a default four-slot scheduler: start ready, non-overlapping tasks together and refill a released slot with the next safe task. Preserve waves when the overlap matrix serializes mutable validation. If delegation is unavailable, execute the same plan sequentially and never claim concurrency.

## Delegated review boundary
Each `RV-<pr>` calls `../pr-review/SKILL.md` in delegated mode with its recorded immediate-parent base SHA and head SHA. It returns a packet only. The stack coordinator owns progress, user communication, and the sole stack-level selection flow.

## Session recovery
Record `session_id`, lease, attempt count, and attempt-scoped report path before dispatch. On interruption, check the lease and resume the recorded session once; if it is unavailable, start at most one fresh agent. There is a maximum of two agent sessions per PR task. Mark a terminal failure `incomplete` with its blocker and next action.

## Snapshot safety
Before consuming a packet or refilling a slot, compare recorded snapshots with current topology. A mismatch is `stale`: stop that task, invalidate descendants, and return to the approval gate. No deep review starts before overview approval.

## Integration
Start `INT-STACK` only when all incremental reports are terminal and tip integration was approved. It receives immutable stack facts and reports, not hidden worker state.
