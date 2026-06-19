"""供应商订单回复状态规则。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

UTC = timezone.utc


def ensure_assignment_can_reply(order: Any, assignment: Any) -> None:
    now = datetime.now(UTC)
    requires_price = assignment_requires_price(assignment)
    if assignment.status in {"submitted_to_erp", "expired", "closed"}:
        raise ValueError("当前表单已关闭，不能继续提交。")
    if requires_price:
        if order.status == "quote_submitted_to_erp":
            raise ValueError("报价已提交 ERP，比价表单已关闭。")
        deadline = assignment.deadline_at or order.quote_expires_at
        if deadline is not None and deadline <= now:
            raise ValueError("询价窗口已过期，不能继续提交。")
        if assignment.status not in {"published", "quoted", "rejected"}:
            raise ValueError("当前询价状态不允许提交。")
        return
    if assignment.status != "published":
        raise ValueError("当前订单状态不允许回复。")


def close_assignment(assignment: Any, *, now: datetime, reason: str) -> None:
    assignment.status = "closed"
    assignment.closed_at = now
    assignment.closed_reason = reason
    assignment.payload = {
        **_dict(assignment.payload),
        "closedReason": reason,
        "closedAt": now.isoformat(),
    }


def assignment_requires_price(assignment: Any) -> bool:
    payload = _dict(assignment.payload)
    return payload.get("requiresPrice") is not False


def reply_has_price(reply: dict[str, Any]) -> bool:
    if _float_or_none(reply.get("finalConfirmedPrice")) is not None:
        return True
    return any(
        _float_or_none(item.get("quotedPrice")) is not None
        for item in _list_dicts(reply.get("linePrices"))
    )


def external_payload_has_price(payload: dict[str, Any]) -> bool:
    price_status = (
        str(payload.get("priceStatus") or payload.get("price_status") or "").strip().lower()
    )
    if price_status in {"priced", "has_price", "with_price", "fixed_price", "confirmed"}:
        return True
    if _float_or_none(payload.get("totalPrice") or payload.get("total_price")) is not None:
        return True
    for detail in _list_dicts(payload.get("details")):
        for key in (
            "price",
            "unitPrice",
            "unit_price",
            "quotedPrice",
            "quoted_price",
            "finalConfirmedPrice",
            "final_confirmed_price",
            "totalPrice",
            "total_price",
            "amount",
        ):
            price = _float_or_none(detail.get(key))
            if price is not None and price > 0:
                return True
    return False


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None
