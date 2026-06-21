"""采购员拆单后的 ERP route 动作选择器。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import buyer_route_preview_payloads
from backend.app.modules.procurement.handlers import buyer_route_award, buyer_route_dispatch_quote
from backend.app.modules.procurement.handlers.buyer_route_fields import (
    first_non_empty,
    int_or_none,
    str_or_none,
)
from backend.app.modules.procurement.ports.order_projection import CreateProcurementOrder


async def route_confirmed_erp_groups(
    *,
    erp_client_factory: Callable[[str, str, float], Any],
    create_procurement_order: CreateProcurementOrder,
    split_timeout_seconds: float,
    default_reply_timeout_minutes: int,
    task: dict[str, Any],
    groups: list[dict[str, Any]],
    route_previews: list[dict[str, Any]],
    erp_token: str | None,
    settings: Settings,
) -> list[dict[str, Any]]:
    token = str(erp_token or "").strip()
    base_url = str(settings.procurement_base_url or "").strip()
    if not token or not base_url:
        return []
    client = erp_client_factory(base_url, token, split_timeout_seconds)
    group_by_id = {
        int_or_none(first_non_empty(group, "erpSplitGroupId", "erpGroupId")): group
        for group in groups
    }
    route_actions: list[dict[str, Any]] = []
    for preview in route_previews:
        group_id = int_or_none(first_non_empty(preview, "groupId", "group_id"))
        if group_id is None:
            continue
        group = group_by_id.get(group_id) or {}
        status = str_or_none(first_non_empty(preview, "routeStatus", "route_status"))
        if status == "direct_award":
            route_actions.append(
                await buyer_route_award.confirm_order_for_route(
                    client=client,
                    create_procurement_order=create_procurement_order,
                    default_reply_timeout_minutes=default_reply_timeout_minutes,
                    task=task,
                    group=group,
                    preview=preview,
                )
            )
            continue
        blocked_reason = buyer_route_preview_payloads._route_blocked_reason(preview)
        if status == "blocked" and blocked_reason in {"decision_confirmed", "ordered"}:
            route_actions.append(
                await buyer_route_award.award_confirmed_or_ordered_route(
                    client=client,
                    create_procurement_order=create_procurement_order,
                    default_reply_timeout_minutes=default_reply_timeout_minutes,
                    task=task,
                    group=group,
                    preview=preview,
                    create_order=blocked_reason == "decision_confirmed",
                )
            )
            continue
        if status == "inquiry_required" or preview.get("shouldDispatchQuote") is True:
            route_actions.append(
                await buyer_route_dispatch_quote.dispatch_quote_for_route(
                    client=client,
                    create_procurement_order=create_procurement_order,
                    default_reply_timeout_minutes=default_reply_timeout_minutes,
                    task=task,
                    group=group,
                    preview=preview,
                )
            )
            continue
        route_actions.append(
            {
                "groupId": group_id,
                "groupNo": str_or_none(first_non_empty(preview, "groupNo", "group_no")),
                "action": "manual_review" if status == "manual_review" else "blocked",
                "status": "blocked" if status in {"blocked", "manual_review"} else "skipped",
                "routeStatus": status,
                "message": str_or_none(first_non_empty(preview, "routeReason", "route_reason"))
                or "ERP 路由预览未要求自动写入。",
                "projection": {"orders": [], "assignments": []},
            }
        )
    return route_actions
