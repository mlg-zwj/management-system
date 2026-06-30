"""根据前端用户决策恢复采购工作流的路由。"""

from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent import AgentMessageResponse, AgentService
from backend.app.agent.policy import (
    CAPABILITY_PROCUREMENT,
    CAPABILITY_SUPPLIER_REPLY,
    policy_for_role,
)
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_service,
    get_current_auth_user_optional,
    get_current_erp_user,
    get_current_erp_user_optional,
    get_event_store,
    get_session_state_service,
    require_session_owner,
)
from backend.app.events.schemas import StandardEvent
from backend.app.services import EventStore, SessionSnapshot, SessionStateService
from backend.app.services.cost_sheet_preview import parse_cost_sheet_preview
from backend.app.workflow.procurement.client import ProcurementApiClient

router = APIRouter(prefix="/api/sessions", tags=["procurement"])
UTC = timezone.utc

DESIGN_UPLOAD_ROLE_KEYS = {"design_user"}
DESIGN_UPLOAD_PERMISSIONS = {"design:upload:parse", "design:upload:import"}
DESIGN_APPROVAL_ROLE_KEYS = {"design_manager"}
PURCHASE_APPROVAL_ROLE_KEYS = {
    "purchase_manager",
    "general_manager",
}
APPROVAL_PERMISSIONS = {
    "design:order:list",
    "design:order:approve",
    "purchase:approval:list",
    "purchase:approval:approve",
    "purchase:priceApproval:list",
    "purchase:priceApproval:approve",
    "purchase:priceApproval:reject",
}
PRODUCTION_PLANNER_ROLE_KEYS = {
    "production_planner",
}


class ReceiveSiteAssignment(BaseModel):
    """用户为一个采购拆单分组选择的收货点。"""

    targetGroupKey: str = Field(min_length=1)
    receiveSiteId: int | str | None = None
    receiveSiteName: str | None = None
    receiveSiteType: str | None = None
    receiveAddressSnapshot: str | None = None


class SubmitReceiveSitesBody(BaseModel):
    assignments: list[ReceiveSiteAssignment] = Field(min_length=1)


class SupplierResponseBody(BaseModel):
    groupId: int
    supplierId: int | None = None
    supplierName: str | None = None
    accepted: bool
    finalConfirmedPrice: float | None = None
    deliveryDate: str | None = None
    promisedDeliveryDate: str | None = None
    remark: str | None = None


class DesignImportConfirmBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    accepted: bool
    remark: str | None = None
    urgencyLevel: str | None = None
    importMode: str | None = None
    designOrderType: str | None = None
    designOrderSubType: str | None = None
    previewRowsPatch: Any | None = None


class ApprovalDetailBody(BaseModel):
    requestId: int | str
    instanceId: int | str | None = None
    taskId: int | str | None = None
    sourceMode: str | None = None


class ApprovalActionBody(BaseModel):
    action: str
    requestId: int | str | None = None
    taskId: int | str | None = None
    sourceMode: str | None = None
    comment: str | None = None
    expectedDate: str | None = None
    idempotencyKey: str | None = None


class DesignOrderScrapDecisionBody(BaseModel):
    decision: str
    scrapInventoryId: int | str | None = None
    usedQuantity: int | float | str | None = None
    matchNote: str | None = None


class AccountPermissionApplyBody(BaseModel):
    changeId: str
    accepted: bool | None = None
    action: str | None = None
    idempotencyKey: str | None = None


@router.post("/{session_id}/procurement/design-upload/parse", response_model=AgentMessageResponse)
async def parse_design_upload(
    session_id: str,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
    file: Annotated[UploadFile, File()],
    sheet_type: Annotated[str, Form(alias="sheetType")] = "",
    design_order_type: Annotated[str, Form(alias="designOrderType")] = "new_model",
    design_order_sub_type: Annotated[str | None, Form(alias="designOrderSubType")] = None,
) -> AgentMessageResponse:
    del session_id
    _require_erp_permission(erp_user, "design:upload:parse", "当前 ERP 用户没有设计上传解析权限。")
    target_dir = Path(get_settings().workspace_root) / str(snapshot.id) / "tmp" / "design_upload"
    target_dir.mkdir(parents=True, exist_ok=True)
    original_filename = _display_filename(file.filename or "design_upload")
    target = target_dir / f"{uuid4().hex}_{_safe_filename(original_filename)}"
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    return await agent_service.parse_procurement_design_upload(
        snapshot=snapshot,
        trace_id=request.headers.get("x-trace-id") or "",
          file_path=target,
          original_filename=original_filename,
          sheet_type=sheet_type.strip() or "steel_plate",
          design_order_type=design_order_type.strip() or "new_model",
          design_order_sub_type=(design_order_sub_type or "").strip() or None,
          bearer_token=erp_user.token,
      )


