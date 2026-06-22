"""ERP callback outbox 状态到采购 trace 的投影 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import ExternalCallbackOutbox, ProcurementTraceEvent


def erp_callback_trace_event(
    row: ExternalCallbackOutbox,
    *,
    status: str,
    occurred_at: datetime,
) -> ProcurementTraceEvent:
    identifiers = _callback_identifiers(row.payload)
    stage, label, blocker, next_action = _callback_trace_status(row, status)
    return ProcurementTraceEvent(
        trace_key=_trace_key(identifiers, row.aggregate_id),
        dedupe_key=_callback_trace_dedupe_key(row, status, occurred_at),
        event_type=f"ErpCallback{status.title()}",
        source="agent.erp_callback_outbox",
        correlation_id=str(row.id or row.aggregate_id),
        stage=stage,
        status_label=label,
        responsible_role="purchase_user",
        blocker=blocker,
        next_action=next_action,
        actor_role_key="system",
        request_no=identifiers["requestNo"],
        order_no=identifiers["orderNo"],
        part_no=identifiers["partNo"],
        mold_no=identifiers["moldNo"],
        design_order_id=identifiers["designOrderId"],
        payload=_callback_trace_payload(row, status),
        visible_roles=[
            "design_user",
            "design_manager",
            "purchase_user",
            "purchase_manager",
        ],
        unread_roles=["purchase_user"],
        occurred_at=occurred_at,
    )


def _callback_trace_status(
    row: ExternalCallbackOutbox,
    status: str,
) -> tuple[str, str, str | None, str]:
    if status == "sent":
        return "erp_callback_sent", "ERP 已回写", None, "继续采购流程跟进"
    if status == "failed":
        return "erp_callback_failed", "ERP 回写失败", row.last_error, "采购人员或管理员处理回写失败"
    if status == "deferred":
        return "erp_callback_retry", "ERP 回写待重试", row.last_error, "等待 Agent outbox 自动重试"
    return "erp_callback_pending", "ERP 待回写", None, "等待 Agent outbox 回写 ERP"


def _callback_trace_payload(row: ExternalCallbackOutbox, status: str) -> dict[str, Any]:
    payload = {
        "eventType": row.event_type,
        "aggregateType": row.aggregate_type,
        "aggregateId": row.aggregate_id,
        "callbackPath": row.callback_path,
        "status": status,
        "attempts": row.attempts,
        "lastError": row.last_error,
        "nextAttemptAt": row.next_attempt_at.isoformat() if row.next_attempt_at else None,
    }
    return {key: value for key, value in payload.items() if value not in (None, "")}


def _callback_trace_dedupe_key(
    row: ExternalCallbackOutbox,
    status: str,
    occurred_at: datetime,
) -> str:
    status_time = row.sent_at or row.next_attempt_at or occurred_at
    return (
        f"erp-callback:{row.id or row.aggregate_id}:"
        f"{status}:{row.attempts}:{status_time.isoformat()}"
    )


def _callback_identifiers(payload: dict[str, Any]) -> dict[str, str | None]:
    details = _list_dicts(
        payload.get("detailsWithQuotes") or payload.get("details") or payload.get("items")
    )
    first_detail = details[0] if details else {}
    return {
        "requestNo": _first_text(
            payload,
            first_detail,
            "requestNo",
            "request_no",
            "sourceRequestNo",
        ),
        "orderNo": _first_text(payload, first_detail, "orderNo", "order_no", "externalOrderId"),
        "partNo": _first_text(
            payload,
            first_detail,
            "partNo",
            "part_no",
            "materialNo",
            "material_no",
        ),
        "moldNo": _first_text(payload, first_detail, "moldNo", "mold_no"),
        "designOrderId": _first_text(
            payload,
            first_detail,
            "designOrderId",
            "design_order_id",
            "externalRequestId",
        ),
    }


def _trace_key(identifiers: dict[str, str | None], fallback: Any) -> str:
    for key in ("requestNo", "orderNo", "designOrderId", "moldNo", "partNo"):
        value = identifiers.get(key)
        if value:
            return value
    return str(fallback or "procurement-erp-callback").strip() or "procurement-erp-callback"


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


def _str_or_none(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None
