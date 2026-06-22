"""供应商订单 API 发货动作编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.adapters.erp_supplier_actions import model_payload
from backend.app.modules.procurement.core import supplier_order_shipment_recorded_event
from backend.app.modules.procurement.handlers import (
    supplier_erp_actions,
    supplier_order_api_events,
)
from backend.app.workflow.procurement.client import ProcurementApiError


async def list_supplier_order_shipment_options(
    *,
    order_supplier_id: str,
    supplier_orders: Any,
    erp_user: Any | None,
) -> dict[str, Any]:
    order = await _load_shippable_supplier_order(
        order_supplier_id=order_supplier_id,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )
    try:
        rows = await supplier_erp_actions.list_supplier_delivery_options(
            erp_user.token,
            order,
            client_factory=api_context.erp_supplier_client,
            fallback_error_types=(ProcurementApiError,),
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取可发货明细失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"order": order, "rows": rows}


async def query_supplier_mold(
    *,
    mold_no: str,
    page_size: int,
    erp_user: Any | None,
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前账号不能查询供应商订单。")
    try:
        return await supplier_erp_actions.query_supplier_mold_in_erp(
            erp_user.token,
            mold_no,
            client_factory=api_context.erp_supplier_client,
            page_size=page_size,
        )
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
            detail=f"供应商模号查询失败：{exc.message}",
        ) from exc


async def create_supplier_order_shipment(
    *,
    order_supplier_id: str,
    shipment_model: Any,
    supplier_orders: Any,
    session_state: Any,
    event_store: Any,
    erp_user: Any | None,
    supplier_workflow: Any,
) -> dict[str, Any]:
    await _load_shippable_supplier_order(
        order_supplier_id=order_supplier_id,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )
    try:
        erp_delivery = await supplier_erp_actions.create_supplier_delivery_in_erp(
            erp_user.token,
            model_payload(shipment_model),
            client_factory=api_context.erp_supplier_client,
        )
    except supplier_erp_actions.SupplierShipmentPayloadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"发货登记失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    shipment_payload = erp_delivery["payload"]
    erp_result = erp_delivery["erpResult"]
    try:
        updated = await supplier_workflow.record_supplier_shipment(
            order_supplier_id=order_supplier_id,
            supplier_external_id=erp_user.partner_id_int,
            shipment={
                "payload": shipment_payload,
                "erpResult": erp_result,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="发货已提交，但本地供应商订单未找到。")
    await api_context.dispatch_supplier_status_event(
        supplier_order_shipment_recorded_event(
            updated,
            shipment_payload=shipment_payload,
            erp_result=erp_result,
            source=supplier_order_api_events.SUPPLIER_API_EVENT_SOURCE,
            actor=api_context.actor_payload(None, erp_user),
        ),
        session_state=session_state,
        event_store=event_store,
    )
    return {"order": updated, "erpResult": erp_result}


async def _load_shippable_supplier_order(
    *,
    order_supplier_id: str,
    supplier_orders: Any,
    erp_user: Any | None,
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前账号不能登记供应商发货。")
    order = await supplier_orders.get_supplier_order_for_supplier(
        order_supplier_id=order_supplier_id,
        supplier_external_id=erp_user.partner_id_int,
        active_only=False,
    )
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商订单。")
    if order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
    return order
