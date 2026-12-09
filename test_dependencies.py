# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Regression tests for singleton wiring in app.state: MockSimHubAdapter
tracks job state on itself, and CampaignRepository owns a SQLAlchemy engine/
connection pool - create_app() must construct exactly one shared instance of
each (not a fresh instance per request), or state/pooling would break.
"""

from __future__ import annotations

from step_api.adapters.simhub.cli_adapter import SimHubCliAdapter
from step_api.adapters.simhub.mock import MockSimHubAdapter
from step_api.app import create_app
from step_api.config import Settings
from step_api.dependencies import get_campaign_repository, get_testbench_adapter
from step_api.persistence.async_repository import AsyncCampaignRepository


class _FakeApp:
    def __init__(self, state: object) -> None:
        self.state = state


class _FakeRequest:
    def __init__(self, app: object) -> None:
        self.app = app


def test_testbench_adapter_is_a_shared_singleton_across_requests() -> None:
    app = create_app(Settings(_env_file=None, database_url="sqlite://"))
    assert isinstance(app.state.testbench_adapter, MockSimHubAdapter)

    first = get_testbench_adapter(_FakeRequest(app))  # type: ignore[arg-type]
    second = get_testbench_adapter(_FakeRequest(app))  # type: ignore[arg-type]
    assert first is second is app.state.testbench_adapter


def test_campaign_repository_is_a_shared_singleton_across_requests() -> None:
    app = create_app(Settings(_env_file=None, database_url="sqlite://"))
    assert isinstance(app.state.campaign_repository, AsyncCampaignRepository)

    first = get_campaign_repository(_FakeRequest(app))  # type: ignore[arg-type]
    second = get_campaign_repository(_FakeRequest(app))  # type: ignore[arg-type]
    assert first is second is app.state.campaign_repository


def test_real_mode_passes_the_configured_simhub_project_to_the_cli_adapter() -> None:
    settings = Settings(
        _env_file=None,
        database_url="sqlite://",
        simhub_mode="real",
        simhub_cli_path="/tmp/simhub-fake",
        simhub_project_id="project-42",
    )

    adapter = create_app(settings).state.testbench_adapter

    assert isinstance(adapter, SimHubCliAdapter)
    assert adapter._project_id == "project-42"  # noqa: SLF001 - no public accessor, the wiring is what is under test


def test_real_mode_uses_the_default_simhub_project_when_none_is_configured() -> None:
    settings = Settings(
        _env_file=None, database_url="sqlite://", simhub_mode="real", simhub_cli_path="/tmp/simhub-fake"
    )

    adapter = create_app(settings).state.testbench_adapter

    assert isinstance(adapter, SimHubCliAdapter)
    assert adapter._project_id == settings.simhub_project_id  # noqa: SLF001
