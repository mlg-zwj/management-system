"""ERP 外部采购单供应商 assignment payload。"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from backend.app.db.models import ProcurementPurchaseOrder, ProcurementSupplier
from backend.app.modules.procurement.adapters.external_order_payload_utils import _first_present

ExternalAssignmentPayloadBuilder = Callable[..., dict[str, Any]]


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
