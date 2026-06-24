"""采购员拆单、分组地区确认和询价发布路由。"""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_event_store,
    get_session_state_service,
)
from backend.app.modules.procurement.adapters import buyer_receive_sites
from backend.app.modules.procurement.dependencies import get_buyer_procurement_task_workflow
from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_sessions import (
    notify_supplier_resident_orders,
)
from backend.app.routers.external_procurement import require_external_procurement_token
from backend.app.services import EventStore, SessionStateService
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

router = APIRouter(prefix="/api/procurement/buyer-tasks", tags=["buyer-procurement-tasks"])
external_router = APIRouter(
    prefix="/api/external/procurement-intake-tasks",
    tags=["external-procurement"],
)


class ProcurementIntakeTaskBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    requestKey: str | None = None
    externalRequestId: str | None = None
    externalOrderId: str | None = None
    orderNo: str | None = None
    requestNo: str | None = None
    orderType: str | None = "quote"
    priceStatus: str | None = "requires_quote"
    buyerErpUserId: str | int | None = None
    buyerAuthUserId: str | None = None
    quoteTtlHours: int | None = None
    replyTimeoutMinutes: int | None = None
    details: list[dict[str, Any]] = Field(default_factory=list)
    suppliers: list[dict[str, Any]] = Field(default_factory=list)
    splitGroups: list[dict[str, Any]] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class ProcurementIntakeTaskStatusBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    requestId: int | str | None = None
    requestNo: str | None = None
    requestKey: str | None = None
    externalRequestId: str | None = None
    externalOrderId: str | None = None
    orderNo: str | None = None
    status: str | None = None
    deleted: bool | None = None
    reason: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class PublishInquiryBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    groups: list[dict[str, Any]] = Field(default_factory=list)
    quoteTtlHours: int | None = None
    replyTimeoutMinutes: int | None = None


@router.get("/receive-sites")
async def list_buyer_task_receive_sites(
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    pageNum: int = 1,
    pageSize: int = 200,
    status: str | None = "active",
) -> list[dict[str, Any]]:
    _require_buyer(current_user, erp_user)
    settings = get_settings()
    if erp_user is None:
        return buyer_receive_sites.fallback_receive_sites(settings.procurement_receive_site_options)
    if not settings.procurement_base_url:
        raise HTTPException(status_code=502, detail="未配置 ERP 地址 PROCUREMENT_BASE_URL，不能读取收货点。")

    client = ProcurementApiClient(
        base_url=settings.procurement_base_url,
        token=erp_user.token,
        timeout=20.0,
    )
    try:
        payload = await asyncio.to_thread(
            client.list_receive_sites,
            pageNum=pageNum,
            pageSize=pageSize,
            status=status,
        )
    except (ProcurementApiError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=f"读取 ERP 收货点失败：{exc}") from exc

    sites = buyer_receive_sites.normalize_receive_sites(payload)
    if sites:
        return sites
    return buyer_receive_sites.fallback_receive_sites(settings.procurement_receive_site_options)


@external_router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_procurement_intake_task(
    body: ProcurementIntakeTaskBody,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
) -> dict[str, Any]:
    payload = _model_payload(body)
    try:
        return await service.create_from_external_payload(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@external_router.get("", dependencies=[Depends(require_external_procurement_token)])
async def list_external_procurement_intake_tasks(
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
) -> dict[str, Any]:
    return await service.list_current_external_tasks()


@external_router.post("/status", dependencies=[Depends(require_external_procurement_token)])
async def sync_external_procurement_intake_task_status(
    body: ProcurementIntakeTaskStatusBody,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
) -> dict[str, Any]:
    payload = _model_payload(body)
    return await service.sync_delete_from_external_payload(payload)


@external_router.delete("", dependencies=[Depends(require_external_procurement_token)])
async def delete_external_procurement_intake_task(
    body: ProcurementIntakeTaskStatusBody,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
) -> dict[str, Any]:
    payload = {**_model_payload(body), "deleted": True, "status": body.status or "deleted"}
    return await service.sync_delete_from_external_payload(payload)


@router.post("/{task_id}/refresh-split-detail")
async def refresh_buyer_task_split_detail(
    task_id: str,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_buyer(current_user, erp_user)
    try:
        result = await service.refresh_split_detail(
            task_id=task_id,
            erp_token=erp_user.token if erp_user is not None else None,
            settings=get_settings(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购员任务不存在。")
    return result


@router.post("/{task_id}/publish-inquiry")
async def publish_buyer_task_inquiry(
    task_id: str,
    body: PublishInquiryBody,
    service: Annotated[
        BuyerProcurementTaskWorkflow,
        Depends(get_buyer_procurement_task_workflow),
    ],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    _require_buyer(current_user, erp_user)
    try:
        result = await service.publish_inquiry(
            task_id=task_id,
            actor_user_id=user.id,
            payload=_model_payload(body),
            erp_token=erp_user.token if erp_user is not None else None,
            settings=get_settings(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购员任务不存在。")
    await notify_supplier_resident_orders(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return result


def _require_buyer(current_user: AuthUser | None, erp_user: ErpUserContext | None) -> None:
    if erp_user is not None:
        if erp_user.is_buyer_like:
            return
        raise HTTPException(status_code=403, detail="当前 ERP 角色不能发布询价。")
    if current_user is not None and current_user.role in {"buyer", "admin"}:
        return
    raise HTTPException(status_code=403 if current_user else 401, detail="只有采购员可以发布询价。")


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}