@router.post("/{session_id}/production/mold-zip/import")
async def import_production_mold_zip(
    session_id: str,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
    file: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    _require_mold_import_permission(
        erp_user,
        "system:mold:add",
        "当前 ERP 用户没有模具 ZIP 导入权限。",
    )
    if not str(file.filename or "").lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="仅支持上传 ZIP 文件。")
    target_dir = Path(get_settings().workspace_root) / str(snapshot.id) / "tmp" / "mold_zip"
    target_dir.mkdir(parents=True, exist_ok=True)
    original_filename = _display_filename(file.filename or "mold.zip")
    target = target_dir / f"{uuid4().hex}_{_safe_filename(original_filename)}"
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    result = await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=600.0,
        ).import_mold_zip,
        target,
        original_filename,
    )
    await _persist_mold_zip_import_state(
        session_id=session_id,
        session_state=session_state,
        event_store=event_store,
        snapshot=snapshot,
        task=result if isinstance(result, dict) else {},
        zip_file_name=original_filename,
    )
    return result


@router.post("/{session_id}/production/cost-sheet/preview")
async def preview_production_cost_sheet(
    session_id: str,
    request: Request,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
    file: Annotated[UploadFile, File()],
    sheet_scope: Annotated[str, Form(alias="sheetScope")] = "first",
    preview_limit: Annotated[int, Form(alias="previewLimit")] = 200,
) -> dict[str, Any]:
    _require_production_cost_sheet_permission(
        erp_user,
        "production:workOrder:list",
        "当前 ERP 用户没有排产核算清单预览权限。",
    )
    original_filename = _display_filename(file.filename or "cost_sheet.xlsx")
    if not original_filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="仅支持上传 .xlsx 或 .xls 文件。")

    settings = get_settings()
    session_workspace = Path(settings.workspace_root) / str(snapshot.id)
    target_dir = session_workspace / "tmp" / "cost_sheet"
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_filename = _safe_filename(original_filename)
    original_suffix = Path(original_filename).suffix.lower()
    if original_suffix and not safe_filename.lower().endswith(original_suffix):
        safe_filename = f"{safe_filename}{original_suffix}"
    target = target_dir / f"{uuid4().hex}_{safe_filename}"
    size_bytes = 0
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            size_bytes += len(chunk)
            if size_bytes > settings.max_upload_size_bytes:
                output.close()
                target.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="文件超过最大上传限制。")
            output.write(chunk)

    try:
        relative_path = str(target.relative_to(session_workspace)).replace("\\", "/")
        preview = await asyncio.to_thread(
            parse_cost_sheet_preview,
            target,
            original_filename=original_filename,
            stored_filename=target.name,
            relative_path=relative_path,
            content_type=file.content_type,
            sheet_scope=sheet_scope,
            preview_limit=preview_limit,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    message = _cost_sheet_preview_message(preview)
    message_payload = await _persist_cost_sheet_preview_state(
        session_id=session_id,
        session_state=session_state,
        event_store=event_store,
        snapshot=snapshot,
        preview=preview,
        assistant_message=message,
        trace_id=request.headers.get("x-trace-id"),
    )
    return {
        "ok": True,
        "preview": preview,
        "assistantMessage": message,
        "messageId": message_payload.get("id"),
        "message": message_payload,
    }


@router.get("/{session_id}/production/mold-zip/import-task/{task_id}")
async def get_production_mold_zip_import_task(
    session_id: str,
    task_id: str,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    _require_mold_import_permission(
        erp_user,
        "system:mold:query",
        "当前 ERP 用户没有模具 ZIP 进度查询权限。",
    )
    result = await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).get_mold_import_task,
        task_id,
    )
    await _persist_mold_zip_import_state(
        session_id=session_id,
        session_state=session_state,
        event_store=event_store,
        snapshot=snapshot,
        task=result if isinstance(result, dict) else {},
    )
    return result


@router.get("/{session_id}/production/work-orders/candidates")
async def list_production_work_order_candidates(
    session_id: str,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
    mold_no: str | None = None,
    part_no: str | None = None,
    part_name: str | None = None,
) -> dict[str, Any]:
    del session_id, snapshot
    _require_production_work_order_permission(
        erp_user,
        "production:workOrder:list",
        "当前 ERP 用户没有生产工单候选查询权限。",
    )
    return await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).list_work_order_candidates,
        moldNo=mold_no,
        partNo=part_no,
        partName=part_name,
    )


