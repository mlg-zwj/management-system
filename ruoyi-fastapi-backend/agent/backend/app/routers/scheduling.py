"""Scheduling interaction routes for the Agent conversation."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.app.agent import AgentMessageResponse, AgentService
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_service,
    get_current_erp_user,
    require_session_owner,
)
from backend.app.services import SessionSnapshot

router = APIRouter(prefix="/api/sessions", tags=["scheduling"])

PRODUCTION_PLANNER_ROLE_KEYS = {
    "production_planner",
    "production_user",
    "entrust_production_user",
    "scheduling_planner",
    "scheduling_user",
    "scheduler",
    "planner",
}
SCHEDULING_PREPLAN_PERMISSIONS = {
    "scheduling:preplan:preview",
    "scheduling:preplan:query",
    "scheduling:order:list",
}


@router.post("/{session_id}/scheduling/actions", response_model=AgentMessageResponse)
async def submit_scheduling_action(
    session_id: str,
    body: dict[str, Any],
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    del session_id
    _require_scheduling_preplan_permission(erp_user)
    payload = dict(body) if isinstance(body, dict) else {}
    return await agent_service.submit_scheduling_interaction(
        snapshot=snapshot,
        payload=payload,
        trace_id=request.headers.get("x-trace-id"),
    )


def _require_scheduling_preplan_permission(erp_user: ErpUserContext) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permissions & SCHEDULING_PREPLAN_PERMISSIONS or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail="当前 ERP 用户没有排产预排产权限。")
