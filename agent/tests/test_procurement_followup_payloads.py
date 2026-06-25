from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import erp_buyer_actions
from backend.app.modules.procurement.adapters.followup_payloads import (
    delivery_text_from_mapping,
    followup_task_from_acceptance,
    supplier_reply_with_order_delivery,
)

UTC = timezone.utc


def _order(*, payload: dict | None = None) -> ProcurementPurchaseOrder:
    now = datetime(2026, 6, 18, 9, tzinfo=UTC)
    return ProcurementPurchaseOrder(
        id=uuid4(),
        buyer_user_id=uuid4(),
        request_key="REQ-1",
        external_order_id="ERP-1",
        order_no="PO-1",
        request_no="PR-1",
        order_type="purchase",
        business_stage="purchase",
        status="awaiting_supplier_acceptance",
        payload=payload or {},
        published_at=now,
        created_at=now,
        updated_at=now,
    )


def _assignment(
    order: ProcurementPurchaseOrder,
    *,
    payload: dict | None = None,
    reply: dict | None = None,
) -> ProcurementOrderSupplier:
    now = datetime(2026, 6, 18, 9, tzinfo=UTC)
    return ProcurementOrderSupplier(
        id=uuid4(),
        purchase_order_id=order.id,
        supplier_id=uuid4(),
        supplier_auth_user_id=uuid4(),
        supplier_code="S1",
        supplier_name="供应商一",
        priority_index=1,
        status="accepted",
        payload=payload or {"supplierPriorityIndex": 1},
        reply=reply,
        published_at=now,
        created_at=now,
        updated_at=now,
    )


def test_delivery_text_from_mapping_supports_common_erp_keys() -> None:
    assert delivery_text_from_mapping({"required_delivery_date": "2026.06.20"}) == "2026.06.20"


def test_supplier_reply_with_order_delivery_prefers_order_authoritative_date() -> None:
    order = _order(payload={"deliveryDate": "2026-06-20"})
    assignment = _assignment(order)

    reply = supplier_reply_with_order_delivery(
        order=order,
        assignment=assignment,
        reply={"accepted": True, "deliveryDate": "2099-01-01", "deliveryDays": 99},
    )

    assert reply == {"accepted": True, "deliveryDate": "2026-06-20"}


def test_followup_task_from_acceptance_builds_task_payload_and_cadence() -> None:
    now = datetime(2026, 6, 18, 9, tzinfo=UTC)
    order = _order(payload={"deliveryDate": "2026-06-20"})
    assignment = _assignment(order, reply={"accepted": True})

    task = followup_task_from_acceptance(order=order, assignment=assignment, now=now)

    assert task is not None
    assert task.delivery_date == "2026-06-20"
    assert task.cadence_hours == 12
    assert task.due_at == now + timedelta(hours=12)
    assert task.payload["acceptedReply"] == {"accepted": True}


def test_erp_buyer_actions_owns_quote_selection_and_projection_payloads() -> None:
    order = _order()
    assignment = _assignment(order)

    selected = erp_buyer_actions.best_quote_result(
        [
            {"supplierCode": "S2", "finalConfirmedPrice": 200, "quotedAt": "2026-06-18T10:00:00"},
            {"supplierCode": "S1", "finalConfirmedPrice": 120, "quotedAt": "2026-06-18T11:00:00"},
        ]
    )
    quote_payload = erp_buyer_actions.quote_result_payload(
        assignment,
        {"finalConfirmedPrice": 120, "deliveryDate": "2026-06-20"},
        datetime(2026, 6, 18, 12, tzinfo=UTC),
    )
    supplier_payload = erp_buyer_actions.supplier_candidate_payload(assignment)

    assert selected["supplierCode"] == "S1"
    assert quote_payload["orderSupplierId"] == str(assignment.id)
    assert quote_payload["finalConfirmedPrice"] == 120
    assert supplier_payload == {
        "orderSupplierId": str(assignment.id),
        "supplierCode": "S1",
        "supplierName": "供应商一",
        "supplierPriorityIndex": 1,
        "status": "accepted",
    }


def test_quote_total_price_multiplies_line_price_by_quantity() -> None:
    quote = {
        "linePrices": [
            {"detailIndex": 1, "quotedPrice": 8, "quantity": 2},
            {"detailIndex": 2, "quotedPrice": "9.5", "orderQuantity": "3"},
        ]
    }

    assert erp_buyer_actions.quote_total_price(quote) == 44.5


def test_quote_delivery_date_accepts_supplier_quote_delivery_aliases() -> None:
    assert (
        erp_buyer_actions.quote_delivery_date(
            {
                "supplierDeliveryDate": "2026-06-25 00:00:00",
                "expectedDate": "2026-06-20",
            }
        )
        == "2026-06-25"
    )


def test_quote_delivery_date_can_resolve_lead_time_days_from_quote_time() -> None:
    assert (
        erp_buyer_actions.quote_delivery_date(
            {"deliveryDays": 3, "quotedAt": "2026-06-20T09:00:00"}
        )
        == "2026-06-23"
    )
