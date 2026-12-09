# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Tests for SimHubCliAdapter (prepare_run, start_job, list_templates) against a fake CLI script that mimics
the SimHub CI client."""

from __future__ import annotations

import asyncio
import stat
from pathlib import Path

import pytest
from step_api.adapters.exceptions import SimHubCliError, SimHubTaskNotAvailableError
from step_api.adapters.simhub import cli_adapter
from step_api.adapters.simhub.cli_adapter import SimHubCliAdapter
from step_api.adapters.simhub.login_flows import LoginFlowRegistry, LoginFlowStatus

LOGIN_URL = "https://login.microsoftonline.com/tenant/oauth2/v2.0/authorize?state=abc"

FAKE_CLI = """#!/bin/bash
echo "$*" >> "$FAKE_LOG"
echo "${BROWSER-unset}" >> "$FAKE_BROWSER_LOG"
case "$1" in
  create-job)
    if [ "$FAKE_MODE" = "login" ]; then
      echo "using interactive browser authentication" >&2
      echo "$FAKE_LOGIN_URL" >&2
    fi
    if [ "$FAKE_MODE" = "job_fail" ]; then echo "auth failed" >&2; exit 3; fi
    if [ "$FAKE_MODE" = "hang" ]; then sleep 30; fi
    if [ "$FAKE_MODE" = "not_json" ]; then echo "no json here"; exit 0; fi
    if [ "$FAKE_MODE" = "job_without_id" ]; then echo '{"data": {"name": "test-job-harish"}}'; exit 0; fi
    echo '{"data": {"id": "job-1", "name": "test-job-harish", "state": "NEW", "replicas": [], "template_tags": '\
'{"visibility": "PROJECT", "deprecated": false}}}'
    ;;
  create-task)
    if [ "$FAKE_MODE" = "not_available" ]; then echo '{"status": "QUEUED"}'; else echo '{"status": "AVAILABLE"}'; fi
    ;;
  list-templates)
    if [ "$FAKE_MODE" = "login" ]; then
      echo "using interactive browser authentication" >&2
      echo "$FAKE_LOGIN_URL" >&2
    fi
    if [ "$FAKE_MODE" = "job_fail" ]; then echo "auth failed" >&2; exit 3; fi
    if [ "$FAKE_MODE" = "not_json" ]; then echo "no json here"; exit 0; fi
    if [ "$FAKE_MODE" = "no_templates" ]; then echo '{"total": 0, "data": []}'; exit 0; fi
    if [ "$FAKE_MODE" = "bad_shape" ]; then echo '{"total": 1, "data": "oops"}'; exit 0; fi
    echo '{"total": 3, "data": [
      {"id": "t-1", "name": "GATT", "version": "0.0.1", "tags": {"deprecated": false}, "deleted": false},
      {"id": "t-2", "name": "GATT", "version": "0.0.2", "tags": {"deprecated": true}, "deleted": false},
      {"id": "t-3", "name": "GATT_dev", "version": "2.0.0", "tags": {"deprecated": false}, "deleted": false},
      {"name": "no-id", "version": "1.0.0"}]}'
    ;;
  start-job)
    if [ "$FAKE_MODE" = "start_fail" ]; then echo "job not startable" >&2; exit 4; fi
    echo '{"status": "STARTED"}'
    ;;
