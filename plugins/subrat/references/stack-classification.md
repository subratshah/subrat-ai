# Stack classification

Shared routing table used to classify a diff's stack/content-type and pick exactly one
specialist reviewer. Referenced by `pr-review` and `pr-raise` (and any future command that
needs to route a diff to a staff-review specialist).

Classify the changed-file list (never truncated, never inferred from repo name) into
**exactly one** of six specialists:

| Signal in changed files | Specialist |
|---|---|
| `.kt`, `.kts`, `build.gradle(.kts)`, `settings.gradle(.kts)`, `AndroidManifest.xml` | `android-staff` |
| `.swift`, `Package.swift`, `*.xcodeproj`/`*.xcworkspace`, `Podfile` | `ios-staff` |
| `.ts`/`.tsx`/`.js`/`.jsx` with a `package.json` depending on React/Vue/Angular, plus component/page/view directories | `frontend-staff` |
| API/service/repository/handler directories, `.py`/`.java` (non-Android)/`.go` service files, `pom.xml`, `requirements.txt`, DB migration files | `backend-staff` |
| YAML frontmatter + `SKILL.md`/`AGENTS.md`/`*.prompt.md` naming, numbered `## Step` sections, tool-call syntax, `registry.json`/`evals.json`-shaped manifests | `ai-staff` |
| Everything else — Rust, API-contract-only specs, infra/config, docs, mixed, or unknown | `general-staff` |

Classify from **file content and paths only — never from repo name.** Pick a specialist only
when the diff is **predominantly** its domain. **Disambiguation** — when a file's role is
ambiguous from extension alone (e.g. a Node backend vs. a React frontend both using `.ts`),
open it and check its actual structure (route/controller/service layout vs. component/page
layout) before deciding. A diff spanning multiple domains still gets exactly **one**
specialist — `general-staff` is the generalist fallback for mixed/ambiguous diffs. Only one
rubric is ever active per review; the other specialists are never invoked in the same pass.

## Concern lenses (additive, not part of stack routing)

Testing and analytics are **cross-cutting concerns, not stacks** — this scan runs
*independently of* and *in addition to* the exactly-one stack pick above; it never replaces
it. Scan the same changed-file list (and the diff body) for these signals and flag any that
match:

| Signal in changed files / diff | Additive lens |
|---|---|
| `src/test/`, `src/androidTest/`, `__tests__/`, `*Test.kt`/`*Tests.kt`/`*Test.java`, `*Tests.swift`, `*.test.ts(x)`/`*.spec.ts(x)`, `test_*.py`, `*_test.go` | `qa-staff` |
| `*Analytics*`/`*Tracking*`/`*Tracker*`/`*Event*` classes, `analytics/`/`tracking/` directories, or added tracking calls (`.track(`, `logEvent(`, `analytics.`) | `analytics-staff` |

Zero, one, or both may flag. Each flagged lens runs as an **additional specialist concern
reviewer** carrying its **own** rubric (`qa-staff`'s test-quality rubric / `analytics-staff`'s
instrumentation rubric), not the stack rubric — its findings merge into the single synthesis
pass. If neither signal matches, only the one stack specialist runs.

## Expertise applied (routed)
- **android-staff** — Clean Architecture, MVVM, Jetpack Compose, Coroutines/Flow, Gradle/module design
- **ios-staff** — Swift/SwiftUI/UIKit, MVVM-C/VIPER/TCA, ARC/retain-cycle safety, Combine/async-await
- **frontend-staff** — React/Vue/Angular, TypeScript, component architecture, accessibility
- **backend-staff** — Python/Java/Go services, Clean Architecture layering, API contracts, data safety
- **ai-staff** — Claude Code plugin/skill/agent authoring, prompt engineering, eval design
- **general-staff** — Rust, API-contract specs, infra/config, and docs review; generalist fallback for mixed/unmatched diffs
- **qa-staff** *(additive concern lens)* — test strategy/quality: test design, assertion strength, mocking discipline, flakiness, instrumentation/UI-test gaps
- **analytics-staff** *(additive concern lens)* — event/instrumentation correctness, schema/naming consistency, wiring, NoOp completeness, PII, and Android↔iOS↔spec parity
