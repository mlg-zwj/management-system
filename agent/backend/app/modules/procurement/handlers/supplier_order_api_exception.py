"""供应商订单 API 异常上报动作编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.agent.policy import CAPABILITY_SUPPLIER_REPLY
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.core import supplier_exception_reported_event
from backend.app.modules.procurement.handlers import supplier_order_api_events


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
    if erp_user is not None:
        api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能提交订单异常。")
        auth_user_id = None
        supplier_external_id = erp_user.partner_id_int
    else:
        if current_user is None:
            raise HTTPException(status_code=401, detail="请先登录。")
        api_context.require_capability(
            current_user,
            CAPABILITY_SUPPLIER_REPLY,
            "当前角色不能提交订单异常。",
        )
        auth_user_id = current_user.id
        supplier_external_id = None
    result = await supplier_workflow.report_supplier_exception(
        order_supplier_id=order_supplier_id,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        payload=api_context.clean_payload(exception_payload),
    )
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可提交异常的供应商订单。")
    if erp_user is not None:
        order = await supplier_orders.get_supplier_order_for_supplier(
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            active_only=False,
        )
    else:
        order = await supplier_orders.get_supplier_order(
            auth_user_id=current_user.id,
            order_supplier_id=order_supplier_id,
            active_only=False,
        )
    if order is not None:
        await api_context.dispatch_supplier_status_event(
            supplier_exception_reported_event(
                order,
                exception=result,
                source=supplier_order_api_events.SUPPLIER_API_EVENT_SOURCE,
                actor=api_context.actor_payload(current_user, erp_user),
            ),
            session_state=session_state,
            event_store=event_store,
        )
    return result
