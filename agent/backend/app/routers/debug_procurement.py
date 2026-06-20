"""Dev-only procurement debugging helpers."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from backend.app.config.settings import get_settings
from backend.app.db.models import ExternalCallbackOutbox
from backend.app.db.session import async_session_factory
from backend.app.dependencies import (
    get_event_store,
    get_session_state_service,
)
from backend.app.modules.procurement.dependencies import (
    get_buyer_order_workflow,
    get_external_order_workflow,
    get_procurement_maintenance_workflow,
    get_supplier_order_query,
    get_supplier_order_workflow,
)
from backend.app.modules.procurement.handlers.buyer_order_workflow import (
    BuyerOrderWorkflow,
)
from backend.app.modules.procurement.handlers.external_order_workflow import (
    ExternalOrderWorkflow,
)
from backend.app.modules.procurement.handlers.maintenance_workflow import (
    ProcurementMaintenanceWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_order_query import SupplierOrderQuery
from backend.app.modules.procurement.handlers.supplier_order_workflow import (
    SupplierOrderWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_sessions import (
    notify_supplier_resident_orders,
)
from backend.app.services import EventStore, SessionStateService

router = APIRouter(prefix="/api/debug/procurement", tags=["debug-procurement"])

FIXTURE_ROOT = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "procurement"
SCENARIOS = {
    "m250231-p4-hardware": {
        "quoteFixture": "m250231-p4-hardware-quote-task.json",
        "detailsCsv": "m250231-p4-hardware-details.csv",
        "description": "M250231-P4 五金请购单拆单后的询价任务",
    }
}


class DebugQuoteTaskBody(BaseModel):
    scenario: str = "m250231-p4-hardware"
    requestKey: str | None = None
    orderNo: str | None = None
    quoteTtlHours: int | None = Field(default=None, ge=1, le=720)
    supplierExternalIds: list[int] | None = None
    supplierCodes: list[str] | None = None


class DebugAwardBody(BaseModel):
    scenario: str = "m250231-p4-hardware"
    externalOrderId: str | None = None
    replyTimeoutMinutes: int = Field(default=30, ge=1, le=1440)
    supplierExternalId: int | None = 920210
    supplierCode: str | None = "S03.0071"
    supplierName: str | None = "米思米（中国）精密机械贸易有限公司"


class DebugSupplierQuoteBody(BaseModel):
    supplierExternalId: int = 920210
    supplierCode: str | None = None
    finalConfirmedPrice: float | None = 1280.0
    linePrices: list[dict[str, Any]] = Field(default_factory=list)
    remark: str | None = "debug 接口提交的供应商报价"


class DebugSupplierAcceptBody(BaseModel):
    supplierExternalId: int = 920210
    supplierCode: str | None = None
    remark: str | None = "debug 接口确认接单"


class DebugSupplierShipmentBody(BaseModel):
    supplierExternalId: int = 920210
    supplierCode: str | None = None
    deliveryNo: str | None = None
    logisticsNo: str | None = None
    expectedArrivalTime: str | None = None
    remark: str | None = "debug 接口登记发货"
    detailList: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/scenarios")
async def list_debug_procurement_scenarios() -> dict[str, Any]:
    _require_dev()
    return {
        "fixtureRoot": str(FIXTURE_ROOT),
        "scenarios": [
            {"name": name, **meta}
            for name, meta in sorted(SCENARIOS.items(), key=lambda item: item[0])
        ],
    }


@router.get("/scenarios/{scenario}")
async def get_debug_procurement_scenario(scenario: str) -> dict[str, Any]:
    _require_dev()
    data = _load_scenario(scenario)
    return {
        "scenario": scenario,
        "fixture": SCENARIOS[scenario],
        "payload": data.get("order"),
        "defaultAward": data.get("defaultAward"),
    }


@router.post("/quote-task")
async def create_debug_quote_task(
    external_orders: Annotated[ExternalOrderWorkflow, Depends(get_external_order_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    body: DebugQuoteTaskBody | None = None,
) -> dict[str, Any]:
    _require_dev()
    body = body or DebugQuoteTaskBody()
    payload = build_debug_quote_task_payload(body)
    try:
        result = await external_orders.create_external_procurement_order(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await notify_supplier_resident_orders(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return {
        "scenario": body.scenario,
        "requestKey": payload["requestKey"],
        "created": result.get("created"),
        "order": result.get("order"),
        "assignments": result.get("assignments"),
        "debugPayload": payload,
    }


@router.get("/purchase-orders")
async def list_debug_purchase_orders(
    buyer_workflow: Annotated[BuyerOrderWorkflow, Depends(get_buyer_order_workflow)],
    debugOnly: bool = Query(default=True),
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    _require_dev()
    orders = await buyer_workflow.list_purchase_orders()
    if debugOnly:
        orders = [
            item
            for item in orders
            if str(item.get("requestKey") or "").startswith("debug:")
            or _is_debug_order_payload(item.get("payload"))
        ]
    return {"count": len(orders[:limit]), "items": orders[:limit]}


@router.get("/supplier-orders/{supplier_external_id}")
async def list_debug_supplier_orders(
    supplier_external_id: int,
    supplier_orders: Annotated[SupplierOrderQuery, Depends(get_supplier_order_query)],
    activeOnly: bool = Query(default=True),
) -> dict[str, Any]:
    _require_dev()
    items = await supplier_orders.list_supplier_orders_for_supplier(
        supplier_external_id=supplier_external_id,
        active_only=activeOnly,
    )
    return {"supplierExternalId": supplier_external_id, "count": len(items), "items": items}


@router.get("/callbacks")
async def list_debug_callbacks(
    requestKey: str | None = None,
    eventType: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    _require_dev()
    scan_limit = max(limit, 200) if requestKey or eventType else limit
    async with async_session_factory() as session:
        result = await session.execute(
            select(ExternalCallbackOutbox)
            .order_by(ExternalCallbackOutbox.created_at.desc())
            .limit(scan_limit)
        )
        rows = list(result.scalars().all())
    items = [_callback_payload(row) for row in rows]
    if requestKey:
        items = [
            item
            for item in items
            if _dict(item.get("payload")).get("requestKey") == requestKey
        ]
    if eventType:
        items = [item for item in items if item.get("eventType") == eventType]
    return {"count": len(items[:limit]), "items": items[:limit]}


@router.post("/maintenance-tick")
async def run_debug_maintenance_tick(
    maintenance: Annotated[
        ProcurementMaintenanceWorkflow,
        Depends(get_procurement_maintenance_workflow),
    ],
) -> dict[str, int]:
    _require_dev()
    return await maintenance.run_maintenance_tick(get_settings())


@router.post("/supplier-orders/{order_supplier_id}/quote")
async def submit_debug_supplier_quote(
    order_supplier_id: str,
    supplier_workflow: Annotated[SupplierOrderWorkflow, Depends(get_supplier_order_workflow)],
    body: DebugSupplierQuoteBody | None = None,
) -> dict[str, Any]:
    _require_dev()
    body = body or DebugSupplierQuoteBody()
    reply = _clean_reply(
        {
            "accepted": True,
            "finalConfirmedPrice": body.finalConfirmedPrice,
            "linePrices": body.linePrices,
            "remark": body.remark,
        }
    )
    try:
        result = await supplier_workflow.record_supplier_reply(
            order_supplier_id=order_supplier_id,
            supplier_external_id=body.supplierExternalId,
            supplier_code=body.supplierCode,
            reply=reply,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可报价的供应商任务。")
    return {"orderSupplierId": order_supplier_id, "reply": reply, "result": result}


@router.post("/supplier-orders/{order_supplier_id}/accept")
async def accept_debug_supplier_order(
    order_supplier_id: str,
    supplier_workflow: Annotated[SupplierOrderWorkflow, Depends(get_supplier_order_workflow)],
    body: DebugSupplierAcceptBody | None = None,
) -> dict[str, Any]:
    _require_dev()
    body = body or DebugSupplierAcceptBody()
    reply = _clean_reply(
        {
            "accepted": True,
            "remark": body.remark,
        }
    )
    try:
        result = await supplier_workflow.record_supplier_reply(
            order_supplier_id=order_supplier_id,
            supplier_external_id=body.supplierExternalId,
            supplier_code=body.supplierCode,
            reply=reply,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可接单的供应商任务。")
    return {"orderSupplierId": order_supplier_id, "reply": reply, "result": result}


@router.post("/supplier-orders/{order_supplier_id}/ship")
async def ship_debug_supplier_order(
    order_supplier_id: str,
    supplier_workflow: Annotated[SupplierOrderWorkflow, Depends(get_supplier_order_workflow)],
    body: DebugSupplierShipmentBody | None = None,
) -> dict[str, Any]:
    _require_dev()
    body = body or DebugSupplierShipmentBody()
    shipment_payload = build_debug_shipment_payload(
        order_supplier_id=order_supplier_id,
        body=body,
    )
    try:
        result = await supplier_workflow.record_supplier_shipment(
            order_supplier_id=order_supplier_id,
            supplier_external_id=body.supplierExternalId,
            supplier_code=body.supplierCode,
            shipment=shipment_payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商任务。")
    return {"orderSupplierId": order_supplier_id, "shipment": shipment_payload, "result": result}


@router.post("/purchase-orders/{order_id}/award")
async def award_debug_purchase_order(
    order_id: str,
    buyer_workflow: Annotated[BuyerOrderWorkflow, Depends(get_buyer_order_workflow)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    body: DebugAwardBody | None = None,
) -> dict[str, Any]:
    _require_dev()
    body = body or DebugAwardBody()
    payload = build_debug_award_payload(order_id=order_id, body=body)
    try:
        result = await buyer_workflow.award_external_procurement_order(order_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="采购订单不存在。")
    await notify_supplier_resident_orders(
        session_state=session_state,
        event_store=event_store,
        assignments=result.get("assignments"),
    )
    return {
        "scenario": body.scenario,
        "order": result.get("order"),
        "assignments": result.get("assignments"),
        "debugPayload": payload,
    }


def build_debug_quote_task_payload(body: DebugQuoteTaskBody) -> dict[str, Any]:
    data = _load_scenario(body.scenario)
    order = deepcopy(_dict(data.get("order")))
    if not order:
        raise HTTPException(status_code=400, detail="测试场景缺少 order payload。")
    order["requestKey"] = body.requestKey or _debug_request_key(body.scenario)
    if body.orderNo:
        order["orderNo"] = body.orderNo
    if body.quoteTtlHours is not None:
        order["quoteTtlHours"] = body.quoteTtlHours
    order["orderType"] = "quote"
    order["priceStatus"] = order.get("priceStatus") or "requires_quote"
    order["suppliers"] = _filter_suppliers(
        _list_dicts(order.get("suppliers")),
        supplier_external_ids=body.supplierExternalIds,
        supplier_codes=body.supplierCodes,
    )
    order["details"] = _list_dicts(order.get("details"))
    order["debug"] = {
        "source": "manual-debug-api",
        "scenario": body.scenario,
        "fixture": SCENARIOS[body.scenario]["quoteFixture"],
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }
    return order


def build_debug_award_payload(*, order_id: str, body: DebugAwardBody) -> dict[str, Any]:
    data = _load_scenario(body.scenario)
    order = _dict(data.get("order"))
    supplier = _resolve_award_supplier(data, body)
    return {
        "externalOrderId": body.externalOrderId or f"DEBUG-AWARD-{order_id[:8]}",
        "replyTimeoutMinutes": body.replyTimeoutMinutes,
        "details": _list_dicts(order.get("details")),
        "selectedSuppliers": [supplier],
        "suppliers": [supplier],
        "debug": {
            "source": "manual-debug-api",
            "scenario": body.scenario,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        },
    }


def build_debug_shipment_payload(
    *,
    order_supplier_id: str,
    body: DebugSupplierShipmentBody,
) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    delivery_no = body.deliveryNo or f"DEBUG-DN-{order_supplier_id[:8]}-{timestamp}"
    logistics_no = body.logisticsNo or f"DEBUG-LG-{order_supplier_id[:8]}"
    return _clean_reply(
        {
            "deliveryNo": delivery_no,
            "logisticsNo": logistics_no,
            "deliveryTime": datetime.now(timezone.utc).isoformat(),
            "expectedArrivalTime": body.expectedArrivalTime,
            "remark": body.remark,
            "detailList": body.detailList,
            "debug": {
                "source": "manual-debug-api",
                "createdAt": datetime.now(timezone.utc).isoformat(),
            },
        }
    )


def _require_dev() -> None:
    if not get_settings().is_dev:
        raise HTTPException(status_code=404, detail="调试接口只在 ENV=dev 暴露。")


def _load_scenario(scenario: str) -> dict[str, Any]:
    meta = SCENARIOS.get(scenario)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"未知测试场景：{scenario}")
    path = FIXTURE_ROOT / meta["quoteFixture"]
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=f"测试 fixture 不存在：{path}") from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"测试 fixture JSON 格式错误：{path}") from exc


def _debug_request_key(scenario: str) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"debug:{scenario}:{timestamp}:{uuid4().hex[:6]}"


def _filter_suppliers(
    suppliers: list[dict[str, Any]],
    *,
    supplier_external_ids: list[int] | None,
    supplier_codes: list[str] | None,
) -> list[dict[str, Any]]:
    external_ids = {int(item) for item in supplier_external_ids or []}
    codes = {str(item).strip() for item in supplier_codes or [] if str(item).strip()}
    if not external_ids and not codes:
        return suppliers
    filtered = []
    for supplier in suppliers:
        supplier_external_id = supplier.get("externalSupplierId") or supplier.get("partnerId")
        supplier_code = str(supplier.get("supplierCode") or "").strip()
        if supplier_external_id is not None and int(supplier_external_id) in external_ids:
            filtered.append(supplier)
            continue
        if supplier_code in codes:
            filtered.append(supplier)
    if not filtered:
        raise HTTPException(status_code=400, detail="筛选后供应商列表为空。")
    return filtered


def _resolve_award_supplier(data: dict[str, Any], body: DebugAwardBody) -> dict[str, Any]:
    suppliers = _list_dicts(_dict(data.get("order")).get("suppliers"))
    for supplier in suppliers:
        supplier_external_id = supplier.get("externalSupplierId") or supplier.get("partnerId")
        supplier_code = str(supplier.get("supplierCode") or "").strip()
        if body.supplierExternalId is not None and supplier_external_id == body.supplierExternalId:
            return supplier
        if body.supplierCode and supplier_code == body.supplierCode:
            return supplier
    award = _dict(data.get("defaultAward"))
    if award:
        return award
    if body.supplierExternalId is None and not body.supplierCode:
        raise HTTPException(
            status_code=400,
            detail="award 需要 supplierExternalId 或 supplierCode。",
        )
    return {
        "externalSupplierId": body.supplierExternalId,
        "partnerId": body.supplierExternalId,
        "supplierCode": body.supplierCode,
        "supplierName": body.supplierName or body.supplierCode or str(body.supplierExternalId),
        "priorityIndex": 1,
    }


def _is_debug_order_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    erp_payload = payload.get("erpPayload")
    debug = payload.get("debug")
    if debug is None and isinstance(erp_payload, dict):
        debug = erp_payload.get("debug")
    return isinstance(debug, dict) and debug.get("source") == "manual-debug-api"


def _callback_payload(row: ExternalCallbackOutbox) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "eventType": row.event_type,
        "aggregateType": row.aggregate_type,
        "aggregateId": row.aggregate_id,
        "callbackPath": row.callback_path,
        "status": row.status,
        "attempts": row.attempts,
        "lastError": row.last_error,
        "nextAttemptAt": row.next_attempt_at.isoformat() if row.next_attempt_at else None,
        "sentAt": row.sent_at.isoformat() if row.sent_at else None,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "payload": row.payload,
    }


def _clean_reply(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]
