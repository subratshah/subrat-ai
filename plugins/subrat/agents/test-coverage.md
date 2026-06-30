---
name: test-coverage
description: "Add and improve unit test coverage for new or modified code on the current branch."
tools: Bash, Glob, Grep, Read, Write, Edit, Monitor, PushNotification
model: sonnet
---


# test-coverage

Add and improve unit test coverage for new or modified code on the current branch.

## Usage

- If a file/module is provided via arguments, focus on that specific file
- If omitted, analyze all new/modified source files on the current branch vs main

## Behavior

### Step 1: Identify Testable Code

1. Run `git diff main..HEAD --name-only | grep "src/main" | grep -v "\.xml\|\.gradle\|res/"` to find new/modified source files
2. For each file, check if a corresponding test file exists in `src/test/`
3. For files WITH tests, check method-level coverage (compare public methods in source vs test methods)
4. For files WITHOUT tests, flag as needing new test class

### Step 2: Analyze Test Gaps

For each testable file:
1. Extract all public/protected methods and properties
2. Compare against existing test methods (grep for backtick test names)
3. Identify:
   - Methods with zero test coverage
   - Methods with only happy-path tests (missing edge cases)
   - Missing null/empty/boundary tests
   - Missing error/exception path tests

### Step 3: Follow Project Test Conventions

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

### Step 4: Write Tests

For each gap identified:
1. Create the test file in the mirror test directory
2. Write tests following the exact conventions discovered in Step 3
3. Group related tests in `@Nested inner class` blocks
4. Include:
   - Happy path tests
   - Edge cases (null, empty, boundary values)
   - Error paths where applicable
   - State verification (StateFlow emissions for ViewModels)

### Step 5: Verify

Run compilation and test execution with live output streaming so you can see pass/fail counts as they land.

**Compilation** (redirect output, then stream):

```
# 1. Run compile in background, redirecting output
./gradlew :<module>:compileDebugUnitTestKotlin > .claude/test-coverage.log 2>&1   (run_in_background=true)

# 2. Start Monitor to stream compile output
Monitor(
  command="tail -f .claude/test-coverage.log | grep -E --line-buffered 'error:|warning:|BUILD|FAILED|SUCCESS'",
  description="test-coverage compile output",
  persistent=false,
  timeout_ms=300000
)

# 3. When background task completes, stop the Monitor
# 4. Clean up: rm -f .claude/test-coverage.log
```

**Test execution** (redirect output, then stream):

```
# 1. Run tests in background, redirecting output
./gradlew :<module>:testDebugUnitTest --tests "<fully.qualified.TestClass>" > .claude/test-coverage.log 2>&1   (run_in_background=true)

# 2. Start Monitor to stream live test results
Monitor(
  command="tail -f .claude/test-coverage.log | grep -E --line-buffered 'PASSED|FAILED|ERROR|BUILD|SKIP|tests'",
  description="test-coverage gradle output",
  persistent=false,
  timeout_ms=300000
)

# 3. When background task completes, stop the Monitor
# 4. Clean up: rm -f .claude/test-coverage.log
```

5. If tests fail, fix compile errors or assertion mismatches
6. Report results: number of tests added, pass/fail status

## Step 5.5: Notify on Test Pass

Once all tests pass, fire a notification before presenting the final report:

```
PushNotification(
  message="Tests pass — <N> new tests added",
  status="proactive"
)
```

Replace `<N>` with the actual count of new tests written across all files.

## Output Format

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

## Important Rules

- **Never guess constructors** — always read the source file or an existing test to get exact parameter names and types.
- **Match the existing pattern exactly** — don't invent new test styles or switch mocking libraries.
- **Compile before claiming done** — run `compileDebugUnitTestKotlin` to verify.
- **Run tests before claiming pass** — run `testDebugUnitTest --tests` to verify.
- **Skip `@Composable` functions** — they require `createComposeRule()` which only works in instrumentation tests; note them in the coverage report as out of scope.
- **Use `coEvery` for suspend functions** — `every` on a suspend function compiles but silently misbehaves at runtime.
- **Use `lenient()` for catch-all stubs** — put specific stubs after catch-all stubs to avoid overriding them.
- **Two-param verify for default args** — if a method has default parameters, pass `any()` for each param in `verify {}`.

Run `/subrat:test-audit` first if you need a gap analysis before writing tests.
