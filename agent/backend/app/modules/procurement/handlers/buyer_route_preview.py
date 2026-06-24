"""采购员拆单后的 ERP route preview。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters.buyer_route_decision_payloads import (
    _already_ordered_route_preview,
    _group_already_ordered,
)
from backend.app.modules.procurement.adapters.buyer_route_preview_payloads import (
    _normalize_route_preview,
)
from backend.app.modules.procurement.handlers.buyer_route_fields import (
    first_non_empty,
    int_or_none,
    str_or_none,
)
from backend.app.workflow.procurement.client import ProcurementApiError


async def preview_erp_group_routes(
    *,
    erp_client_factory: Callable[[str, str, float], Any],
    split_timeout_seconds: float,
    groups: list[dict[str, Any]],
    erp_token: str | None,
    settings: Settings,
) -> list[dict[str, Any]]:
    token = str(erp_token or "").strip()
    base_url = str(settings.procurement_base_url or "").strip()
    if not token or not base_url:
        return []

    client = erp_client_factory(base_url, token, split_timeout_seconds)
    route_previews: list[dict[str, Any]] = []
    for group in groups:
        group_id = int_or_none(first_non_empty(group, "erpSplitGroupId", "erpGroupId"))
        if group_id is None:
            continue
        group_no = str_or_none(first_non_empty(group, "erpSplitGroupNo", "groupNo", "groupName"))
        if _group_already_ordered(group):
            preview_payload = _already_ordered_route_preview(
                group,
                group_id=group_id,
                group_no=group_no,
            )
            group["erpRoutePreview"] = preview_payload
            route_previews.append(preview_payload)
            continue
        try:
            preview = await asyncio.to_thread(
                client.preview_decision_route,
                group_id,
                None,
            )
        except ProcurementApiError as exc:
            error_payload = _preview_error_payload(
                group_id=group_id,
                group_no=group_no,
                message=exc.message,
            )
            group["erpRoutePreview"] = error_payload
            route_previews.append(error_payload)
            continue
        except Exception as exc:
            error_payload = _preview_error_payload(
                group_id=group_id,
                group_no=group_no,
                message=str(exc),
            )
            group["erpRoutePreview"] = error_payload
            route_previews.append(error_payload)
            continue

        preview_payload = _normalize_route_preview(
            preview,
            group_id=group_id,
            group_no=group_no,
        )
        group["erpRoutePreview"] = preview_payload
        route_previews.append(preview_payload)
    return route_previews


def _preview_error_payload(
    *,
    group_id: int,
    group_no: str | None,
    message: str,
) -> dict[str, Any]:
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "routeStatus": "preview_error",
        "priceStatus": "unknown",
        "shouldDispatchQuote": False,
        "routeReason": f"ERP 路由预览失败：{message}",
    }
