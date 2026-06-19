from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from backend.app.modules.procurement.adapters.supplier_acceptance_payloads import (
    supplier_order_accepted_callback_payload,
    supplier_order_accepted_order_payload,
    supplier_order_accepted_sibling_payload,
)


def test_supplier_order_accepted_order_payload_preserves_existing_payload() -> None:
    now = datetime(2026, 6, 19, 10, 30, tzinfo=timezone.utc)
    assignment = SimpleNamespace(
        id=uuid4(),
        supplier_code="S1",
        supplier_name="供应商一",
    )

    payload = supplier_order_accepted_order_payload(
        {"erpOrderId": 8801},
        assignment=assignment,
        reply={"deliveryDate": "2026-06-30"},
        now=now,
    )

    assert payload["erpOrderId"] == 8801
    assert payload["acceptedSupplier"] == {
        "orderSupplierId": str(assignment.id),
        "supplierCode": "S1",
        "supplierName": "供应商一",
        "deliveryDate": "2026-06-30",
        "acceptedAt": now.isoformat(),
    }
    assert payload["backendReturn"]["type"] == "supplier_order_accepted"
    assert payload["backendReturn"]["status"] == "accepted"
    assert payload["backendReturn"]["message"] == "供应商已确认接单。"


def test_supplier_order_accepted_sibling_payload_records_close_reason() -> None:
    now = datetime(2026, 6, 19, 10, 30, tzinfo=timezone.utc)

    payload = supplier_order_accepted_sibling_payload(
        {"requiresPrice": False},
        reason="accepted_by_other_supplier",
        now=now,
    )

    assert payload == {
        "requiresPrice": False,
        "closedReason": "accepted_by_other_supplier",
        "closedAt": now.isoformat(),
    }


def test_supplier_order_accepted_callback_payload_includes_erp_identity() -> None:
    now = datetime(2026, 6, 19, 10, 30, tzinfo=timezone.utc)
    order = SimpleNamespace(
        id=uuid4(),
        request_key="REQ-1",
        external_order_id="8801",
        order_no="PO-1",
        request_no="PR-1",
    )
    assignment = SimpleNamespace(
        id=uuid4(),
        supplier_code="S1",
        supplier_name="供应商一",
    )

    payload = supplier_order_accepted_callback_payload(
        order=order,
        assignment=assignment,
        reply={"accepted": True},
        erp_order_id=8801,
        dispatch_id=9301,
        now=now,
    )

    assert payload["eventType"] == "supplier_order_accepted"
    assert payload["erpOrderId"] == 8801
    assert payload["dispatchId"] == 9301
    assert payload["erpDispatchId"] == 9301
    assert payload["requestNo"] == "PR-1"
    assert payload["reply"] == {"accepted": True}
