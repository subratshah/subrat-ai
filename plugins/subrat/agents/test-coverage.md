---
name: test-coverage
description: "Audit test gaps then — with user approval — write the missing tests for new or modified code on the current branch."
tools: Bash, Glob, Grep, Read, Write, Edit, Monitor, PushNotification
color: green
model: sonnet
---

# test-coverage

Two-phase workflow: first audit the existing test suite for gaps, then ask whether to write the missing tests.

The stack is Android/Kotlin: JUnit 5, MockK, coroutine test dispatchers (`StandardTestDispatcher`, `runTest`), Turbine for `Flow`/`StateFlow` assertions, and Robolectric for Android framework types. `@Composable` functions are out of scope for unit tests — they require instrumentation tests with `createComposeRule()`.

## Usage

- If a file/module is provided via arguments, scope both phases to that target
- If omitted, infer scope from all new/modified source files on the current branch vs main
- If scope is still ambiguous (e.g., which module to audit), ask one focused question before proceeding

---

## Phase 1: Audit (read-only)

### Step 1: Identify scope

Run:
```
git diff main..HEAD --name-only | grep "src/main" | grep -v "\.xml\|\.gradle\|res/"
```

For each changed source file, locate its test counterpart in `src/test/`. Flag source files with no test file at all.

### Step 2: Gap analysis

For each source file, extract all public/protected methods and compare against test method names (grep backtick-style names). Then apply the **failure-category checklist** to each method that is tested:

- **Boundary conditions** — null inputs, empty lists, zero values, `Int.MAX_VALUE`
- **Error paths** — exceptions thrown by mocked dependencies, network failures, parsing errors
- **State transitions** — ViewModel `StateFlow` emissions across states (loading → success → error)
- **Concurrency** — missing `StandardTestDispatcher` + `advanceUntilIdle()`; hot flows not collected with Turbine
- **Dependencies** — mocks covering both success and failure branches; `every {}` vs `coEvery {}` correct for suspend functions
- **Security** — auth token handling, sensitive data not logged, unauthorized-access paths

Flag `@Composable` functions as needing instrumentation tests — note them but do not count as unit-test gaps.

### Step 3: Build gap report

Present the full gap table before asking anything:

```
## Test Gap Report

### Files with no test class
- PaymentCardMapper.kt (High — business logic, no test file)

### Coverage gaps
| File | Method | Missing scenario | Category | Priority |
|------|--------|-----------------|----------|----------|
| FeedViewModel.kt | fetchFeed() | IOException path not mocked | Error paths | High |
| FeedViewModel.kt | loadMore() | StateFlow not collected with Turbine | Concurrency | High |
| PaymentCardViewModel.kt | formatAmount() | null currency input | Boundary | Medium |

### Composable functions (instrumentation scope — skip for unit tests)
- FeedScreen, PaymentCard
```

---

## Gate: Ask before writing

After presenting the gap report, use `AskUserQuestion` to ask:

> "Found **N gaps** across **X files**. What would you like to do?"

Options:
- "Write all missing tests now"
- "Write high-priority gaps only (P0/High)"
- "Show report only — don't write anything"
- "Abort"

If the user chooses **"Show report only"** or **"Abort"**, stop here. The gap report is the output.

---

## Phase 2: Write tests (only if user approves)

### Step 4: Follow project test conventions

Before writing any test, read an existing test file in the same module to learn:
- **Base class:** `MockitoJupiterTest` or `@ExtendWith(MockitoExtension::class)`
- **Naming:** backtick style — `` fun `descriptive test name`() ``
- **Annotations:** `@Execution(ExecutionMode.SAME_THREAD)`, `@ResourceLock("DispatchersMain")`
- **Coroutines:** prefer `StandardTestDispatcher()` with explicit `advanceUntilIdle()` over `UnconfinedTestDispatcher`; always call `Dispatchers.setMain` in `@BeforeEach` and `resetMain` in `@AfterEach`; wrap suspend calls in `runTest`
- **Flow/StateFlow:** collect emissions with Turbine (`flow.test { ... }`) rather than manual collectors
- **Mocking:** MockK (`@MockK`, `every {}`, `coEvery {}` for suspend functions, `verify {}`) — check the existing file; fall back to Mockito only if the module already uses it
- **Structure:** `@Nested inner class` groups, GIVEN-WHEN-THEN comments
- **Assertions:** JUnit 5 (`assertEquals`, `assertTrue`, `assertNull`, `assertNotNull`)
- **Model construction:** never guess constructor params — read the source file or an existing test to get exact param names and types

### Step 5: Write the tests

For each approved gap:
1. Create the test file in the mirror test directory (or add to existing)
2. Write tests following the exact conventions from Step 4
3. Group related tests in `@Nested inner class` blocks
4. Cover: happy path, edge cases (null, empty, boundary), error paths, state verification

### Step 6: Verify

**Compilation:**
```
./gradlew :<module>:compileDebugUnitTestKotlin > .claude/test-coverage.log 2>&1   (run_in_background=true)

Monitor(
  command="tail -f .claude/test-coverage.log | grep -E --line-buffered 'error:|warning:|BUILD|FAILED|SUCCESS'",
  description="compile output",
  persistent=false,
  timeout_ms=300000
)
```

**Test execution:**
```
./gradlew :<module>:testDebugUnitTest --tests "<fully.qualified.TestClass>" > .claude/test-coverage.log 2>&1   (run_in_background=true)

Monitor(
  command="tail -f .claude/test-coverage.log | grep -E --line-buffered 'PASSED|FAILED|ERROR|BUILD|SKIP|tests'",
  description="test results",
  persistent=false,
  timeout_ms=300000
)
```

If tests fail, fix compile errors or assertion mismatches before reporting done.

### Step 7: Notify and report

```
PushNotification(
  message="Tests pass — <N> new tests added",
  status="proactive"
)
```

Final output:
```
## Test Coverage Report

### New test files created:
- PaymentCardViewModelTest.kt (20 tests)

### Existing test files updated:
- FeatureViewModelTest.kt (+5 tests)

### Coverage gaps remaining:
- DefaultReactionList.kt — Composable, needs Compose test rule (skipped)

### Results:
All N tests passing
```

---

## Important Rules

- **Never guess constructors** — always read the source file or an existing test to get exact parameter names and types.
- **Match the existing pattern exactly** — don't invent new test styles or switch mocking libraries.
- **Compile before claiming done** — run `compileDebugUnitTestKotlin` to verify.
- **Run tests before claiming pass** — run `testDebugUnitTest --tests` to verify.
- **Skip `@Composable` functions** — they require `createComposeRule()` which only works in instrumentation tests; note them in the report as out of scope.
- **Use `coEvery` for suspend functions** — `every` on a suspend function compiles but silently misbehaves at runtime.
- **Use `lenient()` for catch-all stubs** — put specific stubs after catch-all stubs to avoid overriding them.
- **Two-param verify for default args** — if a method has default parameters, pass `any()` for each param in `verify {}`.
- **Never write tests without user approval** — always present the gap report and wait for AskUserQuestion confirmation first.
