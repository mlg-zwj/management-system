"""采购员 route preview 后的 ERP 定标、下单和补派单动作。"""

from __future__ import annotations

import asyncio
from typing import Any

from backend.app.modules.procurement.adapters.buyer_route_actions import _route_action_error
from backend.app.modules.procurement.adapters.buyer_route_preview_payloads import (
    _confirmed_decision_route_preview,
    _decision_payload_from_route,
)
from backend.app.modules.procurement.adapters.buyer_route_projection_payloads import (
    _first_order_id,
)
from backend.app.modules.procurement.handlers import buyer_route_projection
from backend.app.modules.procurement.handlers.buyer_route_fields import (
    dict_or_empty,
    first_non_empty,
    int_or_none,
    str_or_none,
)
from backend.app.modules.procurement.ports.order_projection import CreateProcurementOrder


async def confirm_order_for_route(
    *,
    client: Any,
    create_procurement_order: CreateProcurementOrder,
    default_reply_timeout_minutes: int,
    task: dict[str, Any],
    group: dict[str, Any],
    preview: dict[str, Any],
) -> dict[str, Any]:
    group_id = int_or_none(first_non_empty(preview, "groupId", "group_id"))
    group_no = str_or_none(first_non_empty(preview, "groupNo", "group_no"))
    decision_payload = _decision_payload_from_route(preview)
    if group_id is None or decision_payload is None:
        return _route_action_error(
            preview,
            action="direct_award",
            message="直接下单缺少 ERP 拆单组、供应商、价格或交期。",
    )
    idempotency_key = f"agent-route|order|{group_id}|{decision_payload.get('supplierId')}"
    try:
        decision_result = await asyncio.to_thread(
            client.confirm_decision,
            group_id,
            decision_payload,
        )
        order_result = await asyncio.to_thread(client.create_order, group_id)
        order_id = _first_order_id(order_result)
        award_payload = {
            **decision_payload,
            "requestKey": f"agent-route:split:{group_id}:accept",
            "groupId": group_id,
            "groupNo": group_no,
            "orderId": order_id,
            "purchaseOrderId": order_id,
            "createOrder": False,
        }
        award_result = await asyncio.to_thread(
            client.call_agent_procurement_endpoint,
            "/api/agent/procurement/actions/award",
            award_payload,
            idempotency_key=idempotency_key,
        )
        projection = await buyer_route_projection.create_projection_for_route(
            create_procurement_order=create_procurement_order,
            default_reply_timeout_minutes=default_reply_timeout_minutes,
            task=task,
            group=group,
            preview=preview,
            order_type="purchase",
            erp_action={**award_result, "order": order_result},
        )
    except Exception as exc:
        return _route_action_error(preview, action="direct_award", message=str(exc))
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "action": "direct_award",
        "status": "routed",
        "routePreview": preview,
        "decision": decision_result,
        "order": order_result,
        "erpAction": award_result,
        "projection": projection,
        "message": "ERP 已确认决策、生成采购订单并派发供应商接单。",
    }


async def award_confirmed_or_ordered_route(
    *,
    client: Any,
    create_procurement_order: CreateProcurementOrder,
    default_reply_timeout_minutes: int,
    task: dict[str, Any],
    group: dict[str, Any],
    preview: dict[str, Any],
    create_order: bool,
) -> dict[str, Any]:
    group_id = int_or_none(first_non_empty(preview, "groupId", "group_id"))
    group_no = str_or_none(first_non_empty(preview, "groupNo", "group_no"))
    if group_id is None:
        return _route_action_error(
            preview,
            action="direct_award",
            message="已定标下单缺少 ERP 拆单组。",
        )
    try:
        detail_payload = await asyncio.to_thread(client.get_decision, group_id)
        resolved_preview = _confirmed_decision_route_preview(
            preview,
            detail_payload=dict_or_empty(detail_payload),
        )
        decision_payload = _decision_payload_from_route(resolved_preview)
        if decision_payload is None:
            return _route_action_error(
                resolved_preview,
                action="direct_award",
                message="已定标下单缺少供应商、价格或交期。",
            )
        order_result: dict[str, Any] = {}
        if create_order:
            order_result = await asyncio.to_thread(client.create_order, group_id)
        order_id = _first_order_id(order_result) or int_or_none(
            first_non_empty(
                detail_payload,
                "orderId",
                "order_id",
                "purchaseOrderId",
                "purchase_order_id",
            )
        )
        idempotency_key = (
            f"agent-route|order-confirmed|{group_id}|{decision_payload.get('supplierId')}"
        )
        award_payload = {
            **decision_payload,
            "requestKey": f"agent-route:split:{group_id}:accept",
            "groupId": group_id,
            "groupNo": group_no,
            "createOrder": False,
        }
        if order_id is not None:
            award_payload["orderId"] = order_id
            award_payload["purchaseOrderId"] = order_id
        award_result = await asyncio.to_thread(
            client.call_agent_procurement_endpoint,
            "/api/agent/procurement/actions/award",
            award_payload,
            idempotency_key=idempotency_key,
        )
        if not order_result:
            order_id = _first_order_id(award_result) or order_id
            if order_id is not None and hasattr(client, "get_order"):
                try:
                    order_result = await asyncio.to_thread(client.get_order, order_id)
                except Exception:
                    order_result = {}
        projection = await buyer_route_projection.create_projection_for_route(
            create_procurement_order=create_procurement_order,
            default_reply_timeout_minutes=default_reply_timeout_minutes,
            task=task,
            group=group,
            preview=resolved_preview,
            order_type="purchase",
            erp_action={**award_result, **({"order": order_result} if order_result else {})},
        )
    except Exception as exc:
        return _route_action_error(preview, action="direct_award", message=str(exc))
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "action": "direct_award",
        "status": "routed",
        "routePreview": resolved_preview,
        "decision": detail_payload,
        "order": order_result,
        "erpAction": award_result,
        "projection": projection,
        "message": (
            "ERP 已基于已完成采购决策生成采购订单并派发供应商接单。"
            if create_order
            else "ERP 已为已生成采购订单补发供应商接单。"
        ),
    }
