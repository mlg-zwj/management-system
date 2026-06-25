from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from backend.app.modules.procurement.adapters.supplier_quote_payloads import (
    quote_results_from_payload,
    supplier_assignment_quote_payload,
    supplier_quote_rejection_order_payload,
    supplier_quote_rejection_record_payload,
    supplier_quote_reply_order_payload,
)


def test_supplier_assignment_quote_payload_records_latest_quote() -> None:
    now = datetime(2026, 6, 19, 11, 0, tzinfo=timezone.utc)

    payload = supplier_assignment_quote_payload(
        {"requiresPrice": True},
        reply={
            "finalConfirmedPrice": 120,
            "linePrices": [{"materialNo": "A1", "price": 60}, "bad"],
            "deliveryDate": "2026-06-30",
            "remark": "可供",
        },
        quoted_at=now,
    )

    assert payload["requiresPrice"] is True
    assert payload["finalConfirmedPrice"] == 120
    assert payload["linePrices"] == [{"materialNo": "A1", "price": 60}]
    assert payload["quote"]["deliveryDate"] == "2026-06-30"
    assert payload["quote"]["quotedAt"] == now.isoformat()


def test_supplier_quote_reply_order_payload_upserts_quote_result() -> None:
    now = datetime(2026, 6, 19, 11, 0, tzinfo=timezone.utc)
    assignment_id = uuid4()
    assignment = SimpleNamespace(
        id=assignment_id,
        supplier_code="S1",
        supplier_name="供应商一",
        payload={},
    )

    payload = supplier_quote_reply_order_payload(
        {
            "details": [{"materialName": "零件A"}],
            "quoteResults": [
                {"orderSupplierId": str(assignment_id), "finalConfirmedPrice": 100}
            ],
        },
        assignment=assignment,
        reply={
            "finalConfirmedPrice": 128,
            "deliveryDate": "2026-06-30",
            "linePrices": [{"detailIndex": 1, "quotedPrice": 128}],
        },
        now=now,
    )

    assert len(payload["quoteResults"]) == 1
    assert payload["quoteResults"][0]["finalConfirmedPrice"] == 128
    assert payload["detailsWithQuotes"][0]["supplierQuotes"][0]["supplierCode"] == "S1"
    assert payload["backendReturn"]["type"] == "quote_collected"
    assert payload["backendDecision"]["decisionLogic"] == "blank"


def test_supplier_quote_reply_order_payload_derives_total_from_line_quantity() -> None:
    now = datetime(2026, 6, 19, 11, 0, tzinfo=timezone.utc)
    assignment = SimpleNamespace(
        id=uuid4(),
        supplier_code="S1",
        supplier_name="渚涘簲鍟嗕竴",
        payload={},
    )

    payload = supplier_quote_reply_order_payload(
        {"details": [{"materialName": "A", "quantity": 2}, {"materialName": "B", "quantity": 3}]},
        assignment=assignment,
        reply={
            "deliveryDate": "2026-06-30",
            "linePrices": [
                {"detailIndex": 1, "quotedPrice": 8},
                {"detailIndex": 2, "quotedPrice": 9},
            ],
        },
        now=now,
    )

    quote_result = payload["quoteResults"][0]
    assert quote_result["finalConfirmedPrice"] == 43
    assert quote_result["linePrices"][0]["quantity"] == 2
    assert quote_result["linePrices"][1]["quantity"] == 3


def test_supplier_quote_rejection_payload_records_rejection_and_backend_decision() -> None:
    now = datetime(2026, 6, 19, 11, 0, tzinfo=timezone.utc)
    assignment = SimpleNamespace(
        id=uuid4(),
        supplier_code="S1",
        supplier_name="供应商一",
    )

    payload = supplier_quote_rejection_record_payload(
        {"rejectedQuoteSuppliers": [{"orderSupplierId": "other"}]},
        assignment=assignment,
        now=now,
    )
    payload = supplier_quote_rejection_order_payload(
        payload,
        assignment=assignment,
        order_status="quote_rejected_pending_backend_decision",
        needs_backend_decision=True,
        now=now,
    )

    assert [row["orderSupplierId"] for row in payload["rejectedQuoteSuppliers"]] == [
        "other",
        str(assignment.id),
    ]
    assert payload["backendDecision"]["type"] == "quote_all_rejected"
    assert payload["backendReturn"]["type"] == "quote_supplier_rejected"
    assert payload["backendReturn"]["status"] == "quote_rejected_pending_backend_decision"


def test_quote_results_from_payload_filters_non_dict_rows() -> None:
    assert quote_results_from_payload({"quoteResults": [{"id": 1}, "bad", None]}) == [
        {"id": 1}
    ]
