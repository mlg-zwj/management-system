"""根据前端用户决策恢复采购工作流的路由。"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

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
from backend.app.workflow.procurement.client import ProcurementApiClient

router = APIRouter(prefix="/api/sessions", tags=["procurement"])

DESIGN_UPLOAD_ROLE_KEYS = {"designer", "design_user", "design_staff", "entrust_designer"}
DESIGN_UPLOAD_PERMISSIONS = {"design:upload:parse", "design:upload:import"}
DESIGN_APPROVAL_ROLE_KEYS = {"design_manager", "design_supervisor", "entrust_design_manager"}
PURCHASE_APPROVAL_ROLE_KEYS = {"purchase_manager", "purchase_supervisor", "entrust_purchase_manager"}
APPROVAL_PERMISSIONS = {"design:order:list", "design:order:approve", "purchase:approval:list", "purchase:approval:approve"}
PRODUCTION_PLANNER_ROLE_KEYS = {
    "production_planner",
    "production_user",
    "entrust_production_user",
    "scheduling_planner",
    "scheduling_user",
    "scheduler",
    "planner",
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
    remark: str | None = None


class DesignImportConfirmBody(BaseModel):
    accepted: bool
    remark: str | None = None
    urgencyLevel: str | None = None
    importMode: str | None = None
    designOrderType: str | None = None
    designOrderSubType: str | None = None
    previewRowsPatch: Any | None = None


class ApprovalDetailBody(BaseModel):
    requestId: int | str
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
        _require_erp_permission(erp_user, "design:upload:import", "当前 ERP 用户没有设计导入确认权限。")
    else:
        _require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能确认设计导入。")
    return await agent_service.confirm_procurement_design_import(
        snapshot=snapshot,
        payload=_clean(body.model_dump()),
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


def _clean(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _require_capability(user: AuthUser | None, capability: str, detail: str) -> None:
    _require_any_capability(user, {capability}, detail)


def _require_any_capability(user: AuthUser | None, capabilities: set[str], detail: str) -> None:
    policy = policy_for_role(user.role if user else "dev")
    if not any(policy.allows(capability) for capability in capabilities):
        raise HTTPException(status_code=403, detail=detail)


def _require_erp_permission(erp_user: ErpUserContext, permission: str, detail: str) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if (
        erp_user.is_admin
        or permission in permissions
        or (permission in DESIGN_UPLOAD_PERMISSIONS and role_keys & DESIGN_UPLOAD_ROLE_KEYS)
    ):
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_mold_import_permission(erp_user: ErpUserContext, permission: str, detail: str) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permission in permissions or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_production_work_order_permission(
    erp_user: ErpUserContext,
    permission: str,
    detail: str,
) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
    role_keys = set(erp_user.role_keys)
    if erp_user.is_admin or permission in permissions or role_keys & PRODUCTION_PLANNER_ROLE_KEYS:
        return
    raise HTTPException(status_code=403, detail=detail)


def _require_any_approval_permission(erp_user: ErpUserContext) -> None:
    permissions = {str(item) for item in erp_user.raw.get("permissions", []) if item not in (None, "")}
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
