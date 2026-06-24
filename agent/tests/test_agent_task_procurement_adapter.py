from __future__ import annotations

from datetime import datetime, timezone

import pytest

from backend.app.modules.procurement.adapters.task_projection import (
    buyer_procurement_task_to_agent_task,
    normalize_procurement_task_status,
    supplier_order_to_agent_task,
)
from backend.app.platform.tasks.schemas import AgentTaskRead

NOW = datetime(2026, 6, 18, 6, 0, tzinfo=timezone.utc)


def test_buyer_procurement_task_maps_minimum_fields_and_preserves_payload() -> None:
    legacy = {
        "id": "buyer-task-1",
        "status": "pending_split",
        "requestKey": "erp-request:321",
        "externalRequestId": 321,
        "requestNo": "PR202606180001",
        "orderNo": "PO202606180001",
        "assignedBuyerUserId": "buyer-user-1",
        "details": [{"materialName": "钢板", "quantity": 2}],
        "createdAt": "2026-06-18T05:30:00+00:00",
        "updatedAt": "2026-06-18T05:40:00+00:00",
    }

    task = buyer_procurement_task_to_agent_task(legacy, now=NOW)

    assert isinstance(task, AgentTaskRead)
    assert task.id == "buyer-task-1"
    assert task.domain == "procurement"
    assert task.task_type == "procurement_intake"
    assert task.source_system == "erp"
    assert task.source_biz_type == "buyer_procurement_task"
    assert task.source_biz_id == "erp-request:321"
    assert task.role_key == "purchase_user"
    assert task.assignee_user_id == "buyer-user-1"
    assert task.status == "pending"
    assert task.payload == legacy
    assert AgentTaskRead.model_validate(task.model_dump()).id == task.id


@pytest.mark.parametrize(
    ("legacy_status", "expected"),
    [
        ("pending_split", "pending"),
        ("quote_collecting", "waiting_external"),
        ("quote_timeout_pending_backend_decision", "waiting_external"),
        ("route_resolved", "done"),
        ("accepted", "in_progress"),
        ("delivery_created", "in_progress"),
        ("exception_reported", "waiting_external"),
        ("rejected", "rejected"),
        ("expired", "cancelled"),
        ("unknown-from-legacy", "pending"),
        (None, "pending"),
    ],
)
def test_procurement_adapter_normalizes_legacy_statuses(
    legacy_status: str | None,
    expected: str,
) -> None:
    assert normalize_procurement_task_status(legacy_status) == expected


def test_supplier_order_maps_role_partner_and_payload() -> None:
    legacy = {
        "id": "assignment-1",
        "status": "published",
        "supplierId": "local-supplier-uuid",
        "supplierAuthUserId": "auth-user-1",
        "priorityIndex": 3,
        "payload": {
            "requestKey": "erp-purchase-order:8801:purchase",
            "orderNo": "PO202606180002",
            "supplier": {
                "supplierId": "local-supplier-uuid",
                "externalSupplierId": 920208,
                "supplierName": "供应商A",
            },
            "details": [{"line": 1}],
        },
        "order": {
            "requestNo": "PR202606180002",
            "orderNo": "PO202606180002",
        },
        "createdAt": "2026-06-18T05:00:00Z",
    }

    task = supplier_order_to_agent_task(legacy, now=NOW)

    assert task.id == "assignment-1"
    assert task.domain == "procurement"
    assert task.task_type == "supplier_order_response"
    assert task.source_system == "erp"
    assert task.source_biz_type == "procurement_order_supplier"
    assert task.source_biz_id == "erp-purchase-order:8801:purchase"
    assert task.role_key == "supplier"
    assert task.assignee_user_id == "auth-user-1"
    assert task.assignee_partner_id == "920208"
    assert task.status == "pending"
    assert task.priority == 3
    assert task.summary == "待供应商接单"
    assert task.payload["payload"] == legacy["payload"]
    assert task.payload["lifecycle"]["stage"] == "acceptance_pending"


def test_supplier_order_projects_quote_timeout_lifecycle() -> None:
    task = supplier_order_to_agent_task(
        {
            "id": "assignment-timeout",
            "status": "supplier_timeout_pending_backend_decision",
            "payload": {
                "requestKey": "erp-purchase-order:8802:purchase",
                "orderNo": "PO202606180003",
                "requiresPrice": True,
                "closedReason": "supplier_reply_timeout",
            },
        },
        now=NOW,
    )

    assert task.status == "waiting_external"
    assert task.summary == "供应商超时，待后端决策"
    assert task.payload["lifecycle"]["stage"] == "quote_timeout"
    assert task.payload["lifecycle"]["actionKind"] == "handle_timeout"


def test_supplier_order_acceptance_keeps_shipment_action_active() -> None:
    task = supplier_order_to_agent_task(
        {
            "id": "assignment-accepted",
            "status": "accepted",
            "payload": {
                "requestKey": "erp-purchase-order:8806:purchase",
                "orderNo": "PO202606180006",
            },
        },
        now=NOW,
    )

    assert task.status == "in_progress"
    assert task.summary == "已接单，待发货"
    assert task.payload["lifecycle"]["stage"] == "accepted"
    assert task.payload["lifecycle"]["actionKind"] == "record_shipment"


def test_supplier_order_projects_exception_and_shipment_lifecycle() -> None:
    exception_task = supplier_order_to_agent_task(
        {
            "id": "assignment-exception",
            "status": "exception_reported",
            "payload": {
                "requestKey": "erp-purchase-order:8803:purchase",
                "orderNo": "PO202606180004",
                "latestException": {"reason": "delivery_delay"},
            },
        },
        now=NOW,
    )
    shipment_task = supplier_order_to_agent_task(
        {
            "id": "assignment-shipping",
            "status": "delivery_created",
            "payload": {
                "requestKey": "erp-purchase-order:8804:purchase",
                "orderNo": "PO202606180005",
                "shipments": [{"trackingNo": "SF123"}],
            },
        },
        now=NOW,
    )

    assert exception_task.status == "waiting_external"
    assert exception_task.title == "供应商异常：PO202606180004"
    assert exception_task.payload["lifecycle"]["stage"] == "exception"
    assert exception_task.payload["lifecycle"]["latestException"] == {"reason": "delivery_delay"}
    assert shipment_task.status == "done"
    assert shipment_task.title == "供应商发货：PO202606180005"
    assert shipment_task.payload["lifecycle"]["stage"] == "shipping"
    assert shipment_task.payload["lifecycle"]["shipmentCount"] == 1


def test_procurement_adapter_tolerates_missing_fields() -> None:
    buyer_task = buyer_procurement_task_to_agent_task({}, now=NOW)
    supplier_task = supplier_order_to_agent_task({"payload": {"supplier": {}}}, now=NOW)

    assert buyer_task.id.startswith("legacy-procurement-buyer:")
    assert buyer_task.source_biz_id is None
    assert buyer_task.status == "pending"
    assert buyer_task.payload == {}
    assert buyer_task.created_at == NOW
    assert supplier_task.id.startswith("legacy-procurement-supplier:")
    assert supplier_task.assignee_partner_id is None
    assert supplier_task.status == "pending"
