# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Tests for MockSimHubAdapter: submit -> started, deterministic transitions
to running/stopped over elapsed time (via a fake clock, no real sleeping),
and not-found handling for unknown jobs.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pytest
from step_api.adapters.exceptions import TestbenchNotFoundError
from step_api.adapters.simhub.mock import MockSimHubAdapter
from step_api.adapters.testbench_port import CampaignSubmission, SimHubTemplate
from step_api.domain.models import Campaign, ExecutionStatus


class FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now


def _submission(name: str = "Nightly regression") -> CampaignSubmission:
    return CampaignSubmission(
        campaign=Campaign(
            id="camp-1",
            name=name,
            targetEnvironment="staging",
            createdAt=datetime.now(timezone.utc),
            createdBy="user-1",
        ),
        requirements=[],
        testCases=[],
        scenarios=[],
    )


def test_submit_campaign_returns_started_handle_with_job_id() -> None:
    async def run() -> None:
        adapter = MockSimHubAdapter()
        handle = await adapter.submit_campaign("token", _submission())
        assert handle.status == ExecutionStatus.STARTED
        assert handle.simHubJobId

    asyncio.run(run())


def test_status_transitions_from_started_to_running_to_stopped() -> None:
    async def run() -> None:
        clock = FakeClock()
        adapter = MockSimHubAdapter(queued_seconds=2.0, running_seconds=3.0, clock=clock)
        handle = await adapter.submit_campaign("token", _submission())
        job_id = handle.simHubJobId
        assert job_id is not None

        assert await adapter.get_status("token", job_id) == ExecutionStatus.STARTED

        clock.now = 2.5
        assert await adapter.get_status("token", job_id) == ExecutionStatus.RUNNING

        clock.now = 5.5
        assert await adapter.get_status("token", job_id) == ExecutionStatus.STOPPED

    asyncio.run(run())


def test_get_status_raises_not_found_for_unknown_job_id() -> None:
    async def run() -> None:
        adapter = MockSimHubAdapter()
        with pytest.raises(TestbenchNotFoundError):
            await adapter.get_status("token", "missing")

    asyncio.run(run())


def test_list_templates_returns_templates_with_id_name_and_version() -> None:
    templates = asyncio.run(MockSimHubAdapter().list_templates("flow-1"))

    assert templates
    assert all(isinstance(t, SimHubTemplate) for t in templates)
    assert all(t.id and t.name and t.version for t in templates)


def test_list_templates_has_unique_ids() -> None:
    templates = asyncio.run(MockSimHubAdapter().list_templates(None))

    assert len({t.id for t in templates}) == len(templates)


def test_list_templates_has_a_template_with_several_versions() -> None:
    # Lets the version dropdown be tried in mock mode.
    templates = asyncio.run(MockSimHubAdapter().list_templates(None))

    versions = [t.version for t in templates if t.name == "GATT_Windows_only_no_gpu_dev"]
    assert versions == ["1.0.1", "2.0.0"]


def test_list_templates_filters_by_template_name() -> None:
    templates = asyncio.run(MockSimHubAdapter().list_templates(None, "GATT"))

    assert templates
    assert {t.name for t in templates} == {"GATT"}


def test_list_templates_returns_nothing_for_an_unknown_template_name() -> None:
    assert asyncio.run(MockSimHubAdapter().list_templates(None, "does-not-exist")) == []
  
