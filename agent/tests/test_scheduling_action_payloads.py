from __future__ import annotations

from backend.app.modules.scheduling.adapters import action_payloads


def test_scheduling_action_values_flatten_nested_payloads_and_skip_ui_fields() -> None:
    values = action_payloads.action_values(
        {
            "payload": {"order": "WO-1", "part": "P1"},
            "values": {"operation": "CNC"},
            "selectedValue": "accept",
            "requestId": "REQ-1",
            "supplierId": "SUP-1",
            "empty": "",
        }
    )

    assert values == {
        "order": "WO-1",
        "part": "P1",
        "operation": "CNC",
        "supplierId": "SUP-1",
    }


def test_scheduling_values_with_context_uses_preplan_rows_and_full_part_code() -> None:
    values = action_payloads.values_with_context(
        {
            "order": "WO202606110001",
            "preplanRows": [
                {"order": "WO202606110000", "mold": "M250238", "part": "P4-LB-01"},
                {"order": "WO202606110001", "mold_code": "M250238", "partNo": "P4-UB-07"},
            ],
        },
        context={"lastOrder": "WO-OLD"},
        preplan={"sessionId": "PP-20260611-001"},
    )

    assert values["mold"] == "M250238"
    assert values["part"] == "M250238-P4-UB-07"
    assert values["preplanSessionId"] == "PP-20260611-001"


def test_scheduling_missing_action_scope_accepts_route_adjustment_work_id_alias() -> None:
    assert action_payloads.missing_action_scope(
        "apply_route_adjustment",
        {
            "work_id": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "operation": "热处理",
            "targetResource": "HT-02",
        },
    ) == []


def test_scheduling_idempotency_key_and_request_summary_are_stable() -> None:
    values = {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "action": "run",
        "orders": ["WO-1", "WO-2"],
        "ignored": "not-in-summary",
    }

    key = action_payloads.ensure_idempotency_key("formal_schedule_part", values, "session-1")
    assert key.startswith("scheduling:formal_schedule_part:session-1:")
    assert action_payloads.ensure_idempotency_key("formal_schedule_part", values, "session-1") == key
    assert action_payloads.request_summary(values)["orders"]["count"] == 2
    assert "ignored" not in action_payloads.request_summary(values)


def test_scheduling_write_payload_removes_confirmation_only_fields() -> None:
    values = {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "confirmed": True,
        "idempotencyKey": "idem-1",
        "autoSelectedPart": "M250238-P4-UB-07",
        "selectedValue": "accept",
        "empty": "",
    }
    payload = action_payloads.write_payload(values)

    assert payload == {"order": "WO202606110001", "part": "M250238-P4-UB-07"}
    assert action_payloads.action_skill_payload(values) == {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "idempotencyKey": "idem-1",
    }


def test_scheduling_action_payload_validation_uses_shared_required_groups() -> None:
    payload = action_payloads.normalize_action_payload(
        "apply_route_adjustment",
        {
            "confirmed": True,
            "order": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "operation": "热处理",
            "targetResource": "HT-02",
        },
    )

    assert payload["work_id"] == "WO202606110001"
    assert action_payloads.action_validation_errors("apply_route_adjustment", payload) == []
    assert "work_id" in "|".join(action_payloads.SUPPORTED_ACTIONS["apply_route_adjustment"]["required_groups"][0])
