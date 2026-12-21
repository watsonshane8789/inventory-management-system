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
4. The hook fails if a tool reports an error it cannot fix. Pre-commit also
   fails a hook that modified files, so auto-fixed files must be staged again
   before committing.
5. The hook fails with a hint to run `npm ci` if `src/step/node_modules` is
   missing.

The same checks run in CI through `pre-commit`, so issues also fail the pull
request workflow.

## Manual Run

```bash
cd src/step
npm ci
cd apps/web
npm run lint:fix
npm run format
```
