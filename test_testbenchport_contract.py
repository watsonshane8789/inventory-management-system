# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Contract tests for ITestbenchPort: every implementation listed in
ADAPTER_FACTORIES must satisfy this suite unmodified. When a real adapter is
added, add its factory to ADAPTER_FACTORIES - do not change the tests
themselves.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timezone

import pytest
from step_api.adapters.exceptions import TestbenchNotFoundError
from step_api.adapters.simhub.mock import MockSimHubAdapter
from step_api.adapters.testbench_port import CampaignSubmission, ITestbenchPort, SimHubTemplate
from step_api.domain.models import Campaign, ExecutionStatus

ADAPTER_FACTORIES: list[Callable[[], ITestbenchPort]] = [MockSimHubAdapter]


@pytest.fixture(params=ADAPTER_FACTORIES, ids=lambda factory: factory.__name__)
def adapter(request: pytest.FixtureRequest) -> ITestbenchPort:
    factory: Callable[[], ITestbenchPort] = request.param
    return factory()


def _submission() -> CampaignSubmission:
    return CampaignSubmission(
        campaign=Campaign(
            id="camp-1",
            name="Contract test campaign",
            targetEnvironment="staging",
            createdAt=datetime.now(timezone.utc),
            createdBy="user-1",
        ),
        requirements=[],
        testCases=[],
        scenarios=[],
    )


def test_submit_campaign_returns_a_handle_with_a_job_id(adapter: ITestbenchPort) -> None:
    async def run() -> None:
        handle = await adapter.submit_campaign("token", _submission())
        assert handle.simHubJobId
        assert isinstance(handle.status, ExecutionStatus)

    asyncio.run(run())


def test_get_status_of_a_submitted_job_returns_a_valid_status(adapter: ITestbenchPort) -> None:
    async def run() -> None:
        handle = await adapter.submit_campaign("token", _submission())
        assert handle.simHubJobId is not None
        status = await adapter.get_status("token", handle.simHubJobId)
        assert isinstance(status, ExecutionStatus)

    asyncio.run(run())


def test_get_status_raises_not_found_for_unknown_execution_id(adapter: ITestbenchPort) -> None:
    async def run() -> None:
        with pytest.raises(TestbenchNotFoundError):
            await adapter.get_status("token", "does-not-exist")

    asyncio.run(run())


def test_list_templates_returns_templates_with_id_name_and_version(adapter: ITestbenchPort) -> None:
    async def run() -> None:
        templates = await adapter.list_templates(None)
        assert all(isinstance(t, SimHubTemplate) for t in templates)
        assert all(t.id and t.name and t.version for t in templates)

    asyncio.run(run())


def test_list_templates_only_returns_the_requested_template_name(adapter: ITestbenchPort) -> None:
    async def run() -> None:
        everything = await adapter.list_templates(None)
        if not everything:
            pytest.skip("adapter has no templates to filter")
        wanted = everything[0].name
        filtered = await adapter.list_templates(None, wanted)
        assert filtered
        assert {t.name for t in filtered} == {wanted}

    asyncio.run(run())
  
