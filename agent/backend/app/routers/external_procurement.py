"""ERP pushes procurement tasks into the agent system."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    get_event_store,
    get_session_state_service,
)
from backend.app.modules.procurement.dependencies import get_external_order_workflow
from backend.app.modules.procurement.handlers import supplier_sessions
from backend.app.modules.procurement.handlers.external_order_workflow import ExternalOrderWorkflow
from backend.app.services import EventStore, SessionStateService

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
        raise HTTPException(status_code=401, detail="ERP 推送凭证无效。")


@router.post("", dependencies=[Depends(require_external_procurement_token)])
async def create_external_procurement_order(
    body: ExternalProcurementOrderBody,
    external_orders: Annotated[ExternalOrderWorkflow, Depends(get_external_order_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
) -> dict[str, Any]:
    payload = _model_payload(body)
    payload["suppliers"] = [_model_payload(item) for item in body.suppliers]
    payload["erpPayload"] = dict(payload)
    try:
        result = await external_orders.create_external_procurement_order(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await _notify_supplier_resident_sessions(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return result


@router.post("/{order_id}/award", dependencies=[Depends(require_external_procurement_token)])
async def award_external_procurement_order(
    order_id: str,
    body: ExternalAwardBody,
    external_orders: Annotated[ExternalOrderWorkflow, Depends(get_external_order_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
) -> dict[str, Any]:
    payload = _model_payload(body)
    payload["suppliers"] = [_model_payload(item) for item in body.suppliers]
    payload["selectedSuppliers"] = [_model_payload(item) for item in body.selectedSuppliers]
    payload["erpPayload"] = dict(payload)
    try:
        result = await external_orders.award_external_procurement_order(order_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购订单不存在。")
    await _notify_supplier_resident_sessions(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return result


def _model_payload(model: BaseModel) -> dict[str, Any]:
    payload = model.model_dump(mode="json")
    payload.update(model.model_extra or {})
    return {key: value for key, value in payload.items() if value is not None}


async def _notify_supplier_resident_sessions(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignments: Any,
) -> None:
    await supplier_sessions.notify_supplier_resident_orders(
        session_state=session_state,
        event_store=event_store,
        assignments=assignments,
    )
