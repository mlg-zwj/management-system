"""External ERP design-upload status sync endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.dependencies import get_agent_task_service
from backend.app.modules.procurement.adapters import design_task_projection
from backend.app.platform.tasks.schemas import AgentTaskCreate
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.routers.external_procurement import require_external_procurement_token

router = APIRouter(prefix="/api/external/design-upload", tags=["external-design-upload"])


class ExternalDesignStatusBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: str = Field(min_length=1)
    requestId: int | str | None = None
    designOrderId: int | str | None = None
    requestNo: str | None = None
    orderNo: str | None = None
    moldNo: str | None = None
    parseSessionId: str | None = None
    idempotencyKey: str | None = None
    fileName: str | None = None
    displayFileName: str | None = None
    sheetType: str | None = None
    importStatus: str | None = None
    comment: str | None = None
    reason: str | None = None
    missingItems: list[Any] = Field(default_factory=list)
    errors: list[Any] = Field(default_factory=list)
    warnings: list[Any] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


@router.post("/status", dependencies=[Depends(require_external_procurement_token)])
async def sync_external_design_status(
    body: ExternalDesignStatusBody,
    agent_tasks: Annotated[AgentTaskService, Depends(get_agent_task_service)],
) -> dict[str, Any]:
    payload = _model_payload(body)
    status = str(body.status or "").strip().lower()
    tasks: list[AgentTaskCreate] = []
    event_type = "design_status.synced"

    if status in {"import_issue", "import_needs_fix", "maintenance_required"}:
        tasks = design_task_projection.design_import_issue_tasks(payload)
        event_type = "design_import.issue.projected"
    elif status in {"import_resolved", "imported", "submitted"}:
        tasks = design_task_projection.design_import_issue_resolved_tasks(payload)
        event_type = "design_import.issue.resolved"
    elif status in {"approval_rejected", "rejected"}:
        task = design_task_projection.design_approval_rework_task({**payload, "action": "reject"})
        tasks = [task] if task is not None else []
        event_type = "design_approval.rework.projected"
    elif status in {"approval_approved", "approved", "rework_resubmitted", "resubmitted"}:
        task = _design_rework_done_task(payload, status=status)
        tasks = [task] if task is not None else []
        event_type = "design_approval.rework.resolved"
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported design status: {body.status}")

    for task in tasks:
        await agent_tasks.upsert_task_by_source(task, event_type=event_type)
    return {"ok": True, "status": status, "taskCount": len(tasks)}


def _design_rework_done_task(payload: dict[str, Any], *, status: str) -> AgentTaskCreate | None:
    request_id = _first_text(payload.get("requestId"), payload.get("designOrderId"))
    if not request_id:
        return None
    request_no = _first_text(payload.get("requestNo"), payload.get("orderNo")) or request_id
    summary = (
        "Design upload was resubmitted; rework task is closed."
        if status in {"rework_resubmitted", "resubmitted"}
        else "Design approval passed; rework task is closed."
    )
    return AgentTaskCreate(
        domain="design",
        task_type="design_upload_rework",
        source_system="erp_workflow",
        source_biz_type="design_order",
        source_biz_id=str(request_id),
        role_key=design_task_projection.DESIGN_USER_ROLE_KEY,
        status="done",
        priority=0,
        title=f"Design upload rework: {request_no}",
        summary=summary,
        payload={
            "requestId": str(request_id),
            "requestNo": request_no,
            "moldNo": payload.get("moldNo"),
            "orderNo": payload.get("orderNo"),
            "status": status,
            "erpRoute": f"/design/order/index?requestId={request_id}",
            "nextAction": "No rework task remains pending.",
        },
        correlation_id=f"design-rework:{request_id}",
    )


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _first_text(*values: Any) -> str | None:
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None
