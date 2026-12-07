- GET /simhub/templates: the SimHub templates (name, version, id) offered in the "New campaign" form. The SimHub CLI
  runs in the adapter; this route only forwards the call and maps failures to HTTP errors.

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request            # line 19 (add Header, HTTPException, Query)
from pydantic import BaseModel, ConfigDict, Field

from step_api.adapters.exceptions import TestbenchError                                  # line 22 (new)
from step_api.adapters.simhub.login_flows import LoginFlowRegistry, LoginFlowStatus
from step_api.adapters.testbench_port import ITestbenchPort, SimHubTemplate              # line 24 (new)
from step_api.api.campaigns import LOGIN_FLOW_HEADER                                     # line 25 (new)
from step_api.dependencies import get_testbench_adapter                                  # line 26 (new)
from step_api.logger import get_logger   

logger = get_logger(__name__)

@router.get("/templates", response_model=list[SimHubTemplate])
async def list_templates(
    testbench: Annotated[ITestbenchPort, Depends(get_testbench_adapter)],
    template_name: Annotated[str | None, Query(alias="templateName")] = None,
    login_flow_id: Annotated[str | None, Header(alias=LOGIN_FLOW_HEADER)] = None,
) -> list[SimHubTemplate]:
    logger.debug("GET /simhub/templates templateName=%s", template_name)
    try:
        return await testbench.list_templates(login_flow_id, template_name)
    except TestbenchError as exc:
        logger.warning("Listing SimHub templates failed: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
