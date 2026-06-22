"""ERP 定标正式下单后的采购 trace 投影 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementPurchaseOrder, ProcurementTraceEvent


def external_award_trace_event(
    order: ProcurementPurchaseOrder,
    *,
    occurred_at: datetime,
) -> ProcurementTraceEvent:
    payload = _dict(getattr(order, "payload", None))
    identifiers = _trace_identifiers(order, payload)
    return ProcurementTraceEvent(
        trace_key=_trace_key(identifiers, getattr(order, "id", None)),
        dedupe_key=(
            f"external-award:{getattr(order, 'id', '')}:"
            f"{identifiers['orderNo'] or identifiers['requestNo'] or occurred_at.isoformat()}"
        ),
        event_type="ProcurementOrderPlaced",
        source="agent.external_order_award",
        correlation_id=str(getattr(order, "id", "") or identifiers["requestNo"] or ""),
        stage="order_placed",
        status_label="已下单 / 待供应商接单",
        responsible_role="supplier",
        blocker=None,
        next_action="待供应商接单或拒单",
        actor_role_key="purchase_user",
        request_no=identifiers["requestNo"],
        order_no=identifiers["orderNo"],
        part_no=identifiers["partNo"],
        mold_no=identifiers["moldNo"],
        design_order_id=identifiers["designOrderId"],
        payload=_public_payload(order, identifiers),
        visible_roles=[
            "design_user",
            "design_manager",
            "purchase_user",
            "purchase_manager",
            "supplier",
        ],
        unread_roles=["design_user", "supplier"],
        occurred_at=occurred_at,
    )


def _trace_identifiers(
    order: ProcurementPurchaseOrder,
    payload: dict[str, Any],
) -> dict[str, str | None]:
    details = _list_dicts(payload.get("details") or payload.get("items"))
    first_detail = details[0] if details else {}
    award_payload = _dict(payload.get("awardPayload"))
    return {
        "requestNo": _first_text(payload, award_payload, first_detail, "requestNo", "request_no")
        or _str_or_none(getattr(order, "request_no", None)),
        "orderNo": _first_text(payload, award_payload, first_detail, "orderNo", "order_no")
        or _str_or_none(getattr(order, "order_no", None)),
        "partNo": _first_text(
            payload,
            award_payload,
            first_detail,
            "partNo",
            "part_no",
            "materialNo",
            "material_no",
        ),
        "moldNo": _first_text(payload, award_payload, first_detail, "moldNo", "mold_no"),
        "designOrderId": _first_text(
            payload,
            award_payload,
            first_detail,
            "designOrderId",
            "design_order_id",
            "externalRequestId",
        ),
    }


def _public_payload(
    order: ProcurementPurchaseOrder,
    identifiers: dict[str, str | None],
) -> dict[str, Any]:
    payload = {
        "requestKey": _str_or_none(getattr(order, "request_key", None)),
        "externalOrderId": _str_or_none(getattr(order, "external_order_id", None)),
        "status": _str_or_none(getattr(order, "status", None)),
        "businessStage": _str_or_none(getattr(order, "business_stage", None)),
        **identifiers,
    }
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _trace_key(identifiers: dict[str, str | None], fallback: Any) -> str:
    for key in ("requestNo", "orderNo", "designOrderId", "moldNo", "partNo"):
        value = identifiers.get(key)
        if value:
            return value
    return str(fallback or "procurement-order-placed").strip() or "procurement-order-placed"


def _first_text(*values: Any) -> str | None:
    sources = [item for item in values if isinstance(item, dict)]
    keys = [item for item in values if isinstance(item, str)]
    for source in sources:
        for key in keys:
            text = _str_or_none(source.get(key))
            if text:
                return text
    return None


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _str_or_none(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None
