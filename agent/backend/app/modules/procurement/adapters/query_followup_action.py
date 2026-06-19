"""采购跟单动作显式 payload 识别。"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any


def explicit_procurement_followup_action_route(
    content: str,
    *,
    decision_factory: Callable[..., Any],
) -> Any:
    payload = extract_procurement_followup_payload(content)
    if not payload:
        return decision_factory(source="explicit")
    return decision_factory(
        skill_name="procurement_action.followup_status",
        payload=payload,
        source="explicit",
    )


def extract_procurement_followup_payload(content: str) -> dict[str, Any] | None:
    marker = "采购跟单payload："
    marker_index = content.find(marker)
    if marker_index < 0:
        return None
    payload_start = marker_index + len(marker)
    line = content[payload_start:].splitlines()[0].strip()
    if not line:
        return None
    try:
        parsed = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    action = str(parsed.get("action") or "").strip()
    event_type = str(parsed.get("eventType") or parsed.get("event_type") or "").strip()
    if (
        action not in {"send_inquiry", "report_exception"}
        and event_type not in {"followup_inquiry_sent", "followup_exception"}
    ):
        return None
    has_action_target = any(
        str(parsed.get(key) or "").strip()
        for key in (
            "dispatchId",
            "dispatch_id",
            "taskId",
            "task_id",
            "orderSupplierId",
            "order_supplier_id",
        )
    )
    return parsed if has_action_target else None
