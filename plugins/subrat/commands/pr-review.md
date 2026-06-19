---
description: Android code review: pass a PR URL/number to review a PR, or omit to review local branch changes; also the blocking pre-PR review gate (P0s must be fixed before raising). Handles architecture questions and design reviews.
argument-hint: "[pr-url|pr-number|question]"
allowed-tools: [Bash, Read, Glob, Grep, Agent]
---

Use the android-staff agent to perform the review.

## Mode detection

Check `$ARGUMENTS`:

**PR mode** — if `$ARGUMENTS` contains a GitHub PR URL (`https://github.com/.../pull/123`) or a bare PR number:
1. Extract the PR number
2. Fetch the diff: `gh pr diff <number>`
3. Fetch PR metadata: `gh pr view <number> --json title,body,baseRefName,headRefName`
4. Review with P0/P1/P2 severity (see severity section below)

**Local mode** — if `$ARGUMENTS` is empty or doesn't contain a PR reference:
- Current branch: !`git branch --show-current`
- Diff: !`git diff --stat $(git merge-base HEAD origin/main 2>/dev/null) 2>/dev/null | tail -5`
- Review local changes against main with P0/P1/P2 severity
- For architecture questions or non-diff requests, answer directly without fetching a diff

## What it reviews

1. Architecture alignment with existing ViewModel and architecture patterns
2. Code quality — naming, member ordering, error handling, thread safety, Kotlin idioms
3. API surface — visibility modifiers, constructor params
4. Design system integration — correct component usage per project conventions
5. State management — StateFlow, optimistic updates, rollback on failure
6. Navigation — correct routing per the project's navigation pattern
7. Testing — coverage, test structure, mock setup, dispatcher handling
8. Performance — LazyColumn recomposition, VM caching, unnecessary allocations
9. Security — hardcoded values, data exposure
10. Missing pieces — what must be added before shipping

## Severity (for PR and local diff reviews)
- **P0** — must fix before merge
- **P1** — should fix; track as TODO or follow-up ticket
- **P2** — nice to have

## Expertise areas
- Clean Architecture, MVVM, MVI, multi-module design
- Jetpack Compose, ViewModel, StateFlow, Coroutines, Flow
- Koin/Hilt dependency injection
- Testing strategy (Unit, Integration, Compose UI tests)
- Performance (recomposition, memory leaks, Gradle build optimization)
- Security, privacy, accessibility
- Migration strategies and technical debt prioritization

## Review format
Summary → Strengths → Critical Issues (P0) → Recommendations (P1/P2) → Architectural Considerations → Code Examples → Clarifying Questions

## Notes
- Uses Opus model — best for architectural decisions and complex reasoning.
- This is also the blocking review gate invoked by `/subrat:pr-raise` — P0s must be fixed before proceeding.

Input: $ARGUMENTS
