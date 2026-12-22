# Frontend Lint

This file documents the tool and defines its behavior to guide an agent's
implementation.

## Purpose

This tool keeps the frontend code in `src/step/apps/web` consistently linted
and formatted. It runs oxlint and Prettier on staged files and blocks the
commit when issues remain.

It is implemented as a Git pre-commit hook in this directory as a Python script
`frontend_lint.py`.

## General Information

Only files below `src/step/apps/web` are checked. Other frontend-like files in
the repository, such as generated contracts or documentation layouts, are left
untouched.

The tools run from the `src/step/apps/web` directory, so they use that
directory's `.oxlintrc.json` and `.prettierrc`. They are installed with
`npm ci` in `src/step` and are not downloaded by the hook.

## Behavior

1. `oxlint --fix` runs on staged `.ts` and `.tsx` files.
2. `prettier --write` runs on staged `.ts`, `.tsx`, `.css` and `.html` files.
3. Both tools always run, so a single commit attempt reports all issues.
4. Files fixed by the tools are staged again, so the fixes are part of the
   commit. The hook still fails if a tool reports an error it cannot fix, for
   example a violation of `react/rules-of-hooks`.
5. The hook fails with a hint to run `npm ci` if `src/step/node_modules` is
   missing.

The same checks run in CI through `pre-commit`. In CI (when the `CI` environment
variable is set) fixed files are not staged, so a file that needs fixing makes the
pre-commit run fail and the pull request workflow with it.

## Manual Run

```bash
cd src/step
npm ci
cd apps/web
npm run lint:fix
npm run format
```
