from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.handlers import role_queue_summary, trace_projection
from backend.app.platform.tasks.role_queue import RoleQueueTaskItem
from backend.app.platform.tasks.role_queue_registry import RoleQueueLoadContext
from backend.app.routers import procurement_orders, sessions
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
    def __init__(self) -> None:
        self.confirm_payloads: list[dict[str, object]] = []
        self.award_calls: list[tuple[str, dict[str, object], str | None]] = []
        self.detail_keys: list[str] = []

    def procurement_execution_summary(self) -> dict[str, object]:
        return {"pendingCount": 1, "items": [_erp_item()]}

    def list_procurement_execution_items(self, **params: object) -> dict[str, object]:
        self.last_purchase_params = params
        return {"items": [_erp_item()]}

    def confirm_split(self, payload: dict[str, object]) -> dict[str, object]:
        self.confirm_payloads.append(payload)
        return {
            "requestId": payload.get("requestId"),
            "requestNo": "PR20260629171514",
            "groupCount": 1,
            "groups": [{"groupId": 848, "groupNo": "PG20260629009"}],
        }

    def get_split_detail(self, request_id: int) -> dict[str, object]:
        return {
            "requestId": request_id,
            "requestNo": "PR20260629171514",
            "pendingDetails": [
                {"requestDetailId": 1101, "materialName": "椤舵枡閿€"},
                {"requestDetailId": 1102, "materialName": "钣金件"},
            ],
            "groups": [
                {
                    "groupKey": "hardware_standard",
                    "groupName": "五金标准件",
                    "detailIds": [1101, 1102],
                }
            ],
        }

    def list_procurement_supplier_execution_orders(self, **params: object) -> dict[str, object]:
        self.last_supplier_params = params
        return {"items": [_erp_item(supplier_id=920207, actions=["accept_order", "reject_order"])]}

    def get_procurement_supplier_execution_order(self, item_key: str) -> dict[str, object]:
        return {
            "found": True,
            "item": _erp_item(item_key=item_key, supplier_id=920207, actions=["create_delivery"]),
            "orderDetails": [{"materialName": "氮气弹簧", "quantity": 2}],
        }

    def get_procurement_execution_item(self, item_key: str) -> dict[str, object]:
        self.detail_keys.append(item_key)
        if item_key == "group:28":
            return {
                "found": True,
                "item": _erp_group_item(),
                "groupDetails": [{"materialName": "氮气弹簧", "quantity": 12}],
                "dispatches": [
                    {
                        "id": 9001,
                        "sourceType": "split_group",
                        "sourceId": 28,
                        "supplierId": 920207,
                        "supplierName": "青岛科达模具材料配件有限公司",
                        "stage": "quote",
                        "status": "quote_replied",
                        "reply": {
                            "finalConfirmedPrice": 1280,
                            "deliveryDate": "2026-07-01",
                            "linePrices": [{"quotedPrice": 100, "quantity": 12}],
                        },
                    }
                ],
            }
        if item_key == "order:390":
            return {
                "found": True,
                "item": _erp_item(),
                "orderDetails": [{"materialName": "氮气弹簧", "quantity": 12}],
            }
        return {"found": False, "itemKey": item_key}

    def call_agent_procurement_endpoint(
        self,
        path: str,
        payload: dict[str, object],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, object]:
        self.award_calls.append((path, payload, idempotency_key))
        return {
            "actionName": "award_supplier_acceptance",
            "idempotencyKey": idempotency_key,
            "dispatchId": 9101,
            "orderId": 390,
            "updated": ["dispatch.accept_pending"],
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


def test_agent_split_execution_item_stays_pending_split(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(
        fake_client,
        "list_procurement_execution_items",
        lambda **params: {"items": [_erp_split_item()]},
    )
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_procurement_execution_orders("token", pageSize=20)

    assert len(orders) == 1
    order = orders[0]
    assert order["id"] == "request:597"
    assert order["businessStage"] == "split"
    assert order["status"] == "pending_split"
    assert order["payload"]["actions"] == ["confirm_split"]
    assert order["assignments"] == []


def test_agent_inquiry_execution_item_maps_dispatches_to_supplier_assignments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(
        fake_client,
        "list_procurement_execution_items",
        lambda **params: {"items": [_erp_group_item_with_dispatches()]},
    )
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_procurement_execution_orders("token", pageSize=20)

    order = orders[0]
    assert order["id"] == "group:28"
    assert len(order["assignments"]) == 1
    assignment = order["assignments"][0]
    assert assignment["id"] == "dispatch:9001"
    assert assignment["status"] == "quoted"
    assert assignment["supplierId"] == "920207"
    assert assignment["reply"]["finalConfirmedPrice"] == 1280
    assert assignment["reply"]["deliveryDate"] == "2026-07-01"
    assert order["payload"]["candidateSuppliers"][0]["partnerId"] == 920207
    assert order["payload"]["messages"][0]["dispatchId"] == 9001


@pytest.mark.anyio
async def test_agent_split_request_route_confirms_erp_from_agent_surface(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    result = await procurement_orders.publish_split_request_inquiry(
        "597",
        procurement_orders.PublishInquiryBody(
            groups=[
                {
                    "groupKey": "hardware_standard",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛工厂",
                    "details": [
                        {"requestDetailId": 1101},
                        {"requestDetailId": 1102},
                    ],
                }
            ]
        ),
        current_user=None,
        erp_user=SimpleNamespace(token="erp-token", is_buyer_like=True),
    )

    assert fake_client.confirm_payloads == [
        {
            "requestId": 597,
            "assignments": [
                {
                    "requestDetailId": 1101,
                    "targetGroupKey": "hardware_standard",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛工厂",
                },
                {
                    "requestDetailId": 1102,
                    "targetGroupKey": "hardware_standard",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛工厂",
                },
            ],
            "autoRoute": True,
        }
    ]
    assert result["task"]["source"] == "erp_authoritative_split"
    assert result["task"]["requestKey"] == "request:597"
    assert result["erpSplit"]["requestNo"] == "PR20260629171514"
    assert result["splitDetail"]["groups"][0]["groupKey"] == "hardware_standard"


@pytest.mark.anyio
async def test_agent_split_request_replaces_temporary_group_key_with_erp_group_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    await procurement_orders.publish_split_request_inquiry(
        "597",
        procurement_orders.PublishInquiryBody(
            groups=[
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛工厂",
                    "details": [{"requestDetailId": 1101}, {"requestDetailId": 1102}],
                }
            ]
        ),
        current_user=None,
        erp_user=SimpleNamespace(token="erp-token", is_buyer_like=True),
    )

    assert {
        assignment["targetGroupKey"]
        for assignment in fake_client.confirm_payloads[0]["assignments"]
    } == {"hardware_standard"}


def test_agent_supplier_orders_and_detail_are_mapped_from_erp_execution_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_supplier_execution_orders("token", pageSize=3)
    detail = api_context.get_erp_supplier_execution_order("token", "order:390")

    assert orders[0]["id"] == "order:390"
    assert orders[0]["status"] == "pending_acceptance"
    assert orders[0]["payload"]["actions"] == ["accept_order", "reject_order"]
    assert detail is not None
    assert detail["status"] == "accepted"
    assert detail["payload"]["details"] == [{"materialName": "氮气弹簧", "quantity": 2}]

def test_agent_supplier_orders_dedupe_quote_dispatch_after_order_creation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    quote_item = _erp_item(item_key="dispatch:701", supplier_id=920207, actions=["submit_quote"])
    quote_item.update(
        {
            "stage": "inquiry",
            "status": "quote_pending",
            "dispatchId": 701,
            "orderId": None,
            "orderNo": None,
        }
    )
    order_item = _erp_item(
        item_key="order:390",
        supplier_id=920207,
        actions=["accept_order", "reject_order"],
    )
    monkeypatch.setattr(
        fake_client,
        "list_procurement_supplier_execution_orders",
        lambda **params: {"items": [quote_item, order_item]},
    )
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    orders = api_context.list_erp_supplier_execution_orders("token", pageSize=20)

    assert [order["id"] for order in orders] == ["order:390"]
    assert orders[0]["status"] == "pending_acceptance"
    assert orders[0]["payload"]["actions"] == ["accept_order", "reject_order"]


@pytest.mark.anyio
async def test_deleted_local_projection_write_routes_return_410() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.create_supplier(
            procurement_orders.SupplierBody(supplierCode="S01", supplierName="供应商一")
        )
    assert exc_info.value.status_code == 410


@pytest.mark.anyio
async def test_submit_quotes_route_requires_erp_token() -> None:
    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.submit_purchase_order_quotes(
            "group:28",
            procurement_orders.SubmitQuotesBody(),
            current_user=SimpleNamespace(role="buyer"),
            erp_user=None,
        )

    assert exc_info.value.status_code == 401
    assert "ERP" in str(exc_info.value.detail)


@pytest.mark.anyio
async def test_submit_quotes_route_calls_erp_award_action_and_returns_realtime_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    result = await procurement_orders.submit_purchase_order_quotes(
        "group:28",
        procurement_orders.SubmitQuotesBody(
            supplierId=920207,
            deliveryDate="2026-07-01",
            finalConfirmedPrice=1280,
            pricingMode="detail_sum",
            linePrices=[{"quotedPrice": 100, "quantity": 12}],
            createOrder=True,
        ),
        current_user=None,
        erp_user=SimpleNamespace(
            token="erp-token",
            is_buyer_like=True,
            scope_type="buyer",
            user_id="7",
            user_name="buyer",
            role_keys=("purchase_user",),
            partner_id_int=None,
        ),
    )

    assert fake_client.detail_keys == ["group:28", "order:390"]
    assert len(fake_client.award_calls) == 1
    path, payload, idempotency_key = fake_client.award_calls[0]
    assert path == "/api/agent/procurement/actions/award"
    assert payload["groupId"] == 28
    assert payload["supplierId"] == 920207
    assert payload["deliveryDate"] == "2026-07-01"
    assert payload["finalConfirmedPrice"] == 1280.0
    assert payload["pricingMode"] == "detail_sum"
    assert payload["createOrder"] is True
    assert payload["erpContext"] == {
        "scopeType": "buyer",
        "userId": "7",
        "userName": "buyer",
        "roleKeys": ["purchase_user"],
    }
    assert idempotency_key == "agent-submit-quotes|28|920207"
    assert result["id"] == "order:390"
    assert result["payload"]["erpAward"]["orderId"] == 390
    assert result["payload"]["erpExecutionDetail"]["item"]["itemKey"] == "order:390"


@pytest.mark.anyio
async def test_submit_quotes_missing_award_fields_returns_400_without_calling_erp_award(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = _FakeExecutionClient()
    monkeypatch.setattr(api_context, "erp_procurement_execution_client", lambda token: fake_client)

    with pytest.raises(HTTPException) as exc_info:
        await procurement_orders.submit_purchase_order_quotes(
            "group:404",
            procurement_orders.SubmitQuotesBody(deliveryDate=None, finalConfirmedPrice=None),
            current_user=None,
            erp_user=SimpleNamespace(token="erp-token", is_buyer_like=True),
        )

    assert exc_info.value.status_code == 400
    assert "finalConfirmedPrice" in str(exc_info.value.detail)
    assert fake_client.award_calls == []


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


@pytest.mark.anyio
async def test_supplier_resident_session_clears_order_projection_state() -> None:
    class _SessionState:
        def __init__(self) -> None:
            self.patch: dict[str, object] | None = None

        async def patch_state(self, session_id: str, patch: dict[str, object]) -> SimpleNamespace:
            self.patch = patch
            return SimpleNamespace(id=session_id, state=patch)

    snapshot = SimpleNamespace(
        id="session-1",
        state={
            "status": "supplier_resident_active",
            "supplier_orders": [{"id": "dispatch:1"}],
            "messages": [
                {"role": "assistant", "content": "keep"},
                {"role": "assistant", "content": "drop", "supplierOrderId": "dispatch:1"},
            ],
        },
    )
    session_state = _SessionState()

    updated = await sessions._clear_supplier_resident_order_projection(
        session_state=session_state,
        snapshot=snapshot,
        erp_user=SimpleNamespace(partner_id_int=920217, partner_name="供应商A"),
    )

    assert updated.state["supplier_orders"] == []
    assert updated.state["messages"] == [{"role": "assistant", "content": "keep"}]
    assert updated.state["status"] == "supplier_resident_idle"
    assert updated.state["erpPartnerId"] == 920217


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
        "backend/app/modules/procurement/handlers/role_resident_sync.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_events.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_exception.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_reply.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_shipment.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_timeout.py",
        "backend/app/modules/procurement/handlers/supplier_order_api_workflow.py",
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


def _erp_group_item() -> dict[str, object]:
    return {
        "itemKey": "group:28",
        "stage": "inquiry",
        "stageLabel": "询价中",
        "status": "quote_replied",
        "statusLabel": "已报价",
        "requestId": 18,
        "requestNo": "PR20260629001",
        "groupId": 28,
        "groupNo": "PG20260629009",
        "dispatchId": 9001,
        "orderId": None,
        "orderNo": None,
        "supplierId": None,
        "supplierName": None,
        "moldNo": "M250238-P4",
        "itemCount": 12,
        "progress": {
            "orderedQuantity": 0,
            "deliveryQuantity": 0,
            "arrivalConfirmedQuantity": 0,
            "inboundQuantity": 0,
        },
        "deadlineAt": "2026-06-30T12:00:00",
        "updatedAt": "2026-06-29T15:00:00",
        "actions": ["confirm_award"],
        "details": [{"materialName": "氮气弹簧", "quantity": 12}],
    }


def _erp_group_item_with_dispatches() -> dict[str, object]:
    item = _erp_group_item()
    item.update(
        {
            "candidateSuppliers": [{"partnerId": 920207, "partnerName": "supplier-a", "rankNo": 1}],
            "dispatches": [
                {
                    "id": 9001,
                    "sourceType": "split_group",
                    "sourceId": 28,
                    "supplierId": 920207,
                    "supplierCode": "S920207",
                    "supplierName": "supplier-a",
                    "stage": "quote",
                    "status": "quote_replied",
                    "priorityIndex": 1,
                    "reply": {"reply": {"finalConfirmedPrice": 1280, "deliveryDate": "2026-07-01"}},
                    "deadlineAt": "2026-07-02T12:00:00",
                    "repliedAt": "2026-06-29T16:00:00",
                }
            ],
            "messages": [{"dispatchId": 9001, "role": "supplier", "content": "quoted"}],
        }
    )
    return item


def _erp_split_item() -> dict[str, object]:
    return {
        "itemKey": "request:597",
        "stage": "split",
        "stageLabel": "待拆单",
        "status": "approved",
        "statusLabel": "待拆单",
        "requestId": 597,
        "requestNo": "PR20260629171514",
        "groupId": None,
        "groupNo": None,
        "dispatchId": None,
        "orderId": None,
        "orderNo": None,
        "supplierId": None,
        "supplierName": None,
        "moldNo": "M250238-P4",
        "itemCount": 9,
        "progress": {
            "orderedQuantity": 0,
            "deliveryQuantity": 0,
            "arrivalConfirmedQuantity": 0,
            "inboundQuantity": 0,
        },
        "deadlineAt": None,
        "updatedAt": "2026-06-29T17:16:31",
        "actions": ["confirm_split"],
        "details": [{"id": 1, "materialName": "顶料销", "quantity": 3}],
    }
