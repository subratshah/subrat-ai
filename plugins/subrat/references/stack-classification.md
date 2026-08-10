# Stack classification

Shared routing table used by `pr-review` and `pr-raise` to classify a diff and choose one
staff-review specialist. Future workflows may reuse it when they need the same routing.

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

Analytics is a cross-cutting concern. Scan the same changed-file list and diff for analytics/tracking changes; when found, add the `analytics-staff` lens alongside the one stack pick.

## Expertise applied (routed)
- **android-staff** — Clean Architecture, MVVM, Jetpack Compose, Coroutines/Flow, Gradle/module design
- **ios-staff** — Swift/SwiftUI/UIKit, MVVM-C/VIPER/TCA, ARC/retain-cycle safety, Combine/async-await
- **frontend-staff** — React/Vue/Angular, TypeScript, component architecture, accessibility
- **backend-staff** — Python/Java/Go services, Clean Architecture layering, API contracts, data safety
- **ai-staff** — Claude Code plugin/skill/agent authoring, prompt engineering, eval design
- **general-staff** — Rust, API-contract specs, infra/config, and docs review; generalist fallback for mixed/unmatched diffs
- **analytics-staff** *(additive concern lens)* — event correctness, schema, wiring, NoOp completeness, privacy, and parity
