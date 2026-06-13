"""采购员拆单、分组地区确认和询价发布路由。"""

from __future__ import annotations

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_buyer_procurement_task_service,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_event_store,
    get_session_state_service,
)
from backend.app.routers.external_procurement import (
    _notify_supplier_resident_sessions,
    require_external_procurement_token,
)
from backend.app.services import EventStore, SessionStateService
from backend.app.services.buyer_procurement_tasks import BuyerProcurementTaskService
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
        return _fallback_receive_sites(settings.procurement_receive_site_options)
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

    sites = _normalize_receive_sites(payload)
    if sites:
        return sites
    return _fallback_receive_sites(settings.procurement_receive_site_options)


@external_router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_procurement_intake_task(
    body: ProcurementIntakeTaskBody,
    service: Annotated[
        BuyerProcurementTaskService,
        Depends(get_buyer_procurement_task_service),
    ],
) -> dict[str, Any]:
    payload = _model_payload(body)
    try:
        return await service.create_from_external_payload(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{task_id}/refresh-split-detail")
async def refresh_buyer_task_split_detail(
    task_id: str,
    service: Annotated[
        BuyerProcurementTaskService,
        Depends(get_buyer_procurement_task_service),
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
        BuyerProcurementTaskService,
        Depends(get_buyer_procurement_task_service),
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
    await _notify_supplier_resident_sessions(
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


def _fallback_receive_sites(value: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(value) if value.strip() else []
    except json.JSONDecodeError:
        parsed = []
    return _normalize_receive_sites(parsed) or [
        {
            "receiveSiteId": 1,
            "receiveSiteName": "青岛",
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": "青岛",
            "siteTypeLabel": "本厂",
        },
        {
            "receiveSiteId": 2,
            "receiveSiteName": "江苏",
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": "江苏",
            "siteTypeLabel": "本厂",
        },
    ]


def _normalize_receive_sites(payload: Any) -> list[dict[str, Any]]:
    sites: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _receive_site_rows(payload):
        if not isinstance(item, dict):
            continue
        site = _normalize_receive_site(item)
        if site is None:
            continue
        key = str(site.get("receiveSiteId") or site.get("receiveSiteName"))
        if key in seen:
            continue
        seen.add(key)
        sites.append(site)
    return sites


def _receive_site_rows(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("rows", "records", "items", "list"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    data = payload.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("rows", "records", "items", "list"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def _normalize_receive_site(item: dict[str, Any]) -> dict[str, Any] | None:
    receive_site_id = _int_or_raw(_first_non_empty(item, "receiveSiteId", "siteId", "id", "receive_site_id", "site_id"))
    receive_site_name = _str_or_none(
        _first_non_empty(item, "receiveSiteName", "siteName", "name", "receive_site_name", "site_name")
    )
    if receive_site_id is None or not receive_site_name:
        return None
    receive_site_type = _str_or_none(
        _first_non_empty(item, "receiveSiteType", "siteType", "receive_site_type", "site_type")
    )
    address = _str_or_none(
        _first_non_empty(
            item,
            "receiveAddressSnapshot",
            "addressSnapshot",
            "address",
            "receive_address_snapshot",
            "address_snapshot",
        )
    )
    site = {
        "receiveSiteId": receive_site_id,
        "receiveSiteName": receive_site_name,
        "receiveSiteType": receive_site_type,
        "receiveAddressSnapshot": address or receive_site_name,
        "siteCode": _str_or_none(_first_non_empty(item, "siteCode", "site_code")),
        "siteTypeLabel": _receive_site_type_label(receive_site_type),
    }
    return {key: value for key, value in site.items() if value not in (None, "")}


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None


def _int_or_raw(value: Any) -> int | str | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return str(value).strip() or None


def _receive_site_type_label(site_type: str | None) -> str | None:
    if site_type == "factory":
        return "本厂"
    if site_type == "outsource":
        return "委外点"
    return site_type
