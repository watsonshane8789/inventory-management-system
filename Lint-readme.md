## What

Frontend code in `src/step/apps/web` is now linted with Oxlint and formatted with Prettier (auto-fix) on save, on commit and, once the CI step is added, in CI.

## Changes

- **`src/step/apps/web/package.json`, `src/step/package-lock.json`**: add `prettier`, and the scripts `lint:fix`, `format` and `format:check`.
- **`src/step/apps/web/.prettierrc`, `.prettierignore`** (new): 4 spaces, width 120, single quotes (matches `.editorconfig` and the existing code). Ignores `node_modules`, `dist`, `coverage` and the lockfile.
- **`.vscode/settings.json`**: on save, Oxlint fixes and Prettier formats TS, TSX, CSS and HTML. `prettier.requireConfig: true` keeps this limited to `apps/web`, so other folders are not reformatted.
- **`.vscode/extensions.json`**: recommends the Prettier and Oxc extensions.
- **`.pre-commit-config.yaml`**: registers the new `frontend-lint` hook for staged `.ts`, `.tsx`, `.css` and `.html` files in `src/step/apps/web`.
- **`tools/git_hooks/frontend_lint/`** (new: script, tests, `BUILD.bazel`, `__init__.py`, README): the hook. It runs `oxlint --fix` on TS/TSX, then `prettier --write` on all matching files, and stages the fixes so they go into the commit. It blocks the commit if Oxlint reports an error it can't fix, or if dependencies are missing (hint: `npm ci`). With `CI` set, it does not stage, so unfixed files fail the pre-commit run.
- **`src/step/apps/web/README.md`**: new section on linting and formatting (manual commands, timing, troubleshooting, limitations).

## Behavior

| Situation | Result |
| --- | --- |
| Save a frontend file in VS Code | Fixed and formatted (extensions required) |
| Commit unformatted or auto-fixable files | Fixed, staged, commit goes through |
| Commit with a lint error that can't be auto-fixed | Commit blocked, error printed |
| Files outside `apps/web` | Ignored |

## Testing

- Unit tests: `uv run pytest tools/git_hooks/frontend_lint` (10 tests, tools mocked).
- Manual: unformatted file is fixed and committed; `react/rules-of-hooks` violation blocks the commit; files outside `apps/web` are skipped; `CI=true pre-commit run frontend-lint --files <file>` fails and leaves the fix unstaged.

## Not done yet

- **CI**: `.github/workflows/pull_request.yml` runs pre-commit but does not install Node or npm packages. It needs a step using the existing `.github/actions/setup_node` before "Run pre-commit on changed files". Until then the hook cannot run in CI.
- Prettier does not fix comment text (for example a missing space after `//`).
- The extensions may need approval (LeanIX / caem).
- Open question with the tech lead: a single tool for lint and format (for example Oxfmt instead of Prettier).
