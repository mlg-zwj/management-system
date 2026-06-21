"""采购跟单任务 payload 和交期规则适配。"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from typing import Any

from backend.app.db.models import (
    ProcurementFollowupTask,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)

DELIVERY_FIELD_KEYS = (
    "deliveryDate",
    "delivery_date",
    "deliveryDueAt",
    "delivery_due_at",
    "expectedDate",
    "expected_date",
    "requiredDeliveryDate",
    "required_delivery_date",
    "deliveryDeadline",
    "delivery_deadline",
)


def followup_task_from_acceptance(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    now: datetime,
) -> ProcurementFollowupTask | None:
    reply = _dict(assignment.reply)
    delivery_text = acceptance_delivery_text(order=order, assignment=assignment) or _str_or_none(
        reply.get("deliveryDate")
    )
    delivery_date = _date_or_none(delivery_text)
    if delivery_date is None:
        return None
    cadence = followup_cadence_hours(delivery_date, now.date())
    due_at = now + timedelta(hours=cadence)
    return ProcurementFollowupTask(
        purchase_order_id=order.id,
        order_supplier_id=assignment.id,
        supplier_auth_user_id=assignment.supplier_auth_user_id,
        external_order_id=order.external_order_id,
        delivery_date=delivery_text,
        cadence_hours=cadence,
        due_at=due_at,
        next_poll_at=due_at,
        payload={
            "orderNo": order.order_no,
            "requestKey": order.request_key,
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "acceptedReply": reply,
        },
    )


def followup_cadence_hours(delivery_date: date, today: date) -> int:
    days = (delivery_date - today).days
    if days <= 3:
        return 12
    if days <= 7:
        return 24
    return 48


def supplier_reply_with_order_delivery(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
) -> dict[str, Any]:
    normalized = dict(reply)
    normalized.pop("deliveryDays", None)
    delivery_date = acceptance_delivery_text(order=order, assignment=assignment)
    if delivery_date:
        normalized["deliveryDate"] = delivery_date
    else:
        normalized.pop("deliveryDate", None)
    return normalized


def acceptance_delivery_text(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
) -> str | None:
    assignment_payload = _dict(assignment.payload)
    order_payload = _dict(order.payload)
    return (
        delivery_text_from_mapping(assignment_payload)
        or delivery_text_from_mapping(assignment_payload.get("awardPayload"))
        or delivery_text_from_mapping(order_payload)
        or delivery_text_from_mapping(order_payload.get("awardPayload"))
        or delivery_text_from_mapping(order_payload.get("erpPayload"))
        or delivery_text_from_mapping(order_payload.get("payload"))
        or delivery_text_from_mapping(order_payload.get("acceptedSupplier"))
    )


def delivery_text_from_mapping(source: Any) -> str | None:
    payload = _dict(source)
    for key in DELIVERY_FIELD_KEYS:
        value = _str_or_none(payload.get(key))
        if value:
            return value
    return None


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _date_or_none(value: Any) -> date | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    normalized = re.sub(r"[./]", "-", raw)
    normalized = normalized.replace("年", "-").replace("月", "-").replace("日", "")
    for candidate in (raw[:10], raw, normalized[:10], normalized):
        try:
            return date.fromisoformat(candidate)
        except ValueError:
            continue
    return None
