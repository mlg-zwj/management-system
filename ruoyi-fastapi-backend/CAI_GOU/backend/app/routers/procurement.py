"""根据前端用户决策恢复采购工作流的路由。"""

from __future__ import annotations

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
    require_session_owner,
)
from backend.app.services import SessionSnapshot

router = APIRouter(prefix="/api/sessions", tags=["procurement"])

DESIGN_UPLOAD_ROLE_KEYS = {"designer", "design_user", "design_staff", "entrust_designer"}
DESIGN_UPLOAD_PERMISSIONS = {"design:upload:parse", "design:upload:import"}
DESIGN_APPROVAL_ROLE_KEYS = {"design_manager", "design_supervisor", "entrust_design_manager"}
PURCHASE_APPROVAL_ROLE_KEYS = {"purchase_manager", "purchase_supervisor", "entrust_purchase_manager"}
APPROVAL_PERMISSIONS = {"design:order:list", "design:order:approve", "purchase:approval:list", "purchase:approval:approve"}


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
    deliveryDate: str | None = None
    deliveryDays: int | None = None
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
    target = target_dir / f"{uuid4().hex}_{_safe_filename(file.filename or 'design_upload')}"
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    return await agent_service.parse_procurement_design_upload(
        snapshot=snapshot,
        trace_id=request.headers.get("x-trace-id") or "",
        file_path=target,
        original_filename=file.filename or target.name,
        sheet_type=sheet_type.strip() or "steel_plate",
        bearer_token=erp_user.token,
    )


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


def _safe_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._")
    return cleaned or "design_upload"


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
