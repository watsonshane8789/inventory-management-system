# Linting and Formatting

This document describes how the frontend in `src/step/apps/web` is linted and formatted, how to run both manually,
and what happens on save, on commit and in CI.

## Tools

| Purpose    | Tool     | Configuration                          |
| ---------- | -------- | -------------------------------------- |
| Linting    | Oxlint   | `src/step/apps/web/.oxlintrc.json`     |
| Formatting | Prettier | `src/step/apps/web/.prettierrc`        |
|            |          | `src/step/apps/web/.prettierignore`    |

Both tools are npm dev dependencies of `@step/web`. They are installed together with all other frontend dependencies,
so no global installation is needed.

Formatting settings: 4 spaces indentation, line width 120, single quotes.

Only files below `src/step/apps/web` are linted and formatted. Other TypeScript, CSS or HTML files in the repository
(for example generated contracts or documentation layouts) are not touched.

## Where the Checks Run

| Where              | What happens                                                                          |
| ------------------ | ------------------------------------------------------------------------------------- |
| Editor, on save    | Oxlint fixes what it can, Prettier formats the file (VS Code, see below)              |
| `git commit`       | The `frontend-lint` pre-commit hook fixes and re-stages the changed frontend files    |
| Pull request in CI | The same pre-commit hook runs. A file that needs fixing fails the workflow            |

## Setup

1. Install the frontend dependencies once, from `src/step`:

    ```bash
    cd src/step
    npm ci
    ```

2. Install the VS Code extensions (also recommended in `.vscode/extensions.json`):

    - Prettier - Code formatter (`esbenp.prettier-vscode`)
    - Oxc (`oxc.oxc-vscode`)

3. Make sure the git hooks are installed (once per clone):

    ```bash
    pre-commit install
    ```

Without the editor extensions nothing breaks. Files are then fixed by the pre-commit hook at commit time instead of on
save.

## Running the Checks Manually

Run these from `src/step/apps/web`.

| Command                | Changes files | Description                                                |
| ---------------------- | ------------- | ---------------------------------------------------------- |
| `npm run lint`         | No            | Reports lint problems with Oxlint                          |
| `npm run lint:fix`     | Yes           | Fixes the lint problems that can be fixed automatically    |
| `npm run format:check` | No            | Lists the files that are not formatted with Prettier       |
| `npm run format`       | Yes           | Formats all frontend files with Prettier                   |

Check everything without changing any file:

```bash
npm run lint && npm run format:check && echo "ALL CLEAN"
```

Fix everything:

```bash
npm run lint:fix && npm run format
```

To see what Prettier would change in a single file:

```bash
npx prettier src/main.tsx | diff src/main.tsx -
```

### Running the Pre-Commit Hook Manually

Run these from the repository root.

```bash
# Only specific files
pre-commit run frontend-lint --files src/step/apps/web/src/main.tsx

# All frontend files
pre-commit run frontend-lint --all-files
```

The hook fixes files. The first run on an unformatted file therefore modifies it and reports the hook as failed. Run it
a second time to confirm that everything passes.

## Measuring the Run Time

Use the shell's `time` command in front of any of the commands above, from `src/step/apps/web`:

```bash
time npm run lint
time npm run format:check
```

For the complete hook as it runs on commit, from the repository root:

```bash
time pre-commit run frontend-lint --all-files
```

The `real` value is the elapsed time. The hook on a normal commit is faster than `--all-files`, because it only
processes the staged frontend files.

## What Happens on Commit

1. Git runs the pre-commit hooks for the staged files.
2. The `frontend-lint` hook runs `oxlint --fix` on staged `.ts` and `.tsx` files, then `prettier --write` on staged
   `.ts`, `.tsx`, `.css` and `.html` files.
3. Everything that was fixed automatically is staged again, and the commit goes through with the fixed files.
4. If Oxlint reports an error that cannot be fixed automatically, the commit is blocked. The terminal shows the rule,
   file and line. Fix the code by hand, stage it and commit again.

The hook is implemented in `tools/git_hooks/frontend_lint`. See the README there for details.

## CI

CI runs `pre-commit` on the changed files of a pull request. In CI the hook does not stage its fixes. A frontend file
that is not formatted or linted correctly modifies the working tree, the pre-commit run fails, and so does the pull
request workflow. To fix the pull request, run the manual fix commands above and push the result.

## Skipping the Hook

`git commit --no-verify` skips all pre-commit hooks locally. Avoid it. The same checks run in CI, so skipped issues
fail the pull request anyway.

## Troubleshooting

| Problem                                                | Solution                                                                  |
| ------------------------------------------------------ | ------------------------------------------------------------------------- |
| Hook fails with "Frontend dependencies are missing"    | Run `npm ci` in `src/step`                                                |
| Nothing is formatted on save                           | Install the Prettier and Oxc extensions, then reload the VS Code window   |
| Files outside `apps/web` are formatted on save         | Check that `prettier.requireConfig` is `true` in `.vscode/settings.json`  |
| `format:check` lists many files                        | Run `npm run format` once and commit the result                           |
| The hook is not run on commit                          | Run `pre-commit install` in the repository root                          |

## Known Limitations

- Prettier does not change the text of comments. A missing space after `//` is not corrected, because that is a lint
  rule and not a formatting rule.
- Only the Oxlint rules enabled in `.oxlintrc.json` are checked. To make linting stricter, enable more rules or rule
  categories there.
