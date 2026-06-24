"""ERP 外部采购单主订单 payload。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters.external_order_inputs import (
    CreateExternalOrderInput,
    dict_payload,
    str_or_none,
)
from backend.app.modules.procurement.adapters.split_group_categories import (
    split_groups_from_payload,
)


def external_create_order_payload(
    *,
    raw_payload: dict[str, Any],
    normalized: CreateExternalOrderInput,
    candidate_suppliers: list[dict[str, Any]],
) -> dict[str, Any]:
    split_groups = split_groups_from_payload(raw_payload, fallback_details=normalized.details)
    return {
        "source": "erp_push",
        "requestKey": normalized.request_key,
        "externalOrderId": normalized.external_order_id,
        "externalOrderNo": normalized.external_order_no,
        "orderNo": normalized.order_no,
        "requestNo": normalized.request_no,
        "businessStage": normalized.stage,
        "dispatchMode": (
            "batch_quote"
            if normalized.stage == "quote"
            else "erp_awarded_supplier_acceptance"
        ),
        "requiresPrice": normalized.requires_price,
        "quoteTtlHours": (
            normalized.quote_ttl_hours if normalized.stage == "quote" else None
        ),
        "quoteExpiresAt": (
            normalized.quote_expires_at.isoformat()
            if normalized.quote_expires_at
            else None
        ),
        "replyTimeoutMinutes": normalized.timeout_minutes,
        "details": normalized.details,
        "splitGroups": split_groups,
        "candidateSuppliers": candidate_suppliers,
        "erpPayload": raw_payload,
    }


def external_award_order_id(
    *,
    award_payload: dict[str, Any],
    erp_award_identity: dict[str, Any],
    fallback: str | None,
) -> str | None:
    return (
        str_or_none(erp_award_identity.get("erpOrderId"))
        or str_or_none(erp_award_identity.get("purchaseOrderErpId"))
        or str_or_none(award_payload.get("externalOrderId"))
        or fallback
    )


def external_award_order_payload(
    *,
    current_payload: Any,
    award_payload: dict[str, Any],
    erp_award_identity: dict[str, Any],
    details: list[dict[str, Any]],
    candidate_suppliers: list[dict[str, Any]],
    timeout_minutes: int,
    now: datetime,
) -> dict[str, Any]:
    return {
        **dict_payload(current_payload),
        "businessStage": "purchase",
        "dispatchMode": "erp_awarded_supplier_acceptance",
        "requiresPrice": False,
        "replyTimeoutMinutes": timeout_minutes,
        "awardPayload": award_payload,
        **erp_award_identity,
        "details": details,
        "candidateSuppliers": candidate_suppliers,
        "backendReturn": {
            "type": "erp_award_received",
            "status": "awaiting_supplier_acceptance",
            "updatedAt": now.isoformat(),
        },
    }


def superseded_quote_order_payload(
    *,
    current_payload: Any,
    purchase_order: ProcurementPurchaseOrder,
    now: datetime,
) -> dict[str, Any]:
    return {
        **dict_payload(current_payload),
        "closedReason": "superseded_by_purchase_order",
        "closedAt": now.isoformat(),
        "supersededBy": {
            "purchaseOrderId": str(purchase_order.id),
            "orderNo": purchase_order.order_no,
            "requestKey": purchase_order.request_key,
        },
    }
