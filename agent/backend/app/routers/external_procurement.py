"""Deprecated ERP-to-Agent procurement order projection endpoints."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.config.settings import get_settings

router = APIRouter(prefix="/api/external/procurement-orders", tags=["external-procurement"])


class ExternalSupplierBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    supplierCode: str | None = None
    supplierName: str | None = None
    externalSupplierId: int | None = None
    supplierId: int | None = None
    authUserId: UUID | None = None
    supplierAuthUserId: UUID | None = None
    category: str | None = None
    region: str | None = None
    contactName: str | None = None
    contactPhone: str | None = None
    priorityIndex: int | None = None
    rank: int | None = None


class ExternalProcurementOrderBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    requestKey: str = Field(min_length=1)
    orderType: str | None = None
    externalOrderId: str | None = None
    externalOrderNo: str | None = None
    orderNo: str | None = None
    requestNo: str | None = None
    priceStatus: str | None = None
    buyerUserId: UUID | None = None
    quoteTtlHours: int | None = None
    replyTimeoutMinutes: int | None = None
    details: list[dict[str, Any]] = Field(default_factory=list)
    suppliers: list[ExternalSupplierBody] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


class ExternalAwardBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    externalOrderId: str | None = None
    replyTimeoutMinutes: int | None = None
    details: list[dict[str, Any]] = Field(default_factory=list)
    suppliers: list[ExternalSupplierBody] = Field(default_factory=list)
    selectedSuppliers: list[ExternalSupplierBody] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)


async def require_external_procurement_token(
    authorization: Annotated[str | None, Header()] = None,
    x_procurement_token: Annotated[str | None, Header(alias="x-procurement-token")] = None,
) -> None:
    settings = get_settings()
    expected = settings.procurement_token.strip()
    if not expected and settings.is_dev:
        return
    provided = (x_procurement_token or "").strip()
    if not provided and authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer":
            provided = token.strip()
    if not expected or provided != expected:
        raise HTTPException(status_code=401, detail="ERP push token is invalid.")


@router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_procurement_order(body: ExternalProcurementOrderBody) -> dict[str, Any]:
    raise HTTPException(
        status_code=410,
        detail="Agent procurement order projection endpoint is deprecated; use ERP execution APIs.",
    )


@router.post("/{order_id}/award", dependencies=[Depends(require_external_procurement_token)])
async def award_external_procurement_order(order_id: str, body: ExternalAwardBody) -> dict[str, Any]:
    raise HTTPException(
        status_code=410,
        detail="Agent procurement award projection endpoint is deprecated; use ERP decision APIs.",
    )
