from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.handlers import role_queue_summary, trace_projection
from backend.app.platform.tasks.role_queue import RoleQueueTaskItem
from backend.app.platform.tasks.role_queue_registry import RoleQueueLoadContext
from backend.app.routers import procurement_orders
from backend.app.workflow.procurement.client_query_context import ProcurementQueryContextClientMixin

AGENT_ROOT = Path(__file__).resolve().parents[1]


class _RecordingClient(ProcurementQueryContextClientMixin):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, object] | None]] = []

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, object] | None = None,
        json: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, object]:
        del json, headers
        self.calls.append((method, path, params))
        return {"items": []}


class _FakeExecutionClient:
    def procurement_execution_summary(self) -> dict[str, object]:
        return {"pendingCount": 1, "items": [_erp_item()]}

    def list_procurement_execution_items(self, **params: object) -> dict[str, object]:
        self.last_purchase_params = params
        return {"items": [_erp_item()]}

    def list_procurement_supplier_execution_orders(self, **params: object) -> dict[str, object]:
        self.last_supplier_params = params
        return {"items": [_erp_item(supplier_id=920207, actions=["accept_order", "reject_order"])]}

    def get_procurement_supplier_execution_order(self, item_key: str) -> dict[str, object]:
        return {
            "found": True,
            "item": _erp_item(item_key=item_key, supplier_id=920207, actions=["create_delivery"]),
            "orderDetails": [{"materialName": "氮气弹簧", "quantity": 2}],
        }


def test_procurement_query_context_client_uses_erp_realtime_endpoints() -> None:
    client = _RecordingClient()

    client.procurement_execution_summary()
    client.list_procurement_execution_items(stage="order", pageNum=2, pageSize=10)
    client.get_procurement_execution_item("order:390")
    client.list_procurement_supplier_execution_orders(stage="followup", pageNum=1)
    client.get_procurement_supplier_execution_order("order:390")

    assert client.calls == [
        ("GET", "/api/ai/procurement/execution/summary", None),
        (
            "GET",
            "/api/ai/procurement/execution/items",
            {"stage": "order", "pageNum": 2, "pageSize": 10},
        ),
        ("GET", "/api/ai/procurement/execution/items/order:390", None),
        (
            "GET",
            "/api/ai/procurement/supplier/orders",
            {"stage": "followup", "pageNum": 1},
        ),
        ("GET", "/api/ai/procurement/supplier/orders/order:390", None),
    ]


def test_agent_purchase_orders_are_mapped_from_erp_execution_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_procurement_execution_orders(
        "token",
        stage="order",
        pageNum=1,
        pageSize=20,
    )

    assert len(orders) == 1
    order = orders[0]
    assert order["id"] == "order:390"
    assert order["requestKey"] == "order:390"
    assert order["payload"]["erpExecutionItem"]["itemKey"] == "order:390"
    assert order["payload"]["progress"]["deliveryQuantity"] == 3
    assert order["assignments"][0]["id"] == "order:390"
    assert fake_client.last_purchase_params["stage"] == "order"


def test_agent_supplier_orders_and_detail_are_mapped_from_erp_execution_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_supplier_execution_orders("token", pageSize=3)
    detail = api_context.get_erp_supplier_execution_order("token", "order:390")

    assert orders[0]["id"] == "order:390"
    assert orders[0]["status"] == "published"
    assert orders[0]["payload"]["actions"] == ["accept_order", "reject_order"]
    assert detail is not None
    assert detail["status"] == "accepted"
    assert detail["payload"]["details"] == [{"materialName": "氮气弹簧", "quantity": 2}]


@pytest.mark.anyio
async def test_deleted_local_projection_write_routes_return_410() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.create_supplier(
            procurement_orders.SupplierBody(supplierCode="S01", supplierName="供应商一")
        )
    assert exc_info.value.status_code == 410

    with pytest.raises(HTTPException) as quote_exc_info:
        await procurement_orders.submit_purchase_order_quotes("order:390")
    assert quote_exc_info.value.status_code == 410


@pytest.mark.anyio
async def test_procurement_role_queue_reads_agent_tasks_not_legacy_resident_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def forbidden_find_role_resident_session(_role_key: str) -> None:
        raise AssertionError("legacy resident procurement state must not be read")

    async def fake_role_queue_items_from_agent_tasks(**kwargs: object) -> list[RoleQueueTaskItem]:
        assert kwargs["role_keys"] == ("purchase_user",)
        assert kwargs["kind_aliases"]["procurement_intake"] == "buyer_procurement_task"
        return [
            RoleQueueTaskItem(
                id="task-1",
                kind="buyer_procurement_task",
                title="ERP 实时待办",
                dedupe_key="task-1",
            )
        ]

    monkeypatch.setattr(
        role_queue_summary,
        "role_queue_items_from_agent_tasks",
        fake_role_queue_items_from_agent_tasks,
    )
    context = RoleQueueLoadContext(
        role_key="purchase_user",
        label="采购人员",
        dependencies={
            "find_role_resident_session": forbidden_find_role_resident_session,
            "agent_tasks": object(),
        },
        current_user=SimpleNamespace(id="u1", role="buyer"),
        erp_user=None,
    )

    items = await role_queue_summary.procurement_role_queue_items(context)

    assert [item.title for item in items] == ["ERP 实时待办"]


def test_trace_projection_no_longer_exposes_buyer_task_projection_events() -> None:
    assert not hasattr(trace_projection, "buyer_task_projected_trace_events")
    assert not hasattr(trace_projection, "record_buyer_task_projected_trace")


def test_legacy_agent_procurement_projection_files_are_deleted() -> None:
    deleted_paths = [
        "backend/app/services/procurement_orders.py",
        "backend/app/services/buyer_procurement_tasks.py",
        "backend/app/modules/procurement/adapters/buyer_task_projection_payloads.py",
        "backend/app/modules/procurement/adapters/supplier_quote_payloads.py",
        "backend/app/modules/procurement/adapters/supplier_task_projection_payloads.py",
        "backend/app/modules/procurement/handlers/buyer_task_projection.py",
        "backend/app/modules/procurement/handlers/external_order_projection.py",
        "backend/app/modules/procurement/handlers/local_order_projection.py",
    ]

    assert [path for path in deleted_paths if (AGENT_ROOT / path).exists()] == []


def _erp_item(
    *,
    item_key: str = "order:390",
    supplier_id: int | None = 920207,
    actions: list[str] | None = None,
) -> dict[str, object]:
    return {
        "itemKey": item_key,
        "stage": "order",
        "stageLabel": "接单确认",
        "status": "pending_supplier",
        "statusLabel": "待接单",
        "requestId": 18,
        "requestNo": "PR20260629001",
        "groupId": 28,
        "groupNo": "PG20260629009",
        "dispatchId": None,
        "orderId": 390,
        "orderNo": "PO20260629001",
        "supplierId": supplier_id,
        "supplierName": "青岛科达模具材料配件有限公司" if supplier_id else None,
        "moldNo": "M250238-P4",
        "itemCount": 12,
        "progress": {
            "orderedQuantity": 12,
            "deliveryQuantity": 3,
            "arrivalConfirmedQuantity": 0,
            "inboundQuantity": 0,
        },
        "deadlineAt": "2026-06-30T12:00:00",
        "updatedAt": "2026-06-29T15:00:00",
        "actions": actions or ["create_delivery"],
        "details": [{"materialName": "氮气弹簧", "quantity": 12}],
    }