@router.post("/{session_id}/production/work-orders/generate")
async def generate_production_work_orders(
    session_id: str,
    body: dict[str, Any],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    _require_production_work_order_permission(
        erp_user,
        "production:workOrder:add",
        "当前 ERP 用户没有生产工单生成权限。",
    )
    part_ids = body.get("partIds") if isinstance(body, dict) else None
    targets = body.get("targets") if isinstance(body, dict) else None
    if not isinstance(part_ids, list) and not isinstance(targets, list):
        raise HTTPException(status_code=400, detail="请选择要生成工单的零件。")
    result = await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=120.0,
        ).generate_work_orders,
        body,
    )
    await _persist_work_order_generation_state(
        session_id=session_id,
        session_state=session_state,
        event_store=event_store,
        snapshot=snapshot,
        result=result if isinstance(result, dict) else {},
        query=body.get("candidateQuery") if isinstance(body.get("candidateQuery"), dict) else {},
    )
    return result


@router.post("/{session_id}/procurement/design-import/confirm", response_model=AgentMessageResponse)
async def confirm_design_import(
    session_id: str,
    body: DesignImportConfirmBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> AgentMessageResponse:
    del session_id
    if erp_user:
        _require_erp_permission(
            erp_user,
            "design:upload:import",
            "当前 ERP 用户没有设计导入确认权限。",
        )
    else:
        _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能确认设计导入。")
    return await agent_service.confirm_procurement_design_import(
        snapshot=snapshot,
        payload=_clean(body.model_dump() | (body.model_extra or {})),
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=_procurement_token(
            request.headers.get("x-procurement-token"),
            request.headers.get("x-erp-token"),
            request.headers.get("x-erp-authorization"),
            erp_user.token if erp_user else None,
            _bearer_token(request.headers.get("authorization")),
        ),
    )


@router.post("/{session_id}/procurement/approval/bootstrap", response_model=AgentMessageResponse)
async def bootstrap_procurement_approval(
    session_id: str,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    del session_id
    _require_any_approval_permission(erp_user)
    return await agent_service.bootstrap_procurement_approval(
        snapshot=snapshot,
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=erp_user.token,
    )


@router.post("/{session_id}/procurement/approval/detail", response_model=AgentMessageResponse)
async def open_procurement_approval_detail(
    session_id: str,
    body: ApprovalDetailBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    del session_id
    _require_any_approval_permission(erp_user)
    return await agent_service.open_procurement_approval_detail(
        snapshot=snapshot,
        payload=_clean(body.model_dump()),
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=erp_user.token,
    )


@router.post("/{session_id}/procurement/approval/action", response_model=AgentMessageResponse)
async def submit_procurement_approval_action(
    session_id: str,
    body: ApprovalActionBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    del session_id
    _require_any_approval_permission(erp_user)
    return await agent_service.submit_procurement_approval_action(
        snapshot=snapshot,
        payload=_clean(body.model_dump()),
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=erp_user.token,
    )


@router.post("/{session_id}/procurement/design-order/item/{detail_id}/scrap-decision")
async def save_procurement_design_order_item_scrap_decision(
    session_id: str,
    detail_id: int,
    body: DesignOrderScrapDecisionBody,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    del session_id, snapshot
    _require_design_order_approve_permission(erp_user)
    return await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).save_design_order_item_scrap_decision,
        detail_id,
        _clean(body.model_dump()),
    )


@router.post("/{session_id}/procurement/design-order/draft/{draft_id}/item/{seq}/scrap-decision")
async def save_procurement_design_order_draft_item_scrap_decision(
    session_id: str,
    draft_id: int,
    seq: int,
    body: DesignOrderScrapDecisionBody,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    del session_id, snapshot
    _require_design_order_approve_permission(erp_user)
    return await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).save_design_order_draft_item_scrap_decision,
        draft_id,
        seq,
        _clean(body.model_dump()),
    )


@router.post("/{session_id}/procurement/design-order/item/{detail_id}/scrap-release")
async def release_procurement_design_order_item_scrap_decision(
    session_id: str,
    detail_id: int,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    del session_id, snapshot
    _require_design_order_approve_permission(erp_user)
    return await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).release_design_order_item_scrap_decision,
        detail_id,
    )


@router.post("/{session_id}/procurement/design-order/draft/{draft_id}/item/{seq}/scrap-release")
async def release_procurement_design_order_draft_item_scrap_decision(
    session_id: str,
    draft_id: int,
    seq: int,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> dict[str, Any]:
    del session_id, snapshot
    _require_design_order_approve_permission(erp_user)
    return await asyncio.to_thread(
        ProcurementApiClient(
            base_url=get_settings().procurement_base_url.strip(),
            token=erp_user.token,
            timeout=60.0,
        ).release_design_order_draft_item_scrap_decision,
        draft_id,
        seq,
    )


@router.post("/{session_id}/account-permission/apply", response_model=AgentMessageResponse)
async def submit_account_permission_apply(
    session_id: str,
    body: AccountPermissionApplyBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> AgentMessageResponse:
    del session_id
    _require_any_account_permission_write(erp_user)
    return await agent_service.submit_account_permission_apply(
        snapshot=snapshot,
        payload=_clean(body.model_dump()),
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=erp_user.token,
    )


@router.post("/{session_id}/procurement/receive-sites", response_model=AgentMessageResponse)
async def submit_receive_sites(
    session_id: str,
    body: SubmitReceiveSitesBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
) -> AgentMessageResponse:
    del session_id
    _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能提交采购收货点。")
    return await agent_service.resume_procurement_with_receive_sites(
        snapshot=snapshot,
        assignments=[_clean(item.model_dump()) for item in body.assignments],
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=_bearer_token(request.headers.get("authorization")),
    )


@router.post("/{session_id}/procurement/supplier-response", response_model=AgentMessageResponse)
async def submit_supplier_response(
    session_id: str,
    body: SupplierResponseBody,
    request: Request,
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
) -> AgentMessageResponse:
    del session_id
    _require_any_capability(
        current_user,
        {CAPABILITY_PROCUREMENT, CAPABILITY_SUPPLIER_REPLY},
        "当前角色不能提交供应商接单回复。",
    )
    return await agent_service.resume_procurement_with_supplier_response(
        snapshot=snapshot,
        response=_clean(body.model_dump()),
        trace_id=request.headers.get("x-trace-id"),
        bearer_token=_bearer_token(request.headers.get("authorization")),
    )


async def _persist_mold_zip_import_state(
    *,
    session_id: str,
    session_state: SessionStateService,
    event_store: EventStore,
    snapshot: SessionSnapshot,
    task: dict[str, Any],
    zip_file_name: str | None = None,
) -> None:
    current = (
        snapshot.state.get("production_mold_zip_import")
        if isinstance(snapshot.state.get("production_mold_zip_import"), dict)
        else {}
    )
    next_state = {**current, **task}
    if zip_file_name:
        next_state["zipFileName"] = zip_file_name
        next_state["zip_file_name"] = zip_file_name
    await session_state.patch_state(
        str(snapshot.id),
        {"production_mold_zip_import": next_state},
    )
    await event_store.publish(
        StandardEvent(
            type="session.state.patched",
            layer="api",
            trace_id=None,
            session_id=session_id,
            payload={"production_mold_zip_import": next_state},
        )
    )


async def _persist_work_order_generation_state(
    *,
    session_id: str,
    session_state: SessionStateService,
    event_store: EventStore,
    snapshot: SessionSnapshot,
    result: dict[str, Any],
    query: dict[str, Any],
) -> None:
    next_state = {
        "result": result,
        "query": query,
    }
    await session_state.patch_state(
        str(snapshot.id),
        {"production_work_order_generation": next_state},
    )
    await event_store.publish(
        StandardEvent(
            type="session.state.patched",
            layer="api",
            trace_id=None,
            session_id=session_id,
            payload={"production_work_order_generation": next_state},
        )
    )


async def _persist_cost_sheet_preview_state(
    *,
    session_id: str,
    session_state: SessionStateService,
    event_store: EventStore,
    snapshot: SessionSnapshot,
    preview: dict[str, Any],
    assistant_message: str,
    trace_id: str | None = None,
) -> dict[str, Any]:
    state_patch = {
        "production_cost_sheet_preview": preview,
    }
    current_messages = [
        item for item in snapshot.state.get("messages", []) if isinstance(item, dict)
    ]
    message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": assistant_message,
        "created_at": datetime.now(UTC).isoformat(),
        "costSheetPreviewId": preview.get("file", {}).get("storedFilename"),
        "widgets": [
            {
                "type": "production_cost_sheet_preview",
                "data": preview,
            }
        ],
    }
    await session_state.patch_state(
        str(snapshot.id),
        {
            **state_patch,
            "messages": [*current_messages, message][-200:],
        },
    )
    await event_store.publish(
        StandardEvent(
            type="session.state.patched",
            layer="api",
            trace_id=trace_id,
            session_id=session_id,
            payload=state_patch,
        )
    )
    await event_store.publish(
        StandardEvent(
            type="message.assistant.created",
            layer="api",
            trace_id=trace_id,
            session_id=session_id,
            payload=message,
        )
    )
    return message


def _cost_sheet_preview_message(preview: dict[str, Any]) -> str:
    file_info = preview.get("file") if isinstance(preview.get("file"), dict) else {}
    filename = file_info.get("originalFilename") or "核算清单"
    sheet_count = preview.get("parsedSheetCount") or 0
    row_count = sum(
        int(sheet.get("rowCount") or 0)
        for sheet in preview.get("sheets", [])
        if isinstance(sheet, dict)
    )
    summary = preview.get("summary") if isinstance(preview.get("summary"), dict) else {}
    totals = summary.get("totals") if isinstance(summary.get("totals"), dict) else {}
    summary_parts = []
    for field in (
        "quantity",
        "material_fee",
        "heat_treatment_fee",
        "processing_fee_total",
        "total_amount",
    ):
        item = totals.get(field) if isinstance(totals.get(field), dict) else None
        if item and item.get("count"):
            summary_parts.append(f"{item.get('label')}: {item.get('sum')}")
    summary_text = "；".join(summary_parts) if summary_parts else "暂未识别到可汇总的核算列"
    return (
        f"已读取排产核算清单《{filename}》，仅生成只读预览，未写入 ERP 数据。"
        f"本次解析 {sheet_count} 个工作表、约 {row_count} 行；关键汇总：{summary_text}。"
    )


def _clean(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _require_capability(user: AuthUser | None, capability: str, detail: str) -> None:
    _require_any_capability(user, {capability}, detail)


def _require_any_capability(user: AuthUser | None, capabilities: set[str], detail: str) -> None:
    policy = policy_for_role(user.role if user else "dev")
    if not any(policy.allows(capability) for capability in capabilities):
        raise HTTPException(status_code=403, detail=detail)


def _require_erp_permission(erp_user: ErpUserContext, permission: str, detail: str) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if (
        erp_user.is_admin
        or permission in permissions
        or (permission in DESIGN_UPLOAD_PERMISSIONS and role_keys & DESIGN_UPLOAD_ROLE_KEYS)
    ):
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_design_order_approve_permission(erp_user: ErpUserContext) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or "design:order:approve" in permissions or role_keys & DESIGN_APPROVAL_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail="当前 ERP 用户没有设计订单审批权限。")


def _require_mold_import_permission(erp_user: ErpUserContext, permission: str, detail: str) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permission in permissions or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_production_work_order_permission(
    erp_user: ErpUserContext,
    permission: str,
    detail: str,
) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permission in permissions or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_production_cost_sheet_permission(
    erp_user: ErpUserContext,
    permission: str,
    detail: str,
) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permission in permissions or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_any_approval_permission(erp_user: ErpUserContext) -> None:
    permissions = _erp_permissions(erp_user)
    role_keys = set(erp_user.role_keys)
    if (
        erp_user.is_admin
        or permissions & APPROVAL_PERMISSIONS
        or role_keys & DESIGN_APPROVAL_ROLE_KEYS
        or role_keys & PURCHASE_APPROVAL_ROLE_KEYS
    ):
        return
    raise HTTPException(status_code=403, detail="当前 ERP 用户没有主管审批权限。")


def _require_any_account_permission_write(erp_user: ErpUserContext) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    if erp_user.is_admin or {"system:user:edit", "system:role:edit"} & permissions:
        return
    raise HTTPException(status_code=403, detail="?? ERP ?????????????")
def _erp_permissions(erp_user: ErpUserContext) -> set[str]:
    return {
        str(item)
        for item in erp_user.raw.get("permissions", [])
        if item not in (None, "")
    }


def _safe_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", _display_filename(filename)).strip("._")
    return cleaned or "design_upload"


def _display_filename(filename: str) -> str:
    name = re.split(r"[\\/]", str(filename or ""))[-1].strip()
    while True:
        cleaned = re.sub(r"^[0-9a-fA-F]{32}_+", "", name)
        if cleaned == name:
            return cleaned or "design_upload"
        name = cleaned


def _procurement_token(*headers: str | None) -> str | None:
    for header in headers:
        token = _token_value(header)
        if token:
            return token
    return None


def _token_value(header: str | None) -> str | None:
    value = (header or "").strip()
    if not value:
        return None
    scheme, _, token = value.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()
    return value


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token
