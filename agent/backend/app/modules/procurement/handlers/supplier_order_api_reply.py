"""供应商订单 API 回复动作编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.agent.policy import CAPABILITY_SUPPLIER_REPLY
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.handlers import (
    supplier_erp_actions,
    supplier_order_api_events,
)
from backend.app.workflow.procurement.client import ProcurementApiError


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
    erp_action_result: dict[str, Any] | None = None
    payload = api_context.clean_payload(reply)
    if erp_user is not None:
        api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能回复供应商订单。")
        auth_user_id = None
        supplier_external_id = erp_user.partner_id_int
        order = await supplier_orders.get_supplier_order_for_supplier(
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            active_only=False,
        )
        if order is None:
            raise HTTPException(status_code=404, detail="未找到可回复的供应商订单。")
        try:
            erp_action_result = await supplier_erp_actions.submit_supplier_reply_to_erp(
                erp_user.token,
                order,
                payload,
                client_factory=api_context.erp_supplier_client,
            )
        except ProcurementApiError as exc:
            raise HTTPException(
                status_code=exc.status_code if exc.status_code in {400, 401, 403, 404} else 502,
                detail=f"ERP 供应商回复失败：{exc.message}",
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    else:
        if current_user is None:
            raise HTTPException(status_code=401, detail="请先登录。")
        api_context.require_capability(
            current_user,
            CAPABILITY_SUPPLIER_REPLY,
            "当前角色不能回复供应商订单。",
        )
        auth_user_id = current_user.id
        supplier_external_id = None
    try:
        result = await supplier_workflow.record_supplier_reply(
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            reply=payload,
            queue_acceptance_callback=erp_action_result is None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="未找到可回复的供应商订单。")
    if erp_action_result is not None:
        result["erpActionResult"] = erp_action_result
    await supplier_order_api_events.dispatch_supplier_reply_events(
        result=result,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
    )
    return result
