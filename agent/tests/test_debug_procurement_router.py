from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from backend.app.routers.debug_procurement import (
    DebugAwardBody,
    DebugQuoteTaskBody,
    build_debug_award_payload,
    build_debug_quote_task_payload,
    run_debug_maintenance_tick,
)


def test_debug_quote_task_payload_defaults_to_quote_stage() -> None:
    payload = build_debug_quote_task_payload(
        DebugQuoteTaskBody(scenario="m250231-p4-hardware", requestKey="debug:test")
    )

    assert payload["requestKey"] == "debug:test"
    assert payload["orderType"] == "quote"
    assert payload["priceStatus"] == "requires_quote"
    assert payload["suppliers"][0]["externalSupplierId"] == 920210
    assert payload["details"][0]["partNo"] == "HW-M250231-001"
    assert "unitPrice" not in payload["details"][0]


def test_debug_quote_task_payload_can_filter_supplier() -> None:
    payload = build_debug_quote_task_payload(
        DebugQuoteTaskBody(
            scenario="m250231-p4-hardware",
            supplierExternalIds=[920212],
        )
    )

    assert len(payload["suppliers"]) == 1
    assert payload["suppliers"][0]["supplierCode"] == "S03.0078"


def test_debug_quote_task_payload_rejects_empty_filtered_suppliers() -> None:
    with pytest.raises(HTTPException) as exc_info:
        build_debug_quote_task_payload(
            DebugQuoteTaskBody(
                scenario="m250231-p4-hardware",
                supplierExternalIds=[999999],
            )
        )

    assert exc_info.value.status_code == 400


def test_debug_award_payload_uses_default_misumi_supplier() -> None:
    payload = build_debug_award_payload(
        order_id="11111111-2222-3333-4444-555555555555",
        body=DebugAwardBody(scenario="m250231-p4-hardware"),
    )

    assert payload["externalOrderId"] == "DEBUG-AWARD-11111111"
    assert payload["replyTimeoutMinutes"] == 30
    assert payload["selectedSuppliers"][0]["externalSupplierId"] == 920210
    assert payload["selectedSuppliers"][0]["supplierCode"] == "S03.0071"


def test_debug_maintenance_tick_delegates_to_maintenance_workflow() -> None:
    class FakeMaintenanceWorkflow:
        async def run_maintenance_tick(self, settings: object) -> dict[str, int]:
            assert settings is not None
            return {"followupCreated": 1, "callbacksSent": 2}

    result = asyncio.run(
        run_debug_maintenance_tick(FakeMaintenanceWorkflow())  # type: ignore[arg-type]
    )

    assert result == {"followupCreated": 1, "callbacksSent": 2}
