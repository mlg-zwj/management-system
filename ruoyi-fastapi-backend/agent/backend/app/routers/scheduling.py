"""Scheduling interaction routes for the Agent conversation."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.app.agent import AgentMessageResponse, AgentService
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_service,
    get_audit_log_writer,
    get_current_erp_user,
    require_session_owner,
)
from backend.app.services import AuditLogWriter, SessionSnapshot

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
SCHEDULING_WRITE_ACTION_TYPES = {
    "scheduling.formal_schedule.confirm",
    "scheduling.batch_schedule.confirm",
    "scheduling.outsource.confirm",
}
SCHEDULING_WRITE_PERMISSIONS = {
    "scheduling:formal:write",
    "scheduling:batch:write",
    "scheduling:outsource:write",
    "scheduling:write",
}


@router.post("/{session_id}/scheduling/actions", response_model=AgentMessageResponse)
async def submit_scheduling_action(
    session_id: str,
    body: dict[str, Any],
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    payload = dict(body) if isinstance(body, dict) else {}
    action_type = str(payload.get("actionType") or payload.get("action_type") or "").strip()
    if action_type in SCHEDULING_WRITE_ACTION_TYPES:
        _require_scheduling_write_permission(erp_user)
    else:
        _require_scheduling_preplan_permission(erp_user)
    response = await agent_service.submit_scheduling_interaction(
        snapshot=snapshot,
        payload=payload,
        trace_id=request.headers.get("x-trace-id"),
    )
    if action_type in SCHEDULING_WRITE_ACTION_TYPES:
        values = payload.get("values") if isinstance(payload.get("values"), dict) else payload
        await audit_log.write(
            action="scheduling.action",
            resource_type="agent_session",
            actor_user_id=snapshot.user_id,
            actor_ip=request.client.host if request.client else None,
            resource_id=session_id,
            metadata={
                "decision": response.decision,
                "actionType": action_type,
                "confirmed": payload.get("confirmed"),
                "idempotencyKey": values.get("idempotencyKey") or values.get("idempotency_key"),
            },
        )
    return response


def _require_scheduling_preplan_permission(erp_user: ErpUserContext) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permissions & SCHEDULING_PREPLAN_PERMISSIONS or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail="当前 ERP 用户没有排产预排产权限。")


def _require_scheduling_write_permission(erp_user: ErpUserContext) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permissions & SCHEDULING_WRITE_PERMISSIONS or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail="当前 ERP 用户没有排产写入权限，不能执行正式排产或委外写入。")
