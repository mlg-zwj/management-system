from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

from backend.app.modules.procurement.adapters import external_order_inputs
from backend.app.modules.procurement.adapters import external_order_payloads
from backend.app.modules.procurement.adapters.external_order_payloads import (
    purchase_stage_selected_suppliers,
)


NOW = datetime(2026, 6, 19, 8, 0, tzinfo=timezone.utc)


def _has_price(payload: dict[str, object]) -> bool:
    return any(
        isinstance(item, dict) and item.get("unitPrice")
        for item in payload.get("details", [])  # type: ignore[union-attr]
    )


def test_external_create_order_payload_uses_normalized_input() -> None:
    raw_payload = {
        "requestKey": "REQ-PO",
        "buyerUserId": "bad-uuid",
        "externalOrderId": 216,
        "externalOrderNo": "PO-ERP",
        "requestNo": "PR-1",
        "priceStatus": "priced",
        "details": [{"partName": "A", "unitPrice": 88.5}],
        "suppliers": [{"supplierCode": "S-1"}],
    }
    normalized = external_order_inputs.normalize_create_external_order_input(
        raw_payload,
        now=NOW,
        default_quote_ttl_hours=24,
        default_reply_timeout_minutes=30,
        external_payload_has_price=_has_price,
        purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
    )

    payload = external_order_payloads.external_create_order_payload(
        raw_payload=raw_payload,
        normalized=normalized,
        candidate_suppliers=[{"supplierCode": "S-1"}],
    )

    assert normalized.buyer_user_id == UUID("00000000-0000-0000-0000-000000000000")
    assert normalized.external_order_id == "216"
    assert payload["businessStage"] == "purchase"
    assert payload["dispatchMode"] == "erp_awarded_supplier_acceptance"
    assert payload["requiresPrice"] is False
    assert payload["quoteExpiresAt"] is None
    assert payload["erpPayload"] is raw_payload


def test_external_award_order_payload_preserves_existing_and_adds_backend_return() -> None:
    payload = external_order_payloads.external_award_order_payload(
        current_payload={"kept": "yes", "businessStage": "quote"},
        award_payload={"externalOrderId": "PO-216"},
        erp_award_identity={"erpOrderId": 216, "dispatchId": 9301},
        details=[{"partName": "A"}],
        candidate_suppliers=[{"supplierCode": "S-1"}],
        timeout_minutes=15,
        now=NOW,
    )

    assert payload["kept"] == "yes"
    assert payload["businessStage"] == "purchase"
    assert payload["dispatchMode"] == "erp_awarded_supplier_acceptance"
    assert payload["requiresPrice"] is False
    assert payload["replyTimeoutMinutes"] == 15
    assert payload["awardPayload"] == {"externalOrderId": "PO-216"}
    assert payload["erpOrderId"] == 216
    assert payload["dispatchId"] == 9301
    assert payload["backendReturn"] == {
        "type": "erp_award_received",
        "status": "awaiting_supplier_acceptance",
        "updatedAt": NOW.isoformat(),
    }


def test_external_award_order_id_prefers_erp_identity_then_payload_then_fallback() -> None:
    assert (
        external_order_payloads.external_award_order_id(
            award_payload={"externalOrderId": "from-payload"},
            erp_award_identity={"erpOrderId": 216},
            fallback="old",
        )
        == "216"
    )
    assert (
        external_order_payloads.external_award_order_id(
            award_payload={"externalOrderId": "from-payload"},
            erp_award_identity={},
            fallback="old",
        )
        == "from-payload"
    )


def test_external_award_assignment_payload_adds_award_identity() -> None:
    order = SimpleNamespace(
        id=uuid4(),
        request_key="REQ-1",
        external_order_id="216",
        order_no="PO-216",
        request_no="PR-1",
        order_type="purchase",
        price_status="priced",
    )
    supplier = SimpleNamespace(
        id=uuid4(),
        external_supplier_id=202,
        supplier_code="S-1",
        supplier_name="供应商A",
    )
    award_payload = {"supplierCode": "S-1"}

    payload = external_order_payloads.external_award_assignment_payload(
        order=order,  # type: ignore[arg-type]
        supplier=supplier,  # type: ignore[arg-type]
        raw_supplier={"dispatchId": 9301},
        details=[{"partName": "A"}],
        candidate_suppliers=[{"supplierCode": "S-1"}],
        deadline_at=None,
        priority_index=1,
        delivery_date="2026-06-20",
        award_payload=award_payload,
        erp_award_identity={"erpOrderId": 216, "dispatchId": 9301},
    )

    assert payload["requiresPrice"] is False
    assert payload["businessStage"] == "purchase"
    assert payload["deliveryDate"] == "2026-06-20"
    assert payload["erpOrderId"] == 216
    assert payload["dispatchId"] == 9301
    assert payload["awardPayload"] is award_payload


def test_external_quote_assignment_payload_preserves_erp_dispatch_identity() -> None:
    order = SimpleNamespace(
        id=uuid4(),
        request_key="erp-purchase-inquiry:PG20260625009:quote",
        external_order_id="506",
        order_no="PG20260625009",
        request_no="PR20260625094045",
        order_type="quote",
        price_status="unpriced",
    )
    supplier = SimpleNamespace(
        id=uuid4(),
        external_supplier_id=920217,
        supplier_code="ERP-PARTNER-920217",
        supplier_name="青岛邓澳模具制造有限公司",
    )

    payload = external_order_payloads.external_assignment_payload(
        order=order,  # type: ignore[arg-type]
        supplier=supplier,  # type: ignore[arg-type]
        raw_supplier={"externalSupplierId": 920217, "dispatchId": 5761, "erpDispatchId": 5761},
        details=[{"partName": "顶料销"}],
        candidate_suppliers=[{"supplierCode": "ERP-PARTNER-920217"}],
        requires_price=True,
        deadline_at=None,
        priority_index=1,
        delivery_date="2026-06-26 09:47:00",
    )

    assert payload["requiresPrice"] is True
    assert payload["dispatchId"] == 5761
    assert payload["erpDispatchId"] == 5761


def test_superseded_quote_order_payload_records_purchase_order_reference() -> None:
    purchase_order = SimpleNamespace(
        id=uuid4(),
        order_no="PO-216",
        request_key="erp-purchase-order:216:purchase",
    )

    payload = external_order_payloads.superseded_quote_order_payload(
        current_payload={"kept": True},
        purchase_order=purchase_order,  # type: ignore[arg-type]
        now=NOW,
    )

    assert payload["kept"] is True
    assert payload["closedReason"] == "superseded_by_purchase_order"
    assert payload["closedAt"] == NOW.isoformat()
    assert payload["supersededBy"] == {
        "purchaseOrderId": str(purchase_order.id),
        "orderNo": "PO-216",
        "requestKey": "erp-purchase-order:216:purchase",
    }
