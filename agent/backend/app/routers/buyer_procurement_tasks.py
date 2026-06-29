"""Buyer procurement task compatibility routes.

The historical buyer task projection has been removed. ERP execution APIs are the
only source for procurement order state; these routes only keep old callers from
silently recreating Agent-side projection data.
"""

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
)
from backend.app.modules.procurement.adapters import buyer_receive_sites
from backend.app.routers.external_procurement import require_external_procurement_token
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
        raise HTTPException(status_code=502, detail="ERP base URL is not configured.")

    client = ProcurementApiClient(
        settings.procurement_base_url,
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
        raise HTTPException(status_code=502, detail=f"Read ERP receive sites failed: {exc}") from exc

    sites = buyer_receive_sites.normalize_receive_sites(payload)
    if sites:
        return sites
    return buyer_receive_sites.fallback_receive_sites(settings.procurement_receive_site_options)


@external_router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_procurement_intake_task(
    body: ProcurementIntakeTaskBody,
) -> dict[str, Any]:
    del body
    raise _projection_deleted()


@external_router.get("", dependencies=[Depends(require_external_procurement_token)])
async def list_external_procurement_intake_tasks() -> dict[str, Any]:
    raise _projection_deleted()


@external_router.post("/status", dependencies=[Depends(require_external_procurement_token)])
async def sync_external_procurement_intake_task_status(
    body: ProcurementIntakeTaskStatusBody,
) -> dict[str, Any]:
    del body
    raise _projection_deleted()


@external_router.delete("", dependencies=[Depends(require_external_procurement_token)])
async def delete_external_procurement_intake_task(
    body: ProcurementIntakeTaskStatusBody,
) -> dict[str, Any]:
    del body
    raise _projection_deleted()


@router.post("/{task_id}/refresh-split-detail")
async def refresh_buyer_task_split_detail(
    task_id: str,
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    del task_id
    _require_buyer(current_user, erp_user)
    raise _projection_deleted()


@router.post("/{task_id}/publish-inquiry")
async def publish_buyer_task_inquiry(
    task_id: str,
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    del task_id
    _require_buyer(current_user, erp_user)
    raise _projection_deleted()


def _projection_deleted() -> HTTPException:
    return HTTPException(
        status_code=410,
        detail="Agent buyer procurement task projection has been deleted; use ERP execution APIs.",
    )


def _require_buyer(current_user: AuthUser | None, erp_user: ErpUserContext | None) -> None:
    if erp_user is not None:
        if erp_user.is_buyer_like:
            return
        raise HTTPException(status_code=403, detail="Current ERP role cannot publish procurement inquiry.")
    if current_user is not None and current_user.role in {"buyer", "admin"}:
        return
    raise HTTPException(status_code=403 if current_user else 401, detail="Buyer role is required.")
