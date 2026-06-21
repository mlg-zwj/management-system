"""采购供应商和导入订单输入 payload 适配。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from backend.app.db.models import ProcurementSupplier
from backend.app.modules.procurement.adapters.spreadsheet_imports import ParsedPurchaseOrder


def assignment_payload(
    parsed: ParsedPurchaseOrder,
    supplier: ProcurementSupplier,
    order_id: UUID,
) -> dict[str, Any]:
    requires_price = not parsed.has_price
    question = (
        "采购单已包含价格，请核对订单交期后确认是否接单。"
        if not requires_price
        else "采购单未包含价格，请补充报价并确认是否接单，交期按订单要求执行。"
    )
    return {
        "purchaseOrderId": str(order_id),
        "orderNo": parsed.order_no,
        "requestNo": parsed.request_no,
        "orderType": parsed.order_type,
        "priceStatus": parsed.price_status,
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "totalPrice": parsed.total_price,
        "supplier": {
            "supplierId": str(supplier.id),
            "supplierCode": supplier.supplier_code,
            "supplierName": supplier.supplier_name,
        },
        "details": parsed.details,
        "question": question,
    }


def local_order_payload(
    parsed: ParsedPurchaseOrder,
    *,
    selected_category: str | None,
    supplier_category: str | None,
    supplier_start: int | None,
    supplier_end: int | None,
    source_file_id: str | None,
    source_filename: str | None,
    file_path: str | Path,
    quote_expires_at: datetime | None,
    reply_timeout_minutes: int,
) -> dict[str, Any]:
    return {
        "title": parsed.title,
        "hasPrice": parsed.has_price,
        "totalPrice": parsed.total_price,
        "dispatchMode": (
            "acceptance_priority_round_robin" if parsed.has_price else "batch_quote"
        ),
        "replyTimeoutMinutes": reply_timeout_minutes if parsed.has_price else None,
        "businessStage": "purchase" if parsed.has_price else "quote",
        "quoteExpiresAt": quote_expires_at.isoformat() if quote_expires_at else None,
        "details": parsed.details,
        "supplierCategory": selected_category,
        "supplierCategorySource": "message" if supplier_category else "order_type",
        "supplierRange": {
            "start": supplier_start,
            "end": supplier_end,
        },
        "sourceFile": {
            "fileId": source_file_id,
            "filename": source_filename,
            "path": str(file_path),
        },
    }


def local_assignment_payload(
    parsed: ParsedPurchaseOrder,
    supplier: ProcurementSupplier,
    order_id: UUID,
    *,
    dispatch_mode: str,
    priority_index: int,
    queued_reason: str | None = None,
) -> dict[str, Any]:
    payload = assignment_payload(parsed, supplier, order_id)
    payload["dispatchMode"] = dispatch_mode
    payload["supplierPriorityIndex"] = priority_index
    if queued_reason:
        payload["queuedReason"] = queued_reason
    return payload


def supplier_fields(payload: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    mapping = {
        "externalSupplierId": "external_supplier_id",
        "supplierCode": "supplier_code",
        "supplierName": "supplier_name",
        "category": "category",
        "region": "region",
        "contactName": "contact_name",
        "contactPhone": "contact_phone",
        "supplierRank": "supplier_rank",
        "paymentTerms": "payment_terms",
        "authUserId": "auth_user_id",
        "isActive": "is_active",
        "status": "status",
        "remark": "remark",
    }
    fields: dict[str, Any] = {}
    for source_key, target_key in mapping.items():
        if source_key not in payload:
            continue
        value = payload[source_key]
        if value in ("", None) and target_key not in {"auth_user_id", "remark"}:
            if partial:
                continue
            value = None
        if target_key == "auth_user_id":
            fields[target_key] = UUID(str(value)) if value not in (None, "") else None
        elif target_key in {"external_supplier_id", "supplier_rank"}:
            fields[target_key] = _int_or_none(value)
        elif target_key == "is_active":
            fields[target_key] = bool(value)
        else:
            fields[target_key] = _str_or_none(value)
    if not partial:
        if not fields.get("supplier_code") or not fields.get("supplier_name"):
            raise ValueError("供应商编码和供应商名称不能为空。")
        fields.setdefault("status", "active")
        fields.setdefault("is_active", True)
        fields.setdefault("metadata_", {})
    return fields


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None
