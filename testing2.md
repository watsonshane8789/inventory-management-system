# Frontend Testing Strategy

| | |
|---|---|
| **Application** | STEP Web (`@step/web`) |
| **Location** | `src/step/apps/web` |
| **Status** | Initial unit and component integration testing |
| **Last updated** | 3 December 2026 |
| **Ownership** | STEP Web frontend contributors |

## Contents

1. [Purpose](#1-purpose)
2. [Running the tests](#2-running-the-tests)
3. [Testing tools](#3-testing-tools)
4. [Test organization](#4-test-organization)
5. [Test types and boundaries](#5-test-types-and-boundaries)
6. [Writing and maintaining tests](#6-writing-and-maintaining-tests)
7. [Mocking and shared setup](#7-mocking-and-shared-setup)
8. [Recommended test workflow](#8-recommended-test-workflow)
9. [Planned testing work](#9-planned-testing-work)
10. [Definition of done](#10-definition-of-done-for-frontend-tests)

---

## 1. Purpose

This document defines the frontend testing approach for the STEP web application. It describes the test tools, current coverage, commands for running tests, and expectations for adding and maintaining tests.

The objective is to:

- catch regressions early,
- verify important user-facing behaviour, and
- make frontend changes safer to review and release.

---

## 2. Running the tests

All commands are run from the frontend application directory:

```bash
cd src/step/apps/web
```

| Goal | Command |
|---|---|
| Run the complete suite once | `npm run test:run` |
| Run in watch mode | `npm test` |
| Run a single test file | `npx vitest run test/components/paginator.test.tsx` |
| Run all tests in one folder | `npx vitest run test/components` |
| Run tests matching a file or test name | `npx vitest run paginator` |

> **Note:** For the exact available commands, check the `scripts` section of
> `src/step/apps/web/package.json`. The test scripts must be kept in sync with this document.

---

## 3. Testing tools

| Tool | Purpose |
|---|---|
| **Vitest** | Test runner, assertions, and test mocks |
| **React Testing Library** | Renders React components and supports tests based on user-observable behaviour |
| **@testing-library/user-event** | Preferred for simulating realistic user interactions, where installed and used by the test |
| **@testing-library/jest-dom** | DOM matchers such as `toBeInTheDocument()`, where configured |
| **jsdom** | Browser-like DOM environment for component tests, where configured |

Use the versions and configuration declared by the application. Do not add another testing library or duplicate setup without a clear need.

---

## 4. Test organization

All tests are kept in a dedicated `test/` folder at the root of the web application, next to `src/` and separate from the source code. Inside it, the folder structure mirrors the source folders: a test for `src/<folder>/<name>.tsx` is placed at `test/<folder>/<name>.test.tsx`.

```text
apps/web/
├── src/                 # source
│   ├── api/
│   ├── components/
│   ├── context/
│   ├── hooks/
│   ├── utils/
│   ├── views/
│   └── router.tsx
└── test/                # all tests
    ├── setup.ts         # shared test setup
    ├── router.test.tsx
    ├── components/
    │   ├── app_shell.test.tsx
    │   ├── bug_report_button.test.tsx
    │   ├── campaign_actions.test.tsx
    │   ├── campaign_selection_summary.test.tsx
    │   ├── paginator.test.tsx
    │   ├── project_picker.test.tsx
    │   └── requirement_node.test.tsx
    ├── context/
    │   ├── campaign_draft_context.test.tsx
    │   └── use_campaign_draft.test.tsx
    ├── hooks/
    │   └── use_debounced_value.test.ts
    └── utils/
        └── status_labels.test.ts
```

| Area | Test location | Test scope | Status |
|---|---|---|---|
| `src/components/` | `test/components/` | Component rendering, visible content, user interactions, callbacks, conditional UI, and component behaviour | Covered for the components tested so far |
| `src/context/` | `test/context/` | Context/provider behaviour and shared state exposed to consumers | Covered for the context files selected for testing |
| `src/hooks/` | `test/hooks/` | Custom hook behaviour, state changes, timing, and returned values | Covered for the hooks selected for testing |
| `src/utils/` | `test/utils/` | Utility function inputs, outputs, mappings, and edge cases | Covered for the utilities selected for testing |
| `src/router.tsx` | `test/router.test.tsx` | Route rendering, route configuration, and not-found behaviour where asserted | Covered |
| `src/api/` | `test/api/` | API client behaviour, request/response handling, and error handling | Pending |
| `src/views/` | `test/views/` | Page-level rendering, data states, user workflows, and integration with child components | Deferred |

### Conventions for the test folder

- Name test files `<source_file_name>.test.ts` or `<source_file_name>.test.tsx`.
- Place a test in the subfolder that matches the folder of the source file. Create the subfolder (for example `test/api/`) when the first test for that area is added.
- A test for a file directly in `src/` (such as `router.tsx`) is placed directly in `test/`.
- Because tests are outside `src/`, they import the code under test using relative paths that go up out of `test/` and into `src/`. For example, from `test/components/paginator.test.tsx`:

  ```ts
  import { Paginator } from '../../src/components/paginator';
  ```

  and from `test/router.test.tsx`:

  ```ts
  import { router } from '../src/router';
  ```

### Shared setup and configuration

The shared test setup is located at:

```text
test/setup.ts
```

It contains shared test initialization used by the test environment and is registered through `setupFiles` in `vite.config.ts` (`'./test/setup.ts'`). Keep common setup here rather than repeating the same initialization in individual test files. If this file is moved, update `vite.config.ts`.

The `test/` folder must also be listed in the `include` array of `tsconfig.app.json` (`["src", "test"]`) so that the tests are type-checked by `npm run build` and recognised by editors.

> **Coverage caveat:** Coverage is based on the test files currently written. A folder being listed as covered does not mean every source file or every possible behaviour in that folder has been tested.

---

## 5. Test types and boundaries

### Unit tests

Unit tests verify a small unit of logic in isolation. Examples include utility functions, custom hooks, and focused context behaviour.

They should verify expected outputs and behaviour for normal inputs, boundary conditions, and relevant error cases.

### Component integration tests

Component integration tests render a React component and verify that its parts work together through the DOM. Examples include checking displayed content, interacting with controls, and verifying callbacks or resulting UI changes.

Tests should interact with the application as a user would wherever practical. Prefer accessible queries such as `getByRole`, `getByLabelText`, and `getByText`.

### What this strategy does not claim

The current suite is **not** an end-to-end (E2E) test suite. It does not verify complete workflows in a real browser against deployed backend services. API-layer tests, page/view tests, and any future E2E coverage should be documented as they are introduced.

---

## 6. Writing and maintaining tests

Follow these conventions when adding or updating tests:

1. **Test behaviour, not implementation details.** Assert what a user can see or do instead of relying on private component internals.
2. **Keep tests independent.** Each test should set up the state it needs and should not depend on another test running first.
3. **Use clear test names.** Describe the expected behaviour, for example: `should display the empty state when there are no campaigns`.
4. **Follow Arrange–Act–Assert.** Set up the test, perform the action, and assert the result.
5. **Prefer accessible queries.** Use roles and labels before test IDs. Use `data-testid` only when an element cannot be queried meaningfully in another way.
6. **Mock external boundaries.** Mock network requests, browser APIs, timers, and other external dependencies when required. Do not mock the behaviour that the test is intended to verify.
7. **Cover important states.** Consider loading, success, empty, error, disabled, and boundary states where they apply.
8. **Clean up after tests.** Restore mocks, timers, and modified global state so tests do not affect one another.
9. **Keep tests maintainable.** Avoid unnecessary duplication and overly broad assertions. Update tests when the intended product behaviour changes.
10. **Keep the test folder in sync with the source.** When a source file is moved or renamed, move or rename its test accordingly and update its import and `vi.mock` paths.

---

## 7. Mocking and shared setup

- Use `test/setup.ts` for shared environment initialization and common test configuration.
- Use test-local mocks for dependencies that are specific to one test file. Keep mocks focused and representative of the contract being tested.
- **Mock paths must match import paths.** The path passed to `vi.mock(...)` must point to the same module as the corresponding import, relative to the test file. For a test in `test/components/`, mocking `src/api` is written as `vi.mock('../../src/api', ...)`. If the path is wrong, Vitest does not report an error. The mock is silently not applied and the real module is used, which causes confusing failures such as `... is not a spy` or `mockReturnValue is not a function`.
- For components that depend on routing, React context, or other providers, render them with the minimum required provider setup. Reuse a shared render helper only when it reduces duplication without hiding important test setup.
- Avoid calling real backend services from unit or component integration tests. API behaviour should be tested with controlled responses and predictable test data.

---

## 8. Recommended test workflow

For a frontend change:

1. Identify the component, hook, utility, context, or route whose behaviour is changing.
2. Add or update tests for the expected behaviour and relevant edge cases in the matching folder under `test/`.
3. Run the affected test file while developing:

   ```bash
   npx vitest run test/components/<file>.test.tsx
   ```

4. Run the complete frontend test suite before raising the pull request:

   ```bash
   npm run test:run
   ```

5. Run the frontend lint and build checks required by the repository.
6. Include the test changes in the same pull request as the implementation change.

Reviewers should check that tests cover the important behaviour introduced or changed by the pull request, and that the tests pass.

---

## 9. Planned testing work

The following areas remain outside the completed initial test scope:

- **API folder** – test request construction, HTTP methods, headers, response parsing, error handling, and any retry or authentication behaviour that exists in the implementation. Tests go in `test/api/`.
- **Views folder** – test page-level rendering, loading/error/empty states, user interactions, and integration with hooks, API functions, and shared components. Tests go in `test/views/`.

View tests are intentionally deferred while page implementations are still changing. Add or update them as the view behaviour and relevant interfaces become stable.

Any future E2E strategy should be documented separately once an E2E framework and execution environment have been selected.

---

## 10. Definition of done for frontend tests

A frontend change is considered adequately tested when:

- [ ] Relevant tests are added or updated.
- [ ] Tests verify observable behaviour and important edge cases.
- [ ] Tests are deterministic and independent.
- [ ] Tests are placed in the matching folder under `test/`.
- [ ] The affected tests and complete test suite pass.
- [ ] Required lint and build checks pass.
- [ ] The pull request describes the behaviour tested and any meaningful testing limitations.

---

*Maintenance: update this document whenever the test tooling, scripts, setup, coverage, or team testing conventions change.*
