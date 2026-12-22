# ============================================================================================================
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Tests for the frontend lint and format hook."""

from pathlib import Path
from unittest import mock

import pytest

if __package__:
    from . import frontend_lint
else:
    import frontend_lint

WEB = frontend_lint.WEB_DIR
TS_FILE = f"{WEB}/src/main.tsx"
CSS_FILE = f"{WEB}/src/styles/global.css"
HTML_FILE = f"{WEB}/index.html"
OTHER_TS_FILE = "src/step/packages/contracts/src/generated/api.ts"
DOC_HTML_FILE = "docs/external/layout/page.html"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Return a fake repository root with installed frontend dependencies."""
    (tmp_path / frontend_lint.NODE_MODULES_DIR).mkdir(parents=True)
    return tmp_path


def test_select_files_keeps_only_web_files_with_matching_suffix() -> None:
    files = [TS_FILE, CSS_FILE, OTHER_TS_FILE, DOC_HTML_FILE, f"{WEB}/package.json"]

    prettier_files = frontend_lint.select_files(files, frontend_lint.PRETTIER_SUFFIXES)
    oxlint_files = frontend_lint.select_files(files, frontend_lint.OXLINT_SUFFIXES)

    assert prettier_files == ["src/main.tsx", "src/styles/global.css"]
    assert oxlint_files == ["src/main.tsx"]


def test_no_relevant_files_returns_zero_without_running_tools(root: Path) -> None:
    with mock.patch.object(frontend_lint, "run_tool") as run_tool:
        assert frontend_lint.main([OTHER_TS_FILE, DOC_HTML_FILE], root, stage=False) == 0

    run_tool.assert_not_called()


def test_runs_oxlint_before_prettier_on_the_right_files(root: Path) -> None:
    with mock.patch.object(frontend_lint, "run_tool", return_value=0) as run_tool:
        assert frontend_lint.main([TS_FILE, CSS_FILE, HTML_FILE], root, stage=False) == 0

    assert run_tool.call_args_list == [
        mock.call(root, ["oxlint", "--fix", "src/main.tsx"]),
        mock.call(root, ["prettier", "--write", "src/main.tsx", "src/styles/global.css", "index.html"]),
    ]


def test_css_only_change_skips_oxlint(root: Path) -> None:
    with mock.patch.object(frontend_lint, "run_tool", return_value=0) as run_tool:
        assert frontend_lint.main([CSS_FILE], root, stage=False) == 0

    run_tool.assert_called_once_with(root, ["prettier", "--write", "src/styles/global.css"])


def test_oxlint_failure_blocks_commit_but_prettier_still_runs(root: Path) -> None:
    with mock.patch.object(frontend_lint, "run_tool", side_effect=[1, 0]) as run_tool:
        assert frontend_lint.main([TS_FILE], root, stage=False) == 1

    assert run_tool.call_count == 2


def test_prettier_failure_blocks_commit(root: Path) -> None:
    with mock.patch.object(frontend_lint, "run_tool", side_effect=[0, 2]):
        assert frontend_lint.main([TS_FILE], root, stage=False) == 1


def test_missing_node_modules_blocks_commit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with mock.patch.object(frontend_lint, "run_tool") as run_tool:
        assert frontend_lint.main([TS_FILE], tmp_path, stage=False) == 1

    run_tool.assert_not_called()
    assert "npm ci" in capsys.readouterr().err


def test_auto_fixed_files_are_staged_after_success(root: Path) -> None:
    with (
        mock.patch.object(frontend_lint, "run_tool", return_value=0),
        mock.patch.object(frontend_lint, "stage_files", return_value=0) as stage_files,
    ):
        assert frontend_lint.main([TS_FILE, OTHER_TS_FILE], root, stage=True) == 0

    stage_files.assert_called_once_with(root, [TS_FILE])


def test_nothing_is_staged_when_a_tool_fails(root: Path) -> None:
    with (
        mock.patch.object(frontend_lint, "run_tool", side_effect=[1, 0]),
        mock.patch.object(frontend_lint, "stage_files") as stage_files,
    ):
        assert frontend_lint.main([TS_FILE], root, stage=True) == 1

    stage_files.assert_not_called()


def test_nothing_is_staged_in_ci(root: Path) -> None:
    with (
        mock.patch.dict("os.environ", {"CI": "true"}),
        mock.patch.object(frontend_lint, "run_tool", return_value=0),
        mock.patch.object(frontend_lint, "stage_files") as stage_files,
    ):
        assert frontend_lint.main([TS_FILE], root) == 0

    stage_files.assert_not_called()
