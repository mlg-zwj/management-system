"""供应商订单 API 写动作编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.agent.policy import CAPABILITY_PROCUREMENT, CAPABILITY_SUPPLIER_REPLY
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.adapters.erp_supplier_actions import model_payload
from backend.app.modules.procurement.core import (
    supplier_exception_reported_event,
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_order_shipment_recorded_event,
    supplier_quote_submitted_event,
)
from backend.app.modules.procurement.handlers import supplier_erp_actions
from backend.app.workflow.procurement.client import ProcurementApiError

SUPPLIER_API_EVENT_SOURCE = "api.procurement_orders"


async def mark_supplier_order_timeouts(
    *,
    timeout_minutes: int,
    timeout_workflow: Any,
    session_state: Any,
    event_store: Any,
    current_user: Any,
) -> dict[str, Any]:
    api_context.require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能处理供应商超时。")
    items = await timeout_workflow.mark_priced_order_timeouts(timeout_minutes=timeout_minutes)
    for item in items:
        next_assignment = item.get("nextAssignment") if isinstance(item, dict) else None
        if isinstance(next_assignment, dict):
            await api_context.dispatch_order_published(
                session_state=session_state,
                event_store=event_store,
                assignment=next_assignment,
                actor=api_context.actor_payload(current_user, None),
                source=SUPPLIER_API_EVENT_SOURCE,
            )
    return {"count": len(items), "items": items}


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
    await dispatch_supplier_reply_events(
        result=result,
        session_state=session_state,
        event_store=event_store,
        current_user=current_user,
        erp_user=erp_user,
    )
    return result


async def dispatch_supplier_reply_events(
    *,
    result: dict[str, Any],
    session_state: Any,
    event_store: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> None:
    actor = api_context.actor_payload(current_user, erp_user)
    if result.get("status") == "quoted":
        await api_context.dispatch_supplier_status_event(
            supplier_quote_submitted_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            ),
            session_state=session_state,
            event_store=event_store,
        )
    elif result.get("status") in {"accepted", "rejected"}:
        event = (
            supplier_order_accepted_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            )
            if result.get("status") == "accepted"
            else supplier_order_rejected_event(
                result,
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=actor,
            )
        )
        await api_context.dispatch_supplier_status_event(
            event,
            session_state=session_state,
            event_store=event_store,
        )
    next_assignment = result.get("nextAssignment")
    if isinstance(next_assignment, dict):
        await api_context.dispatch_order_published(
            session_state=session_state,
            event_store=event_store,
            assignment=next_assignment,
            actor=actor,
            source=SUPPLIER_API_EVENT_SOURCE,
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
                source=SUPPLIER_API_EVENT_SOURCE,
                actor=api_context.actor_payload(current_user, erp_user),
            ),
            session_state=session_state,
            event_store=event_store,
        )
    return result


async def list_supplier_order_shipment_options(
    *,
    order_supplier_id: str,
    supplier_orders: Any,
    erp_user: Any | None,
) -> dict[str, Any]:
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能登记供应商发货。")
    order = await supplier_orders.get_supplier_order_for_supplier(
        order_supplier_id=order_supplier_id,
        supplier_external_id=erp_user.partner_id_int,
        active_only=False,
    )
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商订单。")
    if order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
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
            detail=f"读取 ERP 可发货明细失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"order": order, "rows": rows}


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
    api_context.require_erp_supplier(erp_user, "当前 ERP 角色不能登记供应商发货。")
    order = await supplier_orders.get_supplier_order_for_supplier(
        order_supplier_id=order_supplier_id,
        supplier_external_id=erp_user.partner_id_int,
        active_only=False,
    )
    if order is None:
        raise HTTPException(status_code=404, detail="未找到可发货的供应商订单。")
    if order.get("status") not in {"accepted", "exception_reported"}:
        raise HTTPException(status_code=400, detail="供应商接单后才能登记发货。")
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
            detail=f"ERP 发货登记失败：{exc.message}",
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
        raise HTTPException(status_code=404, detail="发货已提交 ERP，但本地供应商订单未找到。")
    await api_context.dispatch_supplier_status_event(
        supplier_order_shipment_recorded_event(
            updated,
            shipment_payload=shipment_payload,
            erp_result=erp_result,
            source=SUPPLIER_API_EVENT_SOURCE,
            actor=api_context.actor_payload(None, erp_user),
        ),
        session_state=session_state,
        event_store=event_store,
    )
    return {"order": updated, "erpResult": erp_result}
