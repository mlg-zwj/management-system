"""ERP pushes procurement tasks into the agent system."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agent.role_proactive_messages import append_role_proactive_message
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    get_event_store,
    get_procurement_order_service,
    get_session_state_service,
)
from backend.app.events import StandardEvent
from backend.app.services import EventStore, ProcurementOrderService, SessionStateService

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
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
) -> dict[str, Any]:
    payload = _model_payload(body)
    payload["suppliers"] = [_model_payload(item) for item in body.suppliers]
    payload["erpPayload"] = dict(payload)
    try:
        result = await service.create_external_procurement_order(payload)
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
    service: Annotated[ProcurementOrderService, Depends(get_procurement_order_service)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
) -> dict[str, Any]:
    payload = _model_payload(body)
    payload["suppliers"] = [_model_payload(item) for item in body.suppliers]
    payload["selectedSuppliers"] = [_model_payload(item) for item in body.selectedSuppliers]
    payload["erpPayload"] = dict(payload)
    try:
        result = await service.award_external_procurement_order(order_id, payload)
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
    if not isinstance(assignments, list):
        return
    for assignment in [item for item in assignments if isinstance(item, dict)]:
        if assignment.get("status") != "published":
            continue
        residents: list[Any] = []
        supplier_auth_user_id = assignment.get("supplierAuthUserId")
        if supplier_auth_user_id:
            user = await session_state.ensure_auth_user_identity(UUID(str(supplier_auth_user_id)))
            residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
        elif supplier_partner_id := _supplier_partner_id(assignment):
            finder = getattr(session_state, "find_supplier_resident_sessions_by_partner_id", None)
            if callable(finder):
                residents.extend(await finder(supplier_partner_id))
        if not residents:
            continue

        seen_session_ids: set[str] = set()
        for resident in residents:
            if str(resident.id) in seen_session_ids:
                continue
            seen_session_ids.add(str(resident.id))
            state = dict(resident.state)
            current_orders = [
                item
                for item in state.get("supplier_orders", [])
                if isinstance(item, dict)
            ]
            assignment_id = str(assignment.get("id"))
            next_orders = [item for item in current_orders if str(item.get("id")) != assignment_id]
            next_orders.insert(0, assignment)
            resident = await append_role_proactive_message(
                session_state=session_state,
                event_store=event_store,
                snapshot=resident,
                role_key="supplier",
                topic=_supplier_assignment_topic(assignment),
                content=_supplier_resident_message(assignment),
                payload={"assignment": assignment},
                state_patch={
                    "status": "supplier_resident_active",
                    "supplier_orders": next_orders[:50],
                },
            )
            await event_store.publish(
                StandardEvent(
                    type="workflow.supplier.order_received",
                    layer="agent",
                    session_id=str(resident.id),
                    payload={"assignment": assignment},
                )
            )


def _supplier_assignment_topic(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    if payload.get("requiresPrice") is False:
        return "award_received"
    return "supplier_inquiry_received"


def _supplier_partner_id(assignment: dict[str, Any]) -> int | None:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
    for value in (
        supplier.get("partnerId"),
        supplier.get("externalSupplierId"),
        assignment.get("partnerId"),
        assignment.get("externalSupplierId"),
    ):
        try:
            if value not in (None, ""):
                return int(str(value))
        except (TypeError, ValueError):
            continue
    return None


def _supplier_resident_message(assignment: dict[str, Any]) -> str:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
    order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    priority_index = payload.get("supplierPriorityIndex") or assignment.get("priorityIndex")
    candidate_suppliers = payload.get("candidateSuppliers")
    candidate_count = len(candidate_suppliers) if isinstance(candidate_suppliers, list) else 0
    candidate_text = f"，候选供应商 {candidate_count} 家" if candidate_count else ""
    if payload.get("requiresPrice") is False:
        priority_text = f"，当前接单优先级第 {priority_index} 位" if priority_index else ""
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细"
            f"{candidate_text}{priority_text}。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细{candidate_text}。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )
