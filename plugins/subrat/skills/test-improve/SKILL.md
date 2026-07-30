---
name: test-improve
description: Audit test gaps and write selected Android unit tests after approval.
---

# Test improvement

Use a read-only audit followed by an explicit write gate.

## Audit

1. Scope to the file or module named by the user; otherwise inspect changed production sources.
2. Find corresponding tests and compare public behavior with existing cases.
3. Check boundary conditions, error paths, state transitions, concurrency, dependency failures, and security-sensitive behavior.
4. Mark composable UI behavior as instrumentation-test scope rather than forcing it into unit tests.
5. Present gaps by file, behavior, missing scenario, category, and priority.

## Approval gate

Ask whether to write all gaps, only high-priority gaps, return the report only, or abort. Do not edit files before approval.

## Implementation

1. Read neighboring tests and match their framework, naming, mocking, coroutine, flow, and assertion conventions.
2. Implement only approved cases. Never guess constructors, method signatures, or default parameters.
3. Compile the affected test source and run focused tests.
4. Keep visible progress during long checks when supported; otherwise report milestones between checks.
5. Report created and updated tests, remaining gaps, and verification results.

## Capability fallback

If Gradle or local execution is unavailable, stop before claiming validation. Return the written tests as unverified, name the exact checks still required, and preserve the approval gate.
