"""供应商订单 API 写动作兼容入口。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.handlers import (
    supplier_order_api_events,
    supplier_order_api_exception,
    supplier_order_api_reply,
    supplier_order_api_shipment,
    supplier_order_api_timeout,
)

SUPPLIER_API_EVENT_SOURCE = supplier_order_api_events.SUPPLIER_API_EVENT_SOURCE


async def mark_supplier_order_timeouts(
    *,
    timeout_minutes: int,
    timeout_workflow: Any,
    session_state: Any,
    event_store: Any,
    current_user: Any,
) -> dict[str, Any]:
    return await supplier_order_api_timeout.mark_supplier_order_timeouts(
        timeout_minutes=timeout_minutes,
        timeout_workflow=timeout_workflow,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
    )


async def reply_supplier_order(
    *,
    order_supplier_id: str,
    reply: dict[str, Any],
    supplier_orders: Any,
    session_state: Any,
    event_store: Any,
    current_user: Any | None,
    erp_user: Any | None,
    supplier_workflow: Any,
) -> dict[str, Any]:
    return await supplier_order_api_reply.reply_supplier_order(
        order_supplier_id=order_supplier_id,
        reply=reply,
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )


async def dispatch_supplier_reply_events(
    *,
    result: dict[str, Any],
    session_state: Any,
    event_store: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> None:
    await supplier_order_api_events.dispatch_supplier_reply_events(
        result=result,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
    )


async def report_supplier_order_exception(
    *,
    order_supplier_id: str,
    exception_payload: dict[str, Any],
    supplier_orders: Any,
    session_state: Any,
    event_store: Any,
    current_user: Any | None,
    erp_user: Any | None,
    supplier_workflow: Any,
) -> dict[str, Any]:
    return await supplier_order_api_exception.report_supplier_order_exception(
        order_supplier_id=order_supplier_id,
        exception_payload=exception_payload,
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )


async def list_supplier_order_shipment_options(
    *,
    order_supplier_id: str,
    supplier_orders: Any,
    erp_user: Any | None,
) -> dict[str, Any]:
    return await supplier_order_api_shipment.list_supplier_order_shipment_options(
        order_supplier_id=order_supplier_id,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )


async def query_supplier_mold(
    *,
    mold_no: str,
    page_size: int,
    erp_user: Any | None,
) -> dict[str, Any]:
    return await supplier_order_api_shipment.query_supplier_mold(
        mold_no=mold_no,
        page_size=page_size,
        erp_user=erp_user,
    )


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
    return await supplier_order_api_shipment.create_supplier_order_shipment(
        order_supplier_id=order_supplier_id,
        shipment_model=shipment_model,
        supplier_orders=supplier_orders,
        session_state=session_state,
        event_store=event_store,
        erp_user=erp_user,
        supplier_workflow=supplier_workflow,
    )
