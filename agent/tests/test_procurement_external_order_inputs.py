from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from backend.app.modules.procurement.adapters import external_order_inputs
from backend.app.modules.procurement.adapters.external_order_payloads import (
    purchase_stage_selected_suppliers,
)


NOW = datetime(2026, 6, 19, 8, 0, tzinfo=timezone.utc)


def _has_price(payload: dict[str, object]) -> bool:
    return any(
        isinstance(item, dict) and item.get("unitPrice")
        for item in payload.get("details", [])  # type: ignore[union-attr]
    )


def test_create_external_order_input_normalizes_quote_defaults_and_supplier_order() -> None:
    normalized = external_order_inputs.normalize_create_external_order_input(
        {
            "requestKey": " REQ-1 ",
            "externalOrderNo": "PG-001",
            "quoteTtlHours": "2",
            "replyTimeoutMinutes": "-1",
            "details": [{"partName": "A"}],
            "suppliers": [
                {"supplierCode": "S-2", "rank": 2},
                {"supplierCode": "S-1", "priorityIndex": 1},
            ],
        },
        now=NOW,
        default_quote_ttl_hours=24,
        default_reply_timeout_minutes=30,
        external_payload_has_price=_has_price,
        purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
    )

    assert normalized.request_key == "REQ-1"
    assert normalized.stage == "quote"
    assert normalized.requires_price is True
    assert normalized.order_no == "PG-001"
    assert normalized.timeout_minutes == 30
    assert normalized.quote_expires_at == NOW + timedelta(hours=2)
    assert [item["supplierCode"] for item in normalized.suppliers] == ["S-1", "S-2"]


def test_create_external_order_input_filters_purchase_to_erp_awarded_supplier() -> None:
    normalized = external_order_inputs.normalize_create_external_order_input(
        {
            "requestKey": "REQ-PO",
            "partnerId": 202,
            "partnerName": "供应商B",
            "details": [{"partName": "A", "unitPrice": 88.5}],
            "suppliers": [
                {"externalSupplierId": 101, "supplierCode": "S101"},
                {"externalSupplierId": 202, "supplierCode": "S202"},
            ],
        },
        now=NOW,
        default_quote_ttl_hours=24,
        default_reply_timeout_minutes=30,
        external_payload_has_price=_has_price,
        purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
    )

    assert normalized.stage == "purchase"
    assert normalized.requires_price is False
    assert normalized.quote_expires_at is None
    assert len(normalized.suppliers) == 1
    assert normalized.suppliers[0]["externalSupplierId"] == 202


def test_award_external_order_input_supports_single_supplier_code_fallback() -> None:
    normalized = external_order_inputs.normalize_award_external_order_input(
        {"supplierCode": "S-1", "replyTimeoutMinutes": "7"},
        default_reply_timeout_minutes=30,
        purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
    )

    assert normalized.timeout_minutes == 7
    assert normalized.suppliers == [{"supplierCode": "S-1", "replyTimeoutMinutes": "7"}]


def test_related_decision_quote_input_normalizes_group_aliases() -> None:
    normalized = external_order_inputs.related_decision_quote_input(
        {
            "externalOrderNo": "PG-001",
            "payload": {"decisionGroupId": 506, "decisionGroupNo": "PG-ERP"},
        }
    )

    assert normalized.group_id == "506"
    assert normalized.group_no == "PG-001"
    assert normalized.request_keys == {
        "erp-decision-group:506:quote",
        "erp-decision-group:PG-001:quote",
    }


def test_award_order_details_prefers_current_payload_details() -> None:
    details = external_order_inputs.award_order_details(
        {"details": [{"partName": "new"}]},
        current_payload={"details": [{"partName": "old"}]},
    )

    assert details == [{"partName": "new"}]


def test_award_order_details_falls_back_to_existing_payload() -> None:
    details = external_order_inputs.award_order_details(
        {"details": []},
        current_payload={"details": [{"partName": "old"}]},
    )

    assert details == [{"partName": "old"}]


def test_award_order_details_supports_json_existing_payload() -> None:
    details = external_order_inputs.award_order_details(
        {},
        current_payload='{"details": [{"partName": "json-old"}]}',
    )

    assert details == [{"partName": "json-old"}]


def test_award_order_details_returns_empty_list_for_invalid_payloads() -> None:
    assert external_order_inputs.award_order_details({}, current_payload="not-json") == []


def test_external_order_input_helpers_keep_invalid_values_safe() -> None:
    assert external_order_inputs.dict_payload('{"a": 1}') == {"a": 1}
    assert external_order_inputs.dict_payload("not-json") == {}
    assert external_order_inputs.list_dicts([{"a": 1}, "x", None]) == [{"a": 1}]
    assert external_order_inputs.str_or_none(" x ") == "x"
    assert external_order_inputs.positive_int("0", 5) == 5
    assert external_order_inputs.uuid_or_nil("bad") == UUID(
        "00000000-0000-0000-0000-000000000000"
    )


def test_create_external_order_input_rejects_missing_required_fields() -> None:
    with pytest.raises(ValueError, match="requestKey"):
        external_order_inputs.normalize_create_external_order_input(
            {"suppliers": [{"supplierCode": "S-1"}]},
            now=NOW,
            default_quote_ttl_hours=24,
            default_reply_timeout_minutes=30,
            external_payload_has_price=_has_price,
            purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
        )

    with pytest.raises(ValueError, match="供应商列表"):
        external_order_inputs.normalize_create_external_order_input(
            {"requestKey": "REQ-1", "suppliers": []},
            now=NOW,
            default_quote_ttl_hours=24,
            default_reply_timeout_minutes=30,
            external_payload_has_price=_has_price,
            purchase_stage_selected_suppliers=purchase_stage_selected_suppliers,
        )
