from __future__ import annotations

import pytest

from backend.app.modules.procurement.adapters import approval_payloads


def test_approval_action_payload_builds_erp_contract() -> None:
    detail = {
        "request": {"requestId": 201},
        "task": {"taskId": "task-201", "sourceMode": "workflow"},
    }
    request_id = approval_payloads.approval_action_request_id({}, detail, {})
    scope = approval_payloads.approval_action_task_scope({}, detail, {})
    idempotency_key = approval_payloads.approval_idempotency_key(
        {},
        profile="purchase_manager_approval",
        request_id=request_id,
        action="approve",
    )
    erp_payload = approval_payloads.approval_erp_payload(
        {"comment": ""},
        request_id=request_id,
        task_id=scope["taskId"],
        source_mode=scope["sourceMode"],
        action="approve",
        idempotency_key=idempotency_key,
    )

    assert request_id == 201
    assert erp_payload == {
        "requestId": 201,
        "taskId": "task-201",
        "sourceMode": "workflow",
        "comment": "同意",
        "idempotencyKey": idempotency_key,
    }


def test_approval_reject_requires_explicit_comment_or_reason() -> None:
    with pytest.raises(ValueError, match="明确原因"):
        approval_payloads.approval_erp_payload(
            {"comment": "", "reason": "  "},
            request_id=201,
            task_id="task-201",
            source_mode="workflow",
            action="reject",
            idempotency_key="idem-1",
        )


def test_approval_reject_uses_reason_as_comment() -> None:
    erp_payload = approval_payloads.approval_erp_payload(
        {"comment": "  ", "reason": "图纸资料不完整"},
        request_id=201,
        task_id="task-201",
        source_mode="workflow",
        action="reject",
        idempotency_key="idem-1",
    )

    assert erp_payload["comment"] == "图纸资料不完整"


def test_approval_success_payload_keeps_submitted_result() -> None:
    success = approval_payloads.approval_success_payload(
        profile="purchase_manager_approval",
        action="approve",
        request_id=201,
        detail={
            "request": {"requestNo": "PR201", "moldNo": "MOLD-201"},
            "items": [{"partNo": "PART-201"}],
        },
        result={"status": "ok"},
        selected={"designOrderId": "DESIGN-201"},
        idempotency_key="idem-1",
        erp_payload={"requestId": 201},
        submitted_at="2026-06-19T10:00:00+00:00",
    )

    assert success["requestNo"] == "PR201"
    assert success["moldNo"] == "MOLD-201"
    assert success["designOrderId"] == "DESIGN-201"
    assert success["payload"] == {"requestId": 201}
    assert success["submittedAt"] == "2026-06-19T10:00:00+00:00"
