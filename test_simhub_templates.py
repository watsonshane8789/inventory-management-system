# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Tests for GET /api/v1/simhub/templates through the full FastAPI app (mock, recording and failing adapters)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from step_api.adapters.exceptions import SimHubCliError
from step_api.adapters.simhub.mock import MockSimHubAdapter
from step_api.adapters.testbench_port import SimHubTemplate
from step_api.api.campaigns import LOGIN_FLOW_HEADER
from step_api.app import create_app
from step_api.config import Settings

URL = "/api/v1/simhub/templates"


class RecordingAdapter(MockSimHubAdapter):
    """Mock adapter that remembers how list_templates was called."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str | None, str | None]] = []

    async def list_templates(self, flow_id: str | None, template_name: str | None = None) -> list[SimHubTemplate]:
        self.calls.append((flow_id, template_name))
        return await super().list_templates(flow_id, template_name)


class FailingAdapter(MockSimHubAdapter):
    async def list_templates(self, flow_id: str | None, template_name: str | None = None) -> list[SimHubTemplate]:
        raise SimHubCliError("SimHub CLI 'list-templates' exited with code 3: auth failed")


def _client(tmp_path: Path, adapter: MockSimHubAdapter | None = None) -> TestClient:
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path / 'test.db'}")
    app = create_app(settings)
    if adapter is not None:
        app.state.testbench_adapter = adapter
    return TestClient(app)


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return _client(tmp_path)


def test_returns_200_with_one_entry_per_template_version(client: TestClient) -> None:
    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body
    versions = [item["version"] for item in body if item["name"] == "GATT_Windows_only_no_gpu_dev"]
    assert versions == ["1.0.1", "2.0.0"]


def test_each_entry_contains_only_id_name_and_version(client: TestClient) -> None:
    body = client.get(URL).json()

    assert all(set(item) == {"id", "name", "version"} for item in body)
    assert all(item["id"] and item["name"] and item["version"] for item in body)


def test_filters_by_template_name(client: TestClient) -> None:
    response = client.get(URL, params={"templateName": "GATT"})

    assert response.status_code == 200
    assert {item["name"] for item in response.json()} == {"GATT"}


def test_unknown_template_name_returns_an_empty_list(client: TestClient) -> None:
    response = client.get(URL, params={"templateName": "does-not-exist"})

    assert response.status_code == 200
    assert response.json() == []


def test_forwards_login_flow_id_and_template_name_to_the_adapter(tmp_path: Path) -> None:
    adapter = RecordingAdapter()

    client = _client(tmp_path, adapter)

    response = client.get(URL, params={"templateName": "GATT"}, headers={LOGIN_FLOW_HEADER: "flow-1"})

    assert response.status_code == 200
    assert adapter.calls == [("flow-1", "GATT")]


def test_passes_none_when_no_header_or_filter_is_sent(tmp_path: Path) -> None:
    adapter = RecordingAdapter()

    _client(tmp_path, adapter).get(URL)

    assert adapter.calls == [(None, None)]


def test_returns_502_with_the_reason_when_the_cli_fails(tmp_path: Path) -> None:
    response = _client(tmp_path, FailingAdapter()).get(URL)

    assert response.status_code == 502
    assert "auth failed" in response.json()["detail"]
  
