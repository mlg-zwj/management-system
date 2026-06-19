"""采购员 route preview 后的 ERP 自动询价动作。"""

from __future__ import annotations

import asyncio
from typing import Any

from backend.app.modules.procurement.adapters.buyer_route_actions import _route_action_error
from backend.app.modules.procurement.adapters.buyer_route_supplier_refs import (
    _supplier_ids_from_refs,
    _supplier_ref_key,
    _supplier_refs_from_route_preview,
)
from backend.app.modules.procurement.handlers import buyer_route_projection
from backend.app.modules.procurement.handlers.buyer_route_fields import (
    first_non_empty,
    int_or_none,
    positive_int,
    str_or_none,
)
from backend.app.modules.procurement.ports.order_projection import CreateProcurementOrder


async def dispatch_quote_for_route(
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
    supplier_refs = _supplier_refs_from_route_preview(preview)
    supplier_ids = _supplier_ids_from_refs(supplier_refs)
    if group_id is None or not supplier_refs:
        return _route_action_error(
            preview,
            action="dispatch_quote",
            status="failed_no_erp_suppliers",
            message="ERP 未返回可询价供应商，不能创建询价任务。",
        )
    payload = {
        "requestKey": f"agent-route:split:{group_id}:quote",
        "groupId": group_id,
        "groupNo": group_no,
        "supplierIds": supplier_ids,
        "suppliers": supplier_refs,
        "sourceType": "split_group",
        "sourceId": group_id,
        "sourceNo": group_no,
        "forceInquiry": True,
        "autoAwardPriced": False,
        "quoteTtlHours": positive_int(group.get("quoteTtlHours"), 24),
        "replyTimeoutMinutes": positive_int(
            group.get("replyTimeoutMinutes"),
            positive_int(task.get("replyTimeoutMinutes"), default_reply_timeout_minutes),
        ),
    }
    supplier_key = ",".join(
        str(item) for item in (supplier_ids or [_supplier_ref_key(item) for item in supplier_refs])
    )
    idempotency_key = f"agent-route|quote|{group_id}|{supplier_key}"
    try:
        erp_result = await asyncio.to_thread(
            client.call_agent_procurement_endpoint,
            "/api/agent/procurement/actions/dispatch-quote",
            payload,
            idempotency_key=idempotency_key,
        )
        projection = await buyer_route_projection.create_projection_for_route(
            create_procurement_order=create_procurement_order,
            default_reply_timeout_minutes=default_reply_timeout_minutes,
            task=task,
            group=group,
            preview=preview,
            order_type="quote",
            erp_action=erp_result,
        )
    except Exception as exc:
        return _route_action_error(preview, action="dispatch_quote", message=str(exc))
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "action": "dispatch_quote",
        "status": "routed",
        "routePreview": preview,
        "erpAction": erp_result,
        "projection": projection,
        "message": "ERP 已发布询价，Agent 已生成供应商报价待办投影。",
    }
