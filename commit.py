# ============================================================================================================
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Lint and format staged frontend files with oxlint and Prettier.

Convention: only files below ``src/step/apps/web`` are checked. ``oxlint --fix`` runs on TS/TSX files and
``prettier --write`` runs on TS, TSX, CSS and HTML files. Auto-fixed files are staged again so
they become part of the commit. Pre-commit fails the hook when a tool reports errors it cannot fix.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]
WEB_DIR = "src/step/apps/web"
NODE_MODULES_DIR = "src/step/node_modules"
OXLINT_SUFFIXES = (".ts", ".tsx")
PRETTIER_SUFFIXES = (".ts", ".tsx", ".css", ".html")


def select_files(files: Sequence[str], suffixes: tuple[str, ...]) -> list[str]:
    """Return the files below the web app directory with one of the given suffixes, relative to that directory."""
    prefix = f"{WEB_DIR}/"
    return [f[len(prefix) :] for f in files if f.startswith(prefix) and f.endswith(suffixes)]


def run_tool(root: Path, command: list[str]) -> int:
    """Run an npm-installed tool from the web app directory and return its exit code."""
    completed = subprocess.run(["npx", "--no-install", *command], cwd=root / WEB_DIR, check=False)  # noqa: S603, S607
    return completed.returncode


def stage_files(root: Path, files: Sequence[str]) -> int:
    """Stage the given repository-relative files so that auto-fixes become part of the commit."""
    completed = subprocess.run(["git", "add", "--", *files], cwd=root, check=False)  # noqa: S603, S607
    return completed.returncode


def main(argv: Sequence[str] | None = None, root: Path = REPO_ROOT, *, stage: bool | None = None) -> int:
    """Run oxlint and Prettier on the given repository-relative files and return the exit code.

    Auto-fixed files are staged again, so they are part of the commit. This is skipped in CI (``CI`` is set), where
    a modified file must fail the pre-commit run instead.
    """
    files = sys.argv[1:] if argv is None else list(argv)
    stage = not os.environ.get("CI") if stage is None else stage
    lint_files = select_files(files, OXLINT_SUFFIXES)
    format_files = select_files(files, PRETTIER_SUFFIXES)
    if not lint_files and not format_files:
        return 0

    if not (root / NODE_MODULES_DIR).is_dir():
        sys.stderr.write(f"Frontend dependencies are missing. Run 'npm ci' in {NODE_MODULES_DIR.rsplit('/', 1)[0]}.\n")
        return 1

    exit_code = 0
    if lint_files:
        exit_code |= run_tool(root, ["oxlint", "--fix", *lint_files])
    if format_files:
        exit_code |= run_tool(root, ["prettier", "--write", *format_files])
    if exit_code:
        return 1
    if stage:
        return stage_files(root, [f for f in files if select_files([f], PRETTIER_SUFFIXES)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