esac
"""


@pytest.fixture
def fake_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    script = tmp_path / "simhub-fake"
    script.write_text(FAKE_CLI)
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    log = tmp_path / "calls.log"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("FAKE_BROWSER_LOG", str(tmp_path / "browser.log"))
    monkeypatch.setenv("FAKE_LOGIN_URL", LOGIN_URL)
    monkeypatch.setenv("FAKE_MODE", "ok")
    return script


def _adapter(cli: Path, registry: LoginFlowRegistry | None = None, timeout: float = 10.0) -> SimHubCliAdapter:
    return SimHubCliAdapter(
        registry or LoginFlowRegistry(),
        cli_path=cli,
        job_file=cli.parent / "job.json",
        timeout_seconds=timeout,
        project_id="project-1",
    )


def _calls(tmp_path: Path) -> list[str]:
    log = tmp_path / "calls.log"
    return log.read_text().splitlines() if log.exists() else []


def test_prepare_run_creates_job_then_available_task(fake_cli: Path, tmp_path: Path) -> None:
    registry = LoginFlowRegistry()
    job_id = asyncio.run(_adapter(fake_cli, registry).prepare_run("flow-1"))

    assert job_id == "job-1"
    calls = _calls(tmp_path)
    assert calls[1].startswith("create-task --job-id job-1 --task-name test-task-name")
    assert calls[1].endswith("--b64enc")
    state = registry.get("flow-1")
    assert state is not None
    assert state.status == LoginFlowStatus.COMPLETED


def test_cli_keeps_startup_browser_when_process_browser_is_overridden(
    fake_cli: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli_adapter, "_STARTUP_BROWSER", "/usr/local/bin/browser-helper")
    monkeypatch.setenv("BROWSER", "true")  # what CodeBeamer's device flow sets process-wide

    asyncio.run(_adapter(fake_cli).prepare_run(None))

    browsers = (tmp_path / "browser.log").read_text().splitlines()
    assert browsers
    assert set(browsers) == {"/usr/local/bin/browser-helper"}


def test_prepare_run_reports_login_url_printed_by_cli(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "login")
    seen: list[str] = []

    class RecordingRegistry(LoginFlowRegistry):
        def require_login(self, flow_id: str | None, auth_url: str) -> None:
            seen.append(auth_url)
            super().require_login(flow_id, auth_url)

    registry = RecordingRegistry()
    asyncio.run(_adapter(fake_cli, registry).prepare_run("flow-1"))

    assert seen == [LOGIN_URL]
    assert registry.get("flow-1") is not None


def test_prepare_run_raises_when_task_is_not_available(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "not_available")
    registry = LoginFlowRegistry()
    with pytest.raises(SimHubTaskNotAvailableError, match="QUEUED"):
        asyncio.run(_adapter(fake_cli, registry).prepare_run("flow-1"))

    state = registry.get("flow-1")
    assert state is not None
    assert state.status == LoginFlowStatus.FAILED


def test_prepare_run_skips_task_when_job_creation_fails(
    fake_cli: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_MODE", "job_fail")
    with pytest.raises(SimHubCliError, match="exited with code 3"):
        asyncio.run(_adapter(fake_cli).prepare_run("flow-1"))

    assert [call.split()[0] for call in _calls(tmp_path)] == ["create-job"]


def test_prepare_run_raises_when_cli_does_not_finish_in_time(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "hang")
    with pytest.raises(SimHubCliError, match="timed out"):
        asyncio.run(_adapter(fake_cli, timeout=0.5).prepare_run(None))


def test_prepare_run_raises_when_cli_output_is_not_json(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "not_json")
    with pytest.raises(SimHubCliError, match="no JSON object"):
        asyncio.run(_adapter(fake_cli).prepare_run(None))


def test_prepare_run_raises_when_job_response_has_no_id(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "job_without_id")
    with pytest.raises(SimHubCliError, match="did not contain an 'id'"):
        asyncio.run(_adapter(fake_cli).prepare_run(None))


def test_prepare_run_raises_when_cli_binary_is_missing(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    with pytest.raises(SimHubCliError, match="could not be started"):
        asyncio.run(_adapter(missing).prepare_run(None))


def test_start_job_runs_start_job_command_and_returns_json(fake_cli: Path, tmp_path: Path) -> None:
    result = asyncio.run(_adapter(fake_cli).start_job("c6c96986-0416-4ba1-aeeb-7fca70a33821"))

    assert result == {"status": "STARTED"}
    assert _calls(tmp_path) == ["start-job --job-id c6c96986-0416-4ba1-aeeb-7fca70a33821"]


def test_start_job_raises_when_cli_exits_with_error(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "start_fail")
    with pytest.raises(SimHubCliError, match="'start-job' exited with code 4"):
        asyncio.run(_adapter(fake_cli).start_job("job-1"))


def test_list_templates_passes_project_and_returns_id_name_version(fake_cli: Path, tmp_path: Path) -> None:
    registry = LoginFlowRegistry()
    templates = asyncio.run(_adapter(fake_cli, registry).list_templates("flow-1"))

    assert _calls(tmp_path) == ["list-templates --project-id project-1"]
    # The deprecated version and the entry without an id are left out.
    assert [(t.id, t.name, t.version) for t in templates] == [("t-1", "GATT", "0.0.1"), ("t-3", "GATT_dev", "2.0.0")]
    state = registry.get("flow-1")
    assert state is not None
    assert state.status == LoginFlowStatus.COMPLETED


def test_list_templates_passes_template_name_filter(fake_cli: Path, tmp_path: Path) -> None:
    asyncio.run(_adapter(fake_cli).list_templates(None, "GATT"))

    assert _calls(tmp_path) == ["list-templates --project-id project-1 --template-name GATT"]


def test_list_templates_raises_when_cli_fails(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "job_fail")
    registry = LoginFlowRegistry()
    with pytest.raises(SimHubCliError, match="exited with code 3"):
        asyncio.run(_adapter(fake_cli, registry).list_templates("flow-1"))

    state = registry.get("flow-1")
    assert state is not None
    assert state.status == LoginFlowStatus.FAILED


def test_list_templates_omits_project_flag_when_no_project_is_configured(fake_cli: Path, tmp_path: Path) -> None:
    adapter = SimHubCliAdapter(LoginFlowRegistry(), cli_path=fake_cli, job_file=fake_cli.parent / "job.json")

    asyncio.run(adapter.list_templates(None))

    assert _calls(tmp_path) == ["list-templates"]


def test_list_templates_returns_an_empty_list_when_the_project_has_no_templates(
    fake_cli: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_MODE", "no_templates")

    assert asyncio.run(_adapter(fake_cli).list_templates(None)) == []


def test_list_templates_reports_login_url_printed_by_cli(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "login")
    seen: list[str] = []

    class RecordingRegistry(LoginFlowRegistry):
        def require_login(self, flow_id: str | None, auth_url: str) -> None:
            seen.append(auth_url)
            super().require_login(flow_id, auth_url)

    registry = RecordingRegistry()
    templates = asyncio.run(_adapter(fake_cli, registry).list_templates("flow-1"))

    assert seen == [LOGIN_URL]
    assert [t.id for t in templates] == ["t-1", "t-3"]


def test_list_templates_raises_when_cli_output_is_not_json(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "not_json")
    registry = LoginFlowRegistry()

    with pytest.raises(SimHubCliError, match="no JSON object"):
        asyncio.run(_adapter(fake_cli, registry).list_templates("flow-1"))

    state = registry.get("flow-1")
    assert state is not None
    assert state.status == LoginFlowStatus.FAILED


def test_list_templates_raises_when_response_has_no_data_list(fake_cli: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_MODE", "bad_shape")

    with pytest.raises(SimHubCliError, match="did not contain a 'data' list"):
        asyncio.run(_adapter(fake_cli).list_templates(None))


def test_list_templates_raises_when_cli_binary_is_missing(tmp_path: Path) -> None:
    with pytest.raises(SimHubCliError, match="could not be started"):
        asyncio.run(_adapter(tmp_path / "does-not-exist").list_templates(None))


def _template(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {"id": "t-1", "name": "GATT", "version": "1.0.0"}
    entry.update({"tags": {"deprecated": False}, "deleted": False})
    entry.update(overrides)
    return entry


def test_parse_templates_keeps_only_id_name_and_version() -> None:
    entry = _template(vms=[{"name": "GATT_Windows", "sku": "Standard_D8as_v7"}], project={"name": "p"})

    templates = cli_adapter._parse_templates({"total": 1, "data": [entry]})

    assert [t.model_dump() for t in templates] == [{"id": "t-1", "name": "GATT", "version": "1.0.0"}]


def test_parse_templates_keeps_every_version_of_the_same_name() -> None:
    data = {"data": [_template(id="a", version="1.0.0"), _template(id="b", version="2.0.0")]}

    templates = cli_adapter._parse_templates(data)

    assert [(t.id, t.name, t.version) for t in templates] == [("a", "GATT", "1.0.0"), ("b", "GATT", "2.0.0")]


def test_parse_templates_skips_deleted_templates() -> None:
    assert cli_adapter._parse_templates({"data": [_template(deleted=True)]}) == []


def test_parse_templates_skips_deprecated_templates() -> None:
    assert cli_adapter._parse_templates({"data": [_template(tags={"deprecated": True})]}) == []


def test_parse_templates_keeps_templates_without_tags() -> None:
    entry = _template()
    del entry["tags"]

    assert len(cli_adapter._parse_templates({"data": [entry]})) == 1


@pytest.mark.parametrize("field", ["id", "name", "version"])
@pytest.mark.parametrize("bad_value", [None, "", "   ", 5])
def test_parse_templates_skips_entries_with_a_missing_or_blank_field(field: str, bad_value: object) -> None:
    assert cli_adapter._parse_templates({"data": [_template(**{field: bad_value})]}) == []


def test_parse_templates_ignores_entries_that_are_not_objects() -> None:
    assert cli_adapter._parse_templates({"data": ["oops", None, _template()]})[0].id == "t-1"


def test_parse_templates_returns_what_it_got_when_total_exceeds_the_page() -> None:
    templates = cli_adapter._parse_templates({"total": 25, "data": [_template()]})

    assert len(templates) == 1


@pytest.mark.parametrize("data", [{}, {"data": None}, {"data": "oops"}, {"data": {"id": "t-1"}}])
def test_parse_templates_raises_when_data_is_not_a_list(data: dict[str, object]) -> None:
    with pytest.raises(SimHubCliError, match="did not contain a 'data' list"):
        cli_adapter._parse_templates(data)
                                        
