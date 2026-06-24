"""Route action helpers for ERP preview stop states."""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_route_actions import _route_action_error
from backend.app.modules.procurement.handlers.buyer_route_fields import (
    first_non_empty,
    int_or_none,
    str_or_none,
)


def preview_failed_action(preview: dict[str, Any]) -> dict[str, Any]:
    return _route_action_error(
        preview,
        action="manual_review",
        status="preview_failed",
        message=str_or_none(first_non_empty(preview, "routeReason", "route_reason"))
        or "ERP 路由预览失败，已转人工处理。",
    )


def already_ordered_action(preview: dict[str, Any]) -> dict[str, Any]:
    return _route_action_error(
        preview,
        action="already_ordered",
        status="routed",
        message=str_or_none(first_non_empty(preview, "routeReason", "route_reason"))
        or "ERP 拆单组已生成采购订单，已跳过重复询价/派单。",
    )


def fallback_action(preview: dict[str, Any], status: str | None) -> dict[str, Any]:
    return {
        "groupId": int_or_none(first_non_empty(preview, "groupId", "group_id")),
        "groupNo": str_or_none(first_non_empty(preview, "groupNo", "group_no")),
        "action": "manual_review" if status == "manual_review" else "blocked",
        "status": "blocked" if status in {"blocked", "manual_review"} else "skipped",
        "routeStatus": status,
        "message": str_or_none(first_non_empty(preview, "routeReason", "route_reason"))
        or "ERP 路由预览未要求自动写入。",
        "projection": {"orders": [], "assignments": []},
    }
