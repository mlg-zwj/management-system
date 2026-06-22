"""采购订单与供应商 assignment payload。"""

from __future__ import annotations

from typing import Any

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters.order_payload_utils import json_object_payload


def purchase_order_payload(row: ProcurementPurchaseOrder | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "id": str(row.id),
        "sourceSessionId": str(row.source_session_id) if row.source_session_id else None,
        "buyerUserId": str(row.buyer_user_id),
        "requestKey": row.request_key,
        "externalOrderId": row.external_order_id,
        "orderNo": row.order_no,
        "requestNo": row.request_no,
        "orderType": row.order_type,
        "priceStatus": row.price_status,
        "businessStage": row.business_stage,
        "status": row.status,
        "sourceFileId": row.source_file_id,
        "sourceFilename": row.source_filename,
        "payload": json_object_payload(row.payload),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "quoteExpiresAt": row.quote_expires_at.isoformat() if row.quote_expires_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def order_supplier_payload(
    row: ProcurementOrderSupplier,
    order: ProcurementPurchaseOrder | None,
) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "purchaseOrderId": str(row.purchase_order_id),
        "supplierId": str(row.supplier_id),
        "supplierAuthUserId": str(row.supplier_auth_user_id)
        if row.supplier_auth_user_id
        else None,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "priorityIndex": row.priority_index,
        "status": row.status,
        "payload": json_object_payload(row.payload),
        "reply": json_object_payload(row.reply) if row.reply is not None else None,
        "order": purchase_order_payload(order),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "deadlineAt": row.deadline_at.isoformat() if row.deadline_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "repliedAt": row.replied_at.isoformat() if row.replied_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }
