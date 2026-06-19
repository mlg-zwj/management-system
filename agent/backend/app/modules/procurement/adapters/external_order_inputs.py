"""ERP 推送采购单的输入归一化适配。"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID


@dataclass(slots=True)
class CreateExternalOrderInput:
    request_key: str
    buyer_user_id: UUID
    external_order_id: str | None
    external_order_no: str | None
    request_no: str | None
    price_status: str | None
    suppliers: list[dict[str, Any]]
    order_type: str
    stage: str
    requires_price: bool
    quote_ttl_hours: int
    timeout_minutes: int
    quote_expires_at: datetime | None
    order_no: str
    details: list[dict[str, Any]]


@dataclass(slots=True)
class AwardExternalOrderInput:
    suppliers: list[dict[str, Any]]
    timeout_minutes: int


@dataclass(slots=True)
class RelatedDecisionQuoteInput:
    group_id: str | None
    group_no: str | None
    request_keys: set[str]


ExternalPayloadHasPrice = Callable[[dict[str, Any]], bool]
PurchaseStageSelectedSuppliers = Callable[
    [dict[str, Any], list[dict[str, Any]]],
    list[dict[str, Any]],
]


def normalize_create_external_order_input(
    payload: dict[str, Any],
    *,
    now: datetime,
    default_quote_ttl_hours: int,
    default_reply_timeout_minutes: int,
    external_payload_has_price: ExternalPayloadHasPrice,
    purchase_stage_selected_suppliers: PurchaseStageSelectedSuppliers,
) -> CreateExternalOrderInput:
    request_key = str(payload.get("requestKey") or "").strip()
    if not request_key:
        raise ValueError("requestKey 不能为空。")
    suppliers_payload = list_dicts(payload.get("suppliers"))
    if not suppliers_payload:
        raise ValueError("供应商列表不能为空。")

    order_type = str(
        payload.get("orderType")
        or payload.get("businessType")
        or ("purchase" if external_payload_has_price(payload) else "quote")
    )
    stage = "purchase" if order_type.lower() in {"purchase", "order", "acceptance"} else "quote"
    quote_ttl_hours = positive_int(payload.get("quoteTtlHours"), default_quote_ttl_hours)
    timeout_minutes = positive_int(
        payload.get("replyTimeoutMinutes"),
        default_reply_timeout_minutes,
    )
    selected_suppliers = sorted(
        suppliers_payload,
        key=lambda item: positive_int(
            item.get("priorityIndex") or item.get("rank") or item.get("supplierRank"),
            suppliers_payload.index(item) + 1,
        ),
    )
    if stage == "purchase":
        selected_suppliers = purchase_stage_selected_suppliers(payload, selected_suppliers)

    return CreateExternalOrderInput(
        request_key=request_key,
        buyer_user_id=uuid_or_nil(payload.get("buyerUserId")),
        external_order_id=str_or_none(payload.get("externalOrderId")),
        external_order_no=str_or_none(payload.get("externalOrderNo")),
        request_no=str_or_none(payload.get("requestNo")),
        price_status=str_or_none(payload.get("priceStatus")),
        suppliers=selected_suppliers,
        order_type=order_type,
        stage=stage,
        requires_price=stage == "quote",
        quote_ttl_hours=quote_ttl_hours,
        timeout_minutes=timeout_minutes,
        quote_expires_at=now + timedelta(hours=quote_ttl_hours) if stage == "quote" else None,
        order_no=str(
            payload.get("orderNo")
            or payload.get("externalOrderNo")
            or payload.get("requestNo")
            or request_key
        ),
        details=list_dicts(payload.get("details")),
    )


def normalize_award_external_order_input(
    payload: dict[str, Any],
    *,
    default_reply_timeout_minutes: int,
    purchase_stage_selected_suppliers: PurchaseStageSelectedSuppliers,
) -> AwardExternalOrderInput:
    selected_payload = list_dicts(payload.get("suppliers")) or list_dicts(
        payload.get("selectedSuppliers")
    )
    if not selected_payload and payload.get("supplierCode"):
        selected_payload = [payload]
    if not selected_payload:
        raise ValueError("选中的供应商列表不能为空。")
    return AwardExternalOrderInput(
        suppliers=purchase_stage_selected_suppliers(payload, selected_payload),
        timeout_minutes=positive_int(
            payload.get("replyTimeoutMinutes"),
            default_reply_timeout_minutes,
        ),
    )


def related_decision_quote_input(payload: dict[str, Any]) -> RelatedDecisionQuoteInput:
    erp_payload = dict_payload(payload.get("payload"))
    group_id = str_or_none(
        payload.get("groupId")
        or payload.get("decisionGroupId")
        or erp_payload.get("groupId")
        or erp_payload.get("decisionGroupId")
    )
    group_no = str_or_none(
        payload.get("groupNo")
        or payload.get("decisionGroupNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("groupNo")
        or erp_payload.get("decisionGroupNo")
    )
    return RelatedDecisionQuoteInput(
        group_id=group_id,
        group_no=group_no,
        request_keys={
            f"erp-decision-group:{value}:quote"
            for value in (group_id, group_no)
            if value
        },
    )


def award_order_details(
    payload: dict[str, Any],
    *,
    current_payload: Any,
) -> list[dict[str, Any]]:
    return list_dicts(payload.get("details")) or list_dicts(
        dict_payload(current_payload).get("details")
    )


def dict_payload(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def uuid_or_nil(value: Any) -> UUID:
    if value in (None, ""):
        return UUID("00000000-0000-0000-0000-000000000000")
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return UUID("00000000-0000-0000-0000-000000000000")
