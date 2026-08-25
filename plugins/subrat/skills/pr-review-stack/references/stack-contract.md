# Stack contract

## Input and topology
Accept two or more PR identifiers, optional concurrency, optional tip integration, and repository/GitHub capabilities. Resolve ordered topology once; each PR records its immutable immediate parent base SHA and head SHA. Exclude or defer merged, unrelated, or unresolved PRs rather than guessing.

## Immutable snapshots and stale invalidation
Freeze parent and head snapshots before review. A changed parent or head makes that task stale, invalidates downstream snapshots, and requires a new approved overview; never silently resnapshot.

## Shared stack packet
Create one shared stack packet with topology, snapshots, repository capability, one-time standards/spec discovery, CI lookup, lane signals, validation plan, and access strategy. Share facts only: per-PR candidate findings never enter another PR brief.

## Dynamic review lanes
Classify changed evidence into primary and optional secondary lanes. `service`, `domain`, `UI`, and `analytics` are lane candidates only, not mandatory tasks. Use the lane evidence to propose disjoint ownership; build-only changes may require no product lane.

## Overlap matrix and wave planning
Build an overlap matrix for mutable resources such as worktrees, snapshot-test caches, or reports. Serialize conflicting validation while independent static review remains parallel. The default concurrency is 4; a user override changes only the slot count. An override must be a positive integer; reject zero, negative, and non-integer values.

## Stack overview approval gate
Present the stack overview, immediate parents and immutable SHAs, proposed lanes/waves, overlap serialization, access ladder, and deferred PRs. Obtain user approval for the proposed split before deep review or spawning `RV-<pr>` work.

## Repository access ladder
Use the cheapest sufficient mode: GitHub-only overview, then one shared blobless static clone, then a selective worktree only for a PR that needs local build or validation. Do not create a selective worktree for metadata or static diff review.

## CI failure ownership
Fingerprint CI failure as workflow + job + failing step + normalized error. The earliest PR with a new fingerprint owns the failure. The same downstream fingerprint is metadata-only with `inherited_from`; passing descendants remain clean. A distinct downstream fingerprint has a new owner.

## Validation deduplication
Run stack-wide standards/spec and CI discovery once, reuse only the filtered facts. Deduplicate static checks by identical immutable input. Local validation is never reused across different head SHAs.

## Cumulative attribution
For stack-tip integration, map a blame commit into recorded PR SHA ranges. The last writer owns the finding; disclose earlier contributors. If attribution is ambiguous or local-only, report that fallback and do not claim an owner.
