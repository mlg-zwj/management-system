"""ERP 推送采购单的本地投影 payload 适配。"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementPurchaseOrder, ProcurementSupplier
from backend.app.modules.procurement.adapters.external_order_inputs import (
    CreateExternalOrderInput,
    dict_payload,
    str_or_none,
)

ExternalAssignmentPayloadBuilder = Callable[..., dict[str, Any]]


def external_create_order_payload(
    *,
    raw_payload: dict[str, Any],
    normalized: CreateExternalOrderInput,
    candidate_suppliers: list[dict[str, Any]],
) -> dict[str, Any]:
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


def external_award_assignment_payload(
    *,
    order: ProcurementPurchaseOrder,
    supplier: ProcurementSupplier,
    raw_supplier: dict[str, Any],
    details: list[dict[str, Any]],
    candidate_suppliers: list[dict[str, Any]],
    deadline_at: datetime | None,
    priority_index: int,
    delivery_date: str | None,
    award_payload: dict[str, Any],
    erp_award_identity: dict[str, Any],
    assignment_payload_builder: ExternalAssignmentPayloadBuilder | None = None,
) -> dict[str, Any]:
    payload_builder = assignment_payload_builder or external_assignment_payload
    payload = payload_builder(
        order=order,
        supplier=supplier,
        raw_supplier=raw_supplier,
        details=details,
        candidate_suppliers=candidate_suppliers,
        requires_price=False,
        deadline_at=deadline_at,
        priority_index=priority_index,
        delivery_date=delivery_date,
    )
    payload.update(erp_award_identity)
    payload["awardPayload"] = award_payload
    return payload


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


def external_assignment_payload(
    *,
    order: ProcurementPurchaseOrder,
    supplier: ProcurementSupplier,
    raw_supplier: dict[str, Any] | None = None,
    details: list[dict[str, Any]],
    candidate_suppliers: list[dict[str, Any]],
    requires_price: bool,
    deadline_at: datetime | None,
    priority_index: int,
    delivery_date: str | None = None,
) -> dict[str, Any]:
    raw_supplier = raw_supplier or {}
    dispatch_id = _first_present(
        raw_supplier,
        "dispatchId",
        "dispatch_id",
        "erpDispatchId",
        "erp_dispatch_id",
        "orderSupplierId",
        "order_supplier_id",
    )
    return {
        "purchaseOrderId": str(order.id),
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "erpDispatchId": dispatch_id,
        "dispatchId": dispatch_id,
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "orderType": order.order_type,
        "priceStatus": order.price_status,
        "deliveryDate": delivery_date,
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "businessStage": "quote" if requires_price else "purchase",
        "supplierPriorityIndex": priority_index,
        "deadlineAt": deadline_at.isoformat() if deadline_at else None,
        "candidateSuppliers": candidate_suppliers,
        "supplier": {
            "supplierId": str(supplier.id),
            "externalSupplierId": supplier.external_supplier_id,
            "partnerId": supplier.external_supplier_id,
            "supplierCode": supplier.supplier_code,
            "supplierName": supplier.supplier_name,
        },
        "details": details,
        "question": (
            "请补充报价，交期按订单要求执行。"
            if requires_price
            else "你已被 ERP 选中，请核对订单交期后确认是否正式接单。"
        ),
    }


def external_candidate_suppliers_payload(
    *,
    suppliers: list[ProcurementSupplier],
    raw_suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    candidates = []
    for index, supplier in enumerate(suppliers, start=1):
        raw = raw_suppliers[index - 1] if index - 1 < len(raw_suppliers) else {}
        priority_index = _positive_int(
            raw.get("priorityIndex")
            or raw.get("rank")
            or raw.get("rankNo")
            or raw.get("rank_no")
            or raw.get("supplierPriorityNo")
            or raw.get("supplier_priority_no"),
            index,
        )
        candidates.append(
            {
                "supplierId": str(supplier.id),
                "externalSupplierId": supplier.external_supplier_id,
                "partnerId": supplier.external_supplier_id,
                "supplierCode": supplier.supplier_code,
                "supplierName": supplier.supplier_name,
                "priorityIndex": priority_index,
                "rank": priority_index,
                "source": "erp_candidate",
                "raw": raw,
            }
        )
    return candidates


def purchase_stage_selected_suppliers(
    payload: dict[str, Any],
    suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """采购单接单阶段必须以 ERP 实际下单供应商为准，不能继续使用候选轮转。"""

    actual_supplier_id = _int_or_none(
        _first_present(
            payload,
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "externalSupplierId",
            "external_supplier_id",
            "selectedSupplierId",
            "selected_supplier_id",
            "recommendedSupplierId",
            "recommended_supplier_id",
        )
    )
    actual_supplier_code = _str_or_none(
        _first_present(
            payload,
            "supplierCode",
            "supplier_code",
            "partnerCode",
            "partner_code",
        )
    )
    matched = [
        supplier
        for supplier in suppliers
        if supplier_payload_matches_actual(
            supplier,
            supplier_id=actual_supplier_id,
            supplier_code=actual_supplier_code,
        )
    ]
    if matched:
        return matched[:1]
    if actual_supplier_id is not None or actual_supplier_code:
        supplier_name = _str_or_none(
            _first_present(
                payload,
                "partnerName",
                "partner_name",
                "supplierName",
                "supplier_name",
                "selectedSupplierName",
                "recommendedSupplierName",
            )
        )
        return [
            {
                "externalSupplierId": actual_supplier_id,
                "partnerId": actual_supplier_id,
                "supplierId": actual_supplier_id,
                "supplierCode": actual_supplier_code,
                "supplierName": (
                    supplier_name or actual_supplier_code or f"ERP供应商{actual_supplier_id}"
                ),
                "priorityIndex": 1,
            }
        ]
    if len(suppliers) == 1:
        return suppliers
    raise ValueError("采购订单接单派发缺少 ERP 实际供应商，不能使用候选供应商轮转。")


def supplier_payload_matches_actual(
    supplier: dict[str, Any],
    *,
    supplier_id: int | None,
    supplier_code: str | None,
) -> bool:
    if supplier_id is not None:
        for key in (
            "partnerId",
            "partner_id",
            "externalSupplierId",
            "external_supplier_id",
            "supplierId",
            "supplier_id",
            "id",
        ):
            if _int_or_none(supplier.get(key)) == supplier_id:
                return True
    if supplier_code:
        normalized_code = supplier_code.strip()
        for key in ("supplierCode", "supplier_code", "partnerCode", "partner_code", "code"):
            if _str_or_none(supplier.get(key)) == normalized_code:
                return True
    return False


def _first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in source and source.get(key) not in (None, ""):
            return source.get(key)
    return None


def _str_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _positive_int(value: Any, default: int) -> int:
    parsed = _int_or_none(value)
    return parsed if parsed is not None and parsed > 0 else default
