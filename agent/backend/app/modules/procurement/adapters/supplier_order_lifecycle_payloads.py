"""供应商订单生命周期 payload 构造。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.modules.procurement.adapters import buyer_quote_result_payloads


def backend_decision_payload(
    *,
    event_type: str,
    decision_status: str,
    message: str,
    assignment: Any,
    next_supplier: Any | None,
    timeout_minutes: int | None,
    now: datetime,
) -> dict[str, Any]:
    return {
        "type": event_type,
        "status": decision_status,
        "decisionLogic": "auto_round_robin",
        "message": message,
        "currentSupplier": buyer_quote_result_payloads.supplier_candidate_payload(assignment),
        "nextSupplier": buyer_quote_result_payloads.supplier_candidate_payload(next_supplier)
        if next_supplier is not None
        else None,
        "timeoutMinutes": timeout_minutes,
        "updatedAt": now.isoformat(),
    }


def backend_return_payload(
    *,
    event_type: str,
    return_status: str,
    message: str,
    assignment: Any,
    next_supplier: Any | None,
    now: datetime,
) -> dict[str, Any]:
    return {
        "type": event_type,
        "status": return_status,
        "message": message,
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "nextSupplier": buyer_quote_result_payloads.supplier_candidate_payload(next_supplier)
        if next_supplier is not None
        else None,
        "updatedAt": now.isoformat(),
    }


def assignment_backend_decision_payload(
    current_payload: Any,
    *,
    event_type: str,
    backend_decision: dict[str, Any],
) -> dict[str, Any]:
    return {
        **_dict(current_payload),
        "closedReason": event_type,
        "backendDecision": dict(backend_decision),
    }


def next_supplier_acceptance_payload(
    current_payload: Any,
    *,
    event_type: str,
    previous_assignment: Any,
) -> dict[str, Any]:
    return {
        **_dict(current_payload),
        "requiresPrice": False,
        "inquiryMode": "acceptance_only",
        "businessStage": "purchase",
        "deadlineAt": None,
        "publishedAfter": event_type,
        "previousSupplier": buyer_quote_result_payloads.supplier_candidate_payload(
            previous_assignment
        ),
    }


def supplier_backend_decision_callback_payload(
    *,
    event_type: str,
    order: Any,
    assignment: Any,
    next_supplier: Any | None,
    timeout_minutes: int | None,
    message: str,
    now: datetime,
) -> dict[str, Any]:
    return {
        "eventType": event_type,
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "purchaseOrderId": str(order.id),
        "orderSupplierId": str(assignment.id),
        "orderNo": order.order_no,
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "nextSupplier": buyer_quote_result_payloads.supplier_candidate_payload(next_supplier),
        "timeoutMinutes": timeout_minutes,
        "message": message,
        "createdAt": now.isoformat(),
    }


def no_supplier_accepted_callback_payload(
    *,
    order: Any,
    assignment: Any,
    now: datetime,
) -> dict[str, Any]:
    return {
        "eventType": "no_supplier_accepted",
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "purchaseOrderId": str(order.id),
        "orderNo": order.order_no,
        "lastSupplier": buyer_quote_result_payloads.supplier_candidate_payload(assignment),
        "createdAt": now.isoformat(),
    }


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}
