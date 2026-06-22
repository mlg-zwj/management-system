from __future__ import annotations

import pytest

from backend.app.modules.procurement.handlers.supplier_arrival_workflow import (
    WORKFLOW_KEY,
    ensure_supplier_shipment_arrival_workflow,
    supplier_shipment_arrival_workflow_create,
    supplier_shipment_source_id,
)


def test_supplier_shipment_arrival_workflow_targets_warehouse_confirm_step() -> None:
    body = supplier_shipment_arrival_workflow_create(
        order=_order(),
        shipment=_shipment(),
        source_biz_id="assignment-1:DN-001",
        supplier_partner_id=8801,
    )

    assert body.workflow_key == WORKFLOW_KEY
    assert body.domain == "procurement"
    assert body.source_system == "erp_supplier_delivery"
    assert body.source_biz_type == "supplier_shipment"
    assert body.source_biz_id == "assignment-1:DN-001"
    assert body.status == "waiting_external"
    assert body.current_step_key == "warehouse_arrival_confirm"
    assert body.owner_role_key == "supplier"
    assert body.owner_partner_id == "8801"
    assert body.payload["orderNo"] == "PO-20260620-001"
    assert body.payload["shipment"]["deliveryNo"] == "DN-001"
    assert len(body.steps) == 1
    step = body.steps[0]
    assert step.step_key == "warehouse_arrival_confirm"
    assert step.step_type == "task"
    assert step.role_key == "warehouse_user"
    assert step.status == "waiting_external"
    assert step.input_payload["shipment"]["deliveryNo"] == "DN-001"


@pytest.mark.anyio
async def test_supplier_shipment_arrival_workflow_is_idempotent_by_source() -> None:
    workflows = _FakeWorkflowService(existing=[])

    await ensure_supplier_shipment_arrival_workflow(
        workflows=workflows,
        order=_order(),
        shipment=_shipment(),
        supplier_partner_id=8801,
    )

    assert workflows.created
    created = workflows.created[0]
    assert created.source_biz_id == supplier_shipment_source_id(_order(), _shipment())
    assert workflows.list_filters["workflow_key"] == WORKFLOW_KEY
    assert workflows.list_filters["source_biz_type"] == "supplier_shipment"

    duplicate = _FakeWorkflowService(existing=[object()])
    await ensure_supplier_shipment_arrival_workflow(
        workflows=duplicate,
        order=_order(),
        shipment=_shipment(),
        supplier_partner_id=8801,
    )
    assert duplicate.created == []


def _order() -> dict[str, object]:
    return {
        "id": "assignment-1",
        "purchaseOrderId": "purchase-1",
        "supplierCode": "S001",
        "supplierName": "供应商A",
        "payload": {},
        "order": {"orderNo": "PO-20260620-001"},
    }


def _shipment() -> dict[str, object]:
    return {
        "payload": {
            "deliveryNo": "DN-001",
            "detailList": [{"purchaseDetailId": 1, "deliveryQty": 3}],
        },
        "erpResult": {"code": 200},
    }


class _FakeWorkflowService:
    def __init__(self, *, existing: list[object]) -> None:
        self.existing = existing
        self.created = []
        self.list_filters = {}

    async def list_workflows(self, **kwargs):  # noqa: ANN001, ANN201
        self.list_filters = kwargs
        return self.existing

    async def create_workflow(self, body, **kwargs):  # noqa: ANN001, ANN201
        self.created.append(body)
        return body
