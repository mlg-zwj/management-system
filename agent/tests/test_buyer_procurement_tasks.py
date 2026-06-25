from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest

from backend.app.config.settings import Settings
from backend.app.db.models.user import User
from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters.buyer_quote_notifications import (
    buyer_quote_notifications_from_order,
    is_actionable_buyer_quote_notification,
)
from backend.app.modules.procurement.adapters.buyer_split_payloads import (
    _receive_sites_by_erp_group_key,
    _suppliers_for_inquiry_group,
)
from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
)
from backend.app.services.buyer_procurement_tasks import (
    BuyerProcurementTaskService,
)
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiError


class _FakeSessionState:
    def __init__(self) -> None:
        self.owner = User(
            id=uuid4(),
            email="role-resident-purchase-user@test.local",
            hashed_password="test",
            is_active=True,
        )
        self.role_identity_requests: list[str] = []
        self.dev_user = User(
            id=uuid4(),
            email="dev@test.local",
            hashed_password="test",
            is_active=True,
        )
        self.snapshot = SessionSnapshot(
            id=uuid4(),
            user_id=self.owner.id,
            title="采购员常驻会话",
            state={
                "status": "purchase_user_resident_idle",
                "sessionKind": "purchase_user_resident",
                "roleResidentKey": "purchase_user",
                "buyer_procurement_tasks": [],
                "messages": [],
            },
        )

    async def ensure_role_resident_identity(self, role_key: str) -> User:
        self.role_identity_requests.append(role_key)
        return self.owner

    async def ensure_buyer_resident_session(self, *, user_id: Any) -> SessionSnapshot:
        assert user_id == self.owner.id
        return self.snapshot

    async def find_role_resident_session(self, role_key: str) -> SessionSnapshot | None:
        return self.snapshot if role_key == "purchase_user" else None

    async def ensure_dev_user(self) -> User:
        return self.dev_user

    async def get_session(self, _session_id: Any) -> SessionSnapshot:
        return self.snapshot

    async def patch_state(self, _session_id: Any, patch: dict[str, Any]) -> SessionSnapshot:
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )
        return self.snapshot


class _FakeEventStore:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> None:
        self.events.append(event)


class _FakeProcurementOrders:
    def __init__(self) -> None:
        self.payloads: list[dict[str, Any]] = []
        self.closed: list[dict[str, Any]] = []

    async def create_external_procurement_order(self, _payload: dict[str, Any]) -> dict[str, Any]:
        self.payloads.append(_payload)
        return {
            "order": {
                "id": str(uuid4()),
                "orderNo": _payload.get("orderNo"),
                "businessStage": "purchase" if _payload.get("orderType") == "purchase" else "quote",
                "payload": {"requiresPrice": _payload.get("orderType") != "purchase"},
            },
            "assignments": [
                {
                    "id": str(uuid4()),
                    "supplierName": supplier.get("supplierName"),
                    "payload": {"dispatchId": supplier.get("dispatchId")},
                }
                for supplier in _payload.get("suppliers", [])
            ],
        }

    async def close_purchase_orders_by_keys(
        self,
        keys: set[str],
        **kwargs: Any,
    ) -> int:
        self.closed.append({"keys": keys, **kwargs})
        return 1


class _FakeAgentTasks:
    def __init__(self) -> None:
        self.upserts: list[Any] = []
        self.deleted: list[dict[str, Any]] = []

    async def upsert_task_by_source(self, body: Any) -> Any:
        self.upserts.append(body)
        return body

    async def list_tasks(self, **_kwargs: Any) -> list[Any]:
        return []

    async def delete_tasks_by_business_keys(self, **kwargs: Any) -> int:
        self.deleted.append(kwargs)
        return 1


class _FakeErpClient:
    def __init__(self) -> None:
        self.split_detail_request_id: int | None = None
        self.confirm_payload: dict[str, Any] | None = None
        self.confirm_decision_calls: list[tuple[int, dict[str, Any]]] = []
        self.create_order_calls: list[int] = []
        self.preview_calls: list[tuple[int, list[int] | None]] = []
        self.agent_calls: list[dict[str, Any]] = []
        self.create_order_result: dict[str, Any] | None = None
        self.get_order_calls: list[int] = []
        self.decision_detail: dict[str, Any] = {
            "groupId": 501,
            "groupNo": "PG20260610001",
            "supplierId": 9001,
            "supplierName": "青岛韩跃金属制品有限公司",
            "deliveryDate": "2026-06-13T10:00:00",
            "pricingMode": "weight_based",
            "suggestedPrice": 17216.11,
            "finalConfirmedPrice": 17216.11,
            "candidates": [
                {
                    "partnerId": 9001,
                    "partnerName": "青岛韩跃金属制品有限公司",
                    "rankNo": 1,
                }
            ],
        }
        self.route_preview: dict[str, Any] = {
            "groupId": 501,
            "groupNo": "PG20260610001",
            "routeStatus": "inquiry_required",
            "priceStatus": "unpriced",
            "routeReason": "候选供应商没有可用价格，需要先发起询价",
            "shouldDispatchQuote": True,
            "candidateSuppliers": [
                {
                    "supplierId": 101,
                    "supplierCode": "S01",
                    "supplierName": "供应商一",
                    "priceStatus": "unpriced",
                }
            ],
        }

    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        self.split_detail_request_id = request_id
        return {
            "requestId": request_id,
            "requestNo": "PR-2",
            "suppliers": [
                {
                    "externalSupplierId": 920207,
                    "supplierCode": "ERP-920207",
                    "supplierName": "青岛韩跃金属制品有限公司",
                    "dispatchId": 701,
                }
            ],
            "pendingDetails": [
                {
                    "requestDetailId": 11,
                    "requestId": request_id,
                    "requestNo": "PR-2",
                    "materialName": "零件A",
                    "specification": "10x20",
                    "quantity": 1,
                }
            ],
            "groups": [
                {
                    "groupKey": "pc:steel_plate:steel_plate:M-1:company_warehouse",
                    "detailIds": [11],
                    "categoryName": "钢料",
                }
            ],
        }

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.confirm_payload = payload
        return {
            "requestId": payload["requestId"],
            "groupCount": 1,
            "groups": [{"groupId": 501, "groupNo": "PG20260610001"}],
        }

    def preview_decision_route(
        self,
        group_id: int,
        supplier_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        self.preview_calls.append((group_id, supplier_ids))
        return {**self.route_preview, "groupId": group_id}

    def get_decision(self, group_id: int, supplier_id: int | None = None) -> dict[str, Any]:
        return {**self.decision_detail, "groupId": group_id}

    def confirm_decision(self, group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        self.confirm_decision_calls.append((group_id, payload))
        return {
            "groupId": group_id,
            "groupStatus": "decision_confirmed",
            "supplierId": payload.get("supplierId"),
        }

    def create_order(self, group_id: int) -> dict[str, Any]:
        self.create_order_calls.append(group_id)
        if self.create_order_result is not None:
            return self.create_order_result
        return {
            "orderCount": 1,
            "orders": [{"orderId": 8801, "orderNo": "PO202606100001"}],
        }

    def get_order(self, order_id: int) -> dict[str, Any]:
        self.get_order_calls.append(order_id)
        return {
            "id": order_id,
            "orderNo": "PO202606100001",
            "partnerId": 9001,
            "partnerName": "青岛韩跃金属制品有限公司",
        }

    def call_agent_procurement_endpoint(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        self.agent_calls.append(
            {"path": path, "payload": payload, "idempotency_key": idempotency_key}
        )
        if path.endswith("/dispatch-quote"):
            return {
                "actionName": "dispatch_quote",
                "dispatchIds": [701],
                "updated": ["dispatch.quote_pending"],
            }
        return {
            "actionName": "award_supplier_acceptance",
            "dispatchId": 701,
            "orderId": 8801,
            "order": {"orders": [{"orderId": 8801, "orderNo": "PO202606100001"}]},
            "updated": ["dispatch.accept_pending"],
        }


class _AlreadySplitErpClient(_FakeErpClient):
    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        self.split_detail_request_id = request_id
        raise ProcurementApiError(
            "GET",
            f"/purchase/workbench/split/{request_id}",
            200,
            "当前申请没有可拆单明细",
        )

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("already split requests should not submit split again")

    def list_decisions(self) -> dict[str, Any]:
        return {
            "data": [
                {
                    "groupId": 601,
                    "groupNo": "PG20260612001",
                    "requestId": 202,
                    "requestNo": "PR-4",
                    "bizType": "steel_plate",
                    "categoryName": "钢料",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                }
            ]
        }

    def get_decision(self, group_id: int) -> dict[str, Any]:
        assert group_id == 601
        return {
            "groupId": 601,
            "groupNo": "PG20260612001",
            "requestId": 202,
            "requestNo": "PR-4",
            "categoryName": "钢料",
            "details": [],
        }


class _AlreadySplitValueErrorErpClient(_AlreadySplitErpClient):
    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        self.split_detail_request_id = request_id
        raise ValueError("当前申请没有可拆单明细")


class _StaleOrderedErpClient(_FakeErpClient):
    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        self.split_detail_request_id = request_id
        raise ProcurementApiError(
            "GET",
            f"/purchase/workbench/split/{request_id}",
            200,
            "当前申请没有可拆单明细",
        )

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("stale tasks should not submit split again")

    def list_decisions(self) -> dict[str, Any]:
        return {
            "data": [
                {
                    "groupId": 701,
                    "groupNo": "PG20260612001",
                    "requestId": 321,
                    "requestNo": "PR20260612160955",
                    "moldNo": "M250238-P4",
                    "categoryName": "模架",
                    "bizType": "steel_plate",
                    "groupStatus": "ordered",
                    "orderNo": "PO20260612001",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                },
                {
                    "groupId": 702,
                    "groupNo": "PG20260612002",
                    "requestId": 321,
                    "requestNo": "PR20260612160955",
                    "moldNo": "M250238-P4",
                    "categoryName": "零件",
                    "bizType": "steel_plate",
                    "groupStatus": "ordered",
                    "orderNo": "PO20260612002",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                },
            ]
        }

    def get_decision(self, group_id: int) -> dict[str, Any]:
        return {
            "groupId": group_id,
            "requestId": 321,
            "details": [],
        }

    def preview_decision_route(
        self,
        group_id: int,
        supplier_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        raise AssertionError("ordered groups should not preview decision routes")


class _DeletedPurchaseRequestErpClient(_FakeErpClient):
    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        self.split_detail_request_id = request_id
        raise ProcurementApiError(
            "GET",
            f"/purchase/workbench/split/{request_id}",
            404,
            "采购申请不存在或已删除",
        )

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("deleted requests should not submit split")


class _PreviewFailureErpClient(_FakeErpClient):
    def preview_decision_route(
        self,
        group_id: int,
        supplier_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        self.preview_calls.append((group_id, supplier_ids))
        raise ProcurementApiError(
            "GET",
            f"/purchase/decision/{group_id}/route-preview",
            500,
            "ERP 路由预览失败",
        )


class _MissingGroupIdErpClient(_FakeErpClient):
    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.confirm_payload = payload
        return {
            "requestId": payload["requestId"],
            "groupCount": 1,
            "groups": [{"groupNo": "PG-MISSING-ID"}],
        }


class _FakeScalarResult:
    def all(self) -> list[Any]:
        return []


class _FakeExecuteResult:
    def scalars(self) -> _FakeScalarResult:
        return _FakeScalarResult()


class _FakeAuthSession:
    async def __aenter__(self) -> _FakeAuthSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, _stmt: object) -> _FakeExecuteResult:
        return _FakeExecuteResult()


def _service(
    session_state: _FakeSessionState,
    event_store: _FakeEventStore,
    *,
    procurement_orders: _FakeProcurementOrders | None = None,
    agent_tasks: _FakeAgentTasks | None = None,
    erp_client: _FakeErpClient | None = None,
) -> BuyerProcurementTaskWorkflow:
    procurement_orders = procurement_orders or _FakeProcurementOrders()
    erp_client = erp_client or _FakeErpClient()
    return BuyerProcurementTaskWorkflow(
        session_factory=lambda: None,  # type: ignore[arg-type]
        auth_session_factory=lambda: _FakeAuthSession(),  # type: ignore[arg-type]
        session_state=session_state,  # type: ignore[arg-type]
        event_store=event_store,  # type: ignore[arg-type]
        create_procurement_order=procurement_orders.create_external_procurement_order,
        agent_tasks=agent_tasks,  # type: ignore[arg-type]
        close_purchase_orders_by_keys=procurement_orders.close_purchase_orders_by_keys,
        erp_client_factory=lambda _base_url, _token, _timeout: erp_client,
    )


def test_legacy_buyer_procurement_task_service_is_workflow_facade() -> None:
    assert issubclass(BuyerProcurementTaskService, BuyerProcurementTaskWorkflow)


def test_normalize_lzm_purchase_approval_payload_to_buyer_task_contract() -> None:
    payload = _normalize_intake_payload(
        {
            "approvalResult": {
                "requestId": 348,
                "businessNo": "PR20260609001",
                "items": [{"materialName": "导柱", "quantity": 4}],
                "supplierList": [{"supplierCode": "S01", "supplierName": "供应商一"}],
            },
            "payload": {
                "splitGroups": [
                    {
                        "id": "steel",
                        "name": "钢料分组",
                        "detailIndexes": [0],
                    }
                ]
            },
        }
    )

    assert payload["requestKey"] == "348"
    assert payload["orderNo"] == "PR20260609001"
    assert payload["details"] == [{"materialName": "导柱", "quantity": 4}]
    assert payload["suppliers"][0]["supplierCode"] == "S01"
    assert payload["splitGroups"][0]["groupKey"] == "steel"


def test_receive_sites_are_bound_to_fixed_split_groups() -> None:
    sites = _receive_sites_by_erp_group_key(
        [
            {"groupKey": "erp-steel", "categoryName": "钢料"},
            {"groupKey": "erp-hardware", "categoryName": "五金"},
        ],
        [
            {
                "groupKey": "local-steel",
                "receiveSiteId": 1,
                "receiveSiteName": "青岛",
                "receiveSiteType": "factory",
                "receiveAddressSnapshot": "青岛",
            },
            {
                "groupKey": "erp-hardware",
                "receiveSiteId": 2,
                "receiveSiteName": "江苏",
                "receiveSiteType": "factory",
                "receiveAddressSnapshot": "江苏",
            },
        ],
    )

    assert sites["erp-steel"]["receiveSiteName"] == "青岛"
    assert sites["erp-hardware"]["receiveSiteName"] == "江苏"


def test_multi_split_group_does_not_reuse_global_supplier_candidates() -> None:
    task = {
        "candidateSuppliers": [
            {"externalSupplierId": 101, "supplierName": "供应商A"},
            {"externalSupplierId": 202, "supplierName": "供应商B"},
        ]
    }

    assert (
        _suppliers_for_inquiry_group(
            task=task,
            erp_group={"groupKey": "erp-steel"},
            requested_group={},
            allow_task_fallback=False,
        )
        == []
    )
    assert (
        _suppliers_for_inquiry_group(
            task=task,
            erp_group={"groupKey": "erp-steel"},
            requested_group={
                "suppliers": [{"externalSupplierId": 303, "supplierName": "前端供应商"}]
            },
            allow_task_fallback=True,
        )
        == []
    )
    assert [
        supplier["externalSupplierId"]
        for supplier in _suppliers_for_inquiry_group(
            task=task,
            erp_group={
                "groupKey": "erp-steel",
                "suppliers": [{"externalSupplierId": 101, "supplierName": "ERP供应商"}],
            },
            requested_group={},
            allow_task_fallback=True,
        )
    ] == [101]


@pytest.mark.anyio
async def test_sync_delete_removes_cancelled_purchase_request_from_resident_and_agent_tasks() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    agent_tasks = _FakeAgentTasks()
    procurement_orders = _FakeProcurementOrders()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        agent_tasks=agent_tasks,
    )
    stale_task = {
        "id": "task-stale",
        "requestKey": "purchase-approval:460",
        "externalRequestId": "460",
        "requestNo": "PR20260623001",
        "status": "pending_split",
    }
    kept_task = {
        "id": "task-kept",
        "requestKey": "purchase-approval:999",
        "externalRequestId": "999",
        "requestNo": "PR-KEEP",
        "status": "pending_split",
    }
    session_state.snapshot = SessionSnapshot(
        id=session_state.snapshot.id,
        user_id=session_state.snapshot.user_id,
        title=session_state.snapshot.title,
        state={
            **session_state.snapshot.state,
            "buyer_procurement_tasks": [stale_task, kept_task],
            "buyer_procurement_task_history": [stale_task, kept_task],
        },
    )

    result = await service.sync_delete_from_external_payload(
        {
            "requestId": 460,
            "requestNo": "PR20260623001",
            "status": "cancelled",
        }
    )

    assert result["deleted"] is True
    assert result["residentRemoved"] == 2
    assert session_state.snapshot.state["buyer_procurement_tasks"] == [kept_task]
    assert session_state.snapshot.state["buyer_procurement_task_history"] == [kept_task]
    assert agent_tasks.deleted[0]["domain"] == "procurement"
    assert "purchase-approval:460" in agent_tasks.deleted[0]["keys"]
    assert agent_tasks.deleted[0].get("source_biz_type") is None
    assert procurement_orders.closed[0]["status"] == "cancelled"
    assert procurement_orders.closed[0]["reason"] == "erp_request_cancelled"
    assert "pr20260623001" in procurement_orders.closed[0]["keys"]


@pytest.mark.anyio
async def test_sync_delete_matches_legacy_purchase_approval_key_from_external_request_id() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    agent_tasks = _FakeAgentTasks()
    service = _service(session_state, event_store, agent_tasks=agent_tasks)
    stale_task = {
        "id": "task-stale",
        "requestKey": "purchase-approval:460",
        "status": "pending_split",
    }
    session_state.snapshot = SessionSnapshot(
        id=session_state.snapshot.id,
        user_id=session_state.snapshot.user_id,
        title=session_state.snapshot.title,
        state={
            **session_state.snapshot.state,
            "buyer_procurement_tasks": [stale_task],
            "buyer_procurement_task_history": [stale_task],
        },
    )

    result = await service.sync_delete_from_external_payload(
        {
            "externalRequestId": "460",
            "status": "not_found",
        }
    )

    assert result["deleted"] is True
    assert session_state.snapshot.state["buyer_procurement_tasks"] == []
    assert session_state.snapshot.state["buyer_procurement_task_history"] == []
    assert "purchase-approval:460" in agent_tasks.deleted[0]["keys"]


def test_cancelled_agent_purchase_order_no_longer_creates_buyer_quote_todo() -> None:
    notifications = buyer_quote_notifications_from_order(
        {
            "id": "po-local-1",
            "status": "cancelled",
            "businessStage": "quote",
            "orderNo": "PG20260624001",
            "requestNo": "PR20260624083330",
            "payload": {
                "quoteResults": [{"orderSupplierId": "supplier-1", "supplierName": "供应商A"}],
                "details": [{"materialName": "下垫脚"}],
            },
            "assignments": [{"id": "supplier-1", "supplierName": "供应商A"}],
        }
    )

    assert len(notifications) == 1
    assert is_actionable_buyer_quote_notification(notifications[0]) is False


@pytest.mark.anyio
async def test_create_from_external_payload_preserves_erp_split_groups() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    service = _service(session_state, event_store)
    settings = Settings(ENV="dev")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-ERP-SPLIT",
            "splitDetail": {
                "requestId": 313,
                "requestNo": "PR20260611192011",
                "pendingDetails": [
                    {"requestDetailId": 11, "materialName": "下垫脚", "quantity": 1},
                    {"requestDetailId": 12, "materialName": "下模板", "quantity": 1},
                    {"requestDetailId": 13, "materialName": "导柱", "quantity": 1},
                ],
                "groups": [
                    {
                        "groupKey": "mold-base:M250217-P4",
                        "categoryName": "模架",
                        "detailIds": [11, 12],
                        "detailCount": 2,
                    },
                    {
                        "groupKey": "parts:M250217-P4",
                        "categoryName": "零件",
                        "detailIds": [13],
                        "detailCount": 1,
                    },
                ],
            },
        },
        settings=settings,
    )

    task = created["task"]
    assert task["requestNo"] == "PR20260611192011"
    assert len(task["details"]) == 3
    assert [group["groupName"] for group in task["splitGroups"]] == ["模架", "零件"]
    assert task["splitGroups"][0]["detailIndexes"] == [0, 1]
    assert task["splitGroups"][0]["details"] == task["details"][:2]
    assert task["splitGroups"][1]["detailIndexes"] == [2]


@pytest.mark.anyio
async def test_refresh_split_detail_repairs_existing_default_group_task() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    erp_client = _FakeErpClient()

    def get_split_detail(request_id: int) -> dict[str, Any]:
        return {
            "requestId": request_id,
            "requestNo": "PR20260611192011",
            "pendingDetails": [
                {"requestDetailId": 11, "materialName": "下垫脚", "quantity": 1},
                {"requestDetailId": 12, "materialName": "下模板", "quantity": 1},
            ],
            "groups": [
                {"groupKey": "mold-base", "categoryName": "模架", "detailIds": [11]},
                {"groupKey": "parts", "categoryName": "零件", "detailIds": [12]},
            ],
        }

    erp_client.get_split_detail = get_split_detail  # type: ignore[method-assign]
    service = _service(session_state, event_store, erp_client=erp_client)
    session_state.snapshot.state["buyer_procurement_tasks"] = [
        {
            "id": "task-old-default",
            "status": "pending_split",
            "requestKey": "purchase-approval:313",
            "externalRequestId": "313",
            "requestNo": "PR20260611192011",
            "details": [{"requestDetailId": 11}, {"requestDetailId": 12}],
            "splitGroups": [
                {
                    "groupKey": "group-1",
                    "groupName": "默认拆单分组",
                    "detailIndexes": [0, 1],
                }
            ],
        }
    ]

    refreshed = await service.refresh_split_detail(
        task_id="task-old-default",
        erp_token="erp-token",
        settings=Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test"),
    )

    assert refreshed is not None
    task = refreshed["task"]
    assert [group["groupName"] for group in task["splitGroups"]] == ["模架", "零件"]
    assert task["splitGroups"][0]["categoryName"] == "模架"
    assert task["splitGroups"][0]["category_name"] == "模架"
    assert task["splitGroups"][0]["detailIndexes"] == [0]
    assert task["splitGroups"][1]["detailIndexes"] == [1]
    assert (
        session_state.snapshot.state["buyer_procurement_tasks"][0]["splitGroups"]
        == task["splitGroups"]
    )


@pytest.mark.anyio
async def test_create_from_external_payload_is_idempotent_by_request_key() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    agent_tasks = _FakeAgentTasks()
    service = _service(session_state, event_store, agent_tasks=agent_tasks)
    settings = Settings(ENV="dev")
    payload = {
        "requestKey": "purchase-approved:PR-1",
        "requestNo": "PR-1",
        "details": [{"materialName": "零件A", "quantity": 1}],
        "suppliers": [{"supplierCode": "S01", "supplierName": "供应商一"}],
    }

    first = await service.create_from_external_payload(payload, settings=settings)
    second = await service.create_from_external_payload(
        {**payload, "details": [{"materialName": "零件A", "quantity": 2}]},
        settings=settings,
    )

    tasks = session_state.snapshot.state["buyer_procurement_tasks"]
    messages = session_state.snapshot.state["messages"]
    assert first["task"]["id"] == second["task"]["id"]
    assert len(tasks) == 1
    assert tasks[0]["details"][0]["quantity"] == 2
    assert messages == []
    assert session_state.role_identity_requests == ["purchase_user", "purchase_user"]
    assert [event.type for event in event_store.events] == [
        "workflow.buyer.procurement_intake_received",
        "workflow.buyer.procurement_task_updated",
    ]
    assert len(agent_tasks.upserts) == 2
    assert agent_tasks.upserts[0].domain == "procurement"
    assert agent_tasks.upserts[0].task_type == "procurement_intake"
    assert agent_tasks.upserts[0].role_key == "purchase_user"
    assert agent_tasks.upserts[0].source_biz_id == "purchase-approved:PR-1"
    assert agent_tasks.upserts[1].source_biz_id == "purchase-approved:PR-1"
    assert agent_tasks.upserts[1].payload["details"][0]["quantity"] == 2


@pytest.mark.anyio
async def test_request_id_only_pending_split_task_stays_visible_for_buyer() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    service = _service(session_state, event_store)
    settings = Settings(ENV="dev")

    created = await service.create_from_external_payload(
        {
            "requestId": 348,
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    tasks = session_state.snapshot.state["buyer_procurement_tasks"]
    assert created["task"]["externalRequestId"] == "348"
    assert session_state.snapshot.state["status"] == "purchase_user_resident_active"
    assert len(tasks) == 1
    assert tasks[0]["id"] == created["task"]["id"]


@pytest.mark.anyio
async def test_publish_inquiry_removes_task_from_active_workbench() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    agent_tasks = _FakeAgentTasks()
    erp_client = _FakeErpClient()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        agent_tasks=agent_tasks,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-2",
            "requestId": 200,
            "requestNo": "PR-2",
            "details": [{"materialName": "零件A", "quantity": 1}],
            "suppliers": [{"supplierCode": "S01", "supplierName": "供应商一"}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "details": [
                        {
                            "requestDetailId": 21,
                            "materialName": "零件B",
                            "specification": "20x30",
                            "quantity": 1,
                        }
                    ],
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.split_detail_request_id == 200
    assert erp_client.confirm_payload == {
        "requestId": 200,
        "assignments": [
            {
                "requestDetailId": 11,
                "targetGroupKey": "pc:steel_plate:steel_plate:M-1:company_warehouse",
                "receiveSiteId": 1,
                "receiveSiteName": "青岛",
                "receiveSiteType": "factory",
                "receiveAddressSnapshot": "青岛",
            }
        ],
        "autoRoute": False,
    }
    assert len(procurement_orders.payloads) == 1
    assert procurement_orders.payloads[0]["orderType"] == "quote"
    assert procurement_orders.payloads[0]["suppliers"][0]["dispatchId"] == 701
    assert result["orders"][0]["businessStage"] == "quote"
    assert result["assignments"][0]["payload"]["dispatchId"] == 701
    assert result["routePreviews"][0]["routeStatus"] == "inquiry_required"
    assert result["routeActions"][0]["action"] == "dispatch_quote"
    assert erp_client.preview_calls == [(501, None)]
    assert erp_client.agent_calls[0]["path"] == "/api/agent/procurement/actions/dispatch-quote"
    assert erp_client.agent_calls[0]["payload"]["groupId"] == 501
    assert erp_client.agent_calls[0]["payload"]["requestKey"] == "agent-route:split:501:quote"
    assert erp_client.agent_calls[0]["payload"]["forceInquiry"] is True
    assert erp_client.agent_calls[0]["payload"]["autoAwardPriced"] is False
    assert erp_client.agent_calls[0]["idempotency_key"] == "agent-route|quote|501|101"
    assert session_state.snapshot.state["buyer_procurement_tasks"] == []
    history = session_state.snapshot.state["buyer_procurement_task_history"]
    assert history[0]["requestKey"] == "purchase-approved:PR-2"
    assert history[0]["status"] == "route_resolved"
    assert history[0]["publishResult"]["erpAuthoritative"] is True
    assert history[0]["publishResult"]["erpSplit"]["groupCount"] == 1
    identity_map = history[0]["publishResult"]["identityMap"]
    assert identity_map["agentTaskId"] == created["task"]["id"]
    assert identity_map["erpRequestId"] == 200
    assert identity_map["erpRequestNo"] == "PR-2"
    assert identity_map["erpSplitGroupIds"] == [501]
    assert identity_map["erpDispatchIds"] == [701]
    assert identity_map["erpOrderIds"] == []
    assert identity_map["fieldSources"]["agentTaskId"] == "task.id"
    assert len(agent_tasks.upserts) == 2
    assert agent_tasks.upserts[-1].source_biz_id == "purchase-approved:PR-2"
    assert agent_tasks.upserts[-1].status == "done"
    assert agent_tasks.upserts[-1].payload["status"] == "route_resolved"
    assert [event.type for event in event_store.events] == [
        "workflow.buyer.procurement_intake_received",
        "workflow.buyer.procurement_task_updated",
        "workflow.buyer.inquiry_publish_confirmed",
    ]


@pytest.mark.anyio
async def test_publish_inquiry_for_request_id_creates_task_from_erp_split_detail() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    agent_tasks = _FakeAgentTasks()
    erp_client = _FakeErpClient()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        agent_tasks=agent_tasks,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    result = await service.publish_inquiry_for_request_id(
        request_id=200,
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "pc:steel_plate:steel_plate:M-1:company_warehouse",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.split_detail_request_id == 200
    assert erp_client.confirm_payload is not None
    assert erp_client.confirm_payload["requestId"] == 200
    assert procurement_orders.payloads[0]["requestNo"] == "PR-2"
    assert procurement_orders.payloads[0]["suppliers"][0]["dispatchId"] == 701
    assert result["assignments"][0]["payload"]["dispatchId"] == 701
    assert session_state.snapshot.state["buyer_procurement_tasks"] == []
    history = session_state.snapshot.state["buyer_procurement_task_history"]
    assert history[0]["requestKey"] == "purchase-approved:PR-2"
    assert history[0]["publishResult"]["identityMap"]["erpRequestId"] == 200
    assert [event.type for event in event_store.events] == [
        "workflow.buyer.procurement_intake_received",
        "workflow.buyer.procurement_task_updated",
        "workflow.buyer.inquiry_publish_confirmed",
    ]


@pytest.mark.anyio
async def test_publish_inquiry_deletes_stale_task_when_erp_request_is_gone() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    agent_tasks = _FakeAgentTasks()
    erp_client = _DeletedPurchaseRequestErpClient()
    service = _service(
        session_state,
        event_store,
        agent_tasks=agent_tasks,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approval:205",
            "requestId": 205,
            "requestNo": "PR-DELETED",
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    with pytest.raises(ValueError, match="已从采购 AI 待办删除"):
        await service.publish_inquiry(
            task_id=created["task"]["id"],
            actor_user_id=session_state.owner.id,
            payload={
                "groups": [
                    {
                        "groupKey": "group-1",
                        "receiveSiteId": 1,
                        "receiveSiteName": "青岛",
                        "receiveSiteType": "factory",
                        "receiveAddressSnapshot": "青岛",
                    }
                ]
            },
            erp_token="erp-token",
            settings=settings,
        )

    assert erp_client.split_detail_request_id == 205
    assert erp_client.confirm_payload is None
    assert session_state.snapshot.state["buyer_procurement_tasks"] == []
    assert session_state.snapshot.state.get("buyer_procurement_task_history", []) == []
    assert "purchase-approval:205" in agent_tasks.deleted[-1]["keys"]
    assert "pr-deleted" in agent_tasks.deleted[-1]["keys"]


@pytest.mark.anyio
async def test_publish_inquiry_does_not_dispatch_quote_when_route_preview_fails() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _PreviewFailureErpClient()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-PREVIEW-FAIL",
            "requestId": 206,
            "requestNo": "PR-PREVIEW-FAIL",
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.preview_calls == [(501, None)]
    assert erp_client.agent_calls == []
    assert procurement_orders.payloads == []
    assert result["routePreviews"][0]["routeStatus"] == "preview_error"
    assert result["routePreviews"][0]["shouldDispatchQuote"] is False
    assert result["routeActions"][0]["action"] == "manual_review"
    assert result["routeActions"][0]["status"] == "preview_failed"
    assert result["routeActions"][0]["message"].startswith("ERP 路由预览失败")


@pytest.mark.anyio
async def test_publish_inquiry_stops_when_erp_split_result_has_no_group_id() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _MissingGroupIdErpClient()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-NO-GROUP-ID",
            "requestId": 207,
            "requestNo": "PR-NO-GROUP-ID",
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    with pytest.raises(ValueError, match="ERP 未返回有效拆单组"):
        await service.publish_inquiry(
            task_id=created["task"]["id"],
            actor_user_id=session_state.owner.id,
            payload={
                "groups": [
                    {
                        "groupKey": "group-1",
                        "receiveSiteId": 1,
                        "receiveSiteName": "青岛",
                        "receiveSiteType": "factory",
                        "receiveAddressSnapshot": "青岛",
                    }
                ]
            },
            erp_token="erp-token",
            settings=settings,
        )

    assert erp_client.confirm_payload is not None
    assert erp_client.preview_calls == []
    assert erp_client.agent_calls == []
    assert procurement_orders.payloads == []


@pytest.mark.anyio
async def test_publish_inquiry_requires_erp_returned_supplier_candidates() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _FakeErpClient()
    erp_client.route_preview = {
        "groupId": 501,
        "groupNo": "PG20260610001",
        "routeStatus": "inquiry_required",
        "priceStatus": "unpriced",
        "routeReason": "候选供应商没有可用价格，需要先发起询价",
        "shouldDispatchQuote": True,
        "candidateSuppliers": [],
    }
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-ERP-SUPPLIER",
            "requestId": 200,
            "requestNo": "PR-ERP-SUPPLIER",
            "details": [{"materialName": "零件A", "quantity": 1}],
            "suppliers": [{"externalSupplierId": 999, "supplierName": "Agent本地供应商"}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.preview_calls == [(501, None)]
    assert erp_client.agent_calls == []
    assert procurement_orders.payloads == []
    assert result["routeActions"][0]["action"] == "dispatch_quote"
    assert result["routeActions"][0]["status"] == "failed_no_erp_suppliers"
    assert result["routeActions"][0]["message"] == "系统未返回可询价供应商，不能创建询价任务。"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "erp_client_cls",
    [_AlreadySplitErpClient, _AlreadySplitValueErrorErpClient],
)
async def test_publish_inquiry_recovers_existing_erp_split_when_no_pending_details(
    erp_client_cls,
) -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = erp_client_cls()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-4",
            "requestId": 202,
            "requestNo": "PR-4",
            "details": [{"materialName": "零件B", "quantity": 1}],
            "suppliers": [{"supplierCode": "S01", "supplierName": "供应商一"}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "details": [
                        {
                            "requestDetailId": 21,
                            "materialName": "零件B",
                            "specification": "20x30",
                            "quantity": 1,
                        }
                    ],
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.split_detail_request_id == 202
    assert len(procurement_orders.payloads) == 1
    assert procurement_orders.payloads[0]["orderType"] == "quote"
    assert result["orders"][0]["businessStage"] == "quote"
    assert result["erpSplit"]["groupCount"] == 1
    assert result["erpSplit"]["groups"][0]["groupId"] == 601
    assert result["routeActions"][0]["action"] == "dispatch_quote"
    history = session_state.snapshot.state["buyer_procurement_task_history"]
    assert history[0]["status"] == "route_resolved"
    assert history[0]["publishResult"]["erpSplit"]["groupCount"] == 1


@pytest.mark.anyio
async def test_publish_inquiry_resolves_stale_request_id_by_mold_and_skips_ordered_groups() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _StaleOrderedErpClient()
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approval:316",
            "requestId": 316,
            "requestNo": "PR20260612083226",
            "orderNo": "PR20260612083226",
            "details": [
                {
                    "requestDetailId": 31,
                    "materialName": "下模板",
                    "quantity": 1,
                    "moldNo": "M250238-P4",
                }
            ],
            "suppliers": [{"supplierCode": "S01", "supplierName": "供应商一"}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "frame",
                    "groupName": "模架",
                    "categoryName": "模架",
                    "details": [
                        {
                            "requestDetailId": 31,
                            "materialName": "下模板",
                            "quantity": 1,
                            "moldNo": "M250238-P4",
                        }
                    ],
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                },
                {
                    "groupKey": "parts",
                    "groupName": "零件",
                    "categoryName": "零件",
                    "details": [
                        {
                            "requestDetailId": 32,
                            "materialName": "冲头",
                            "quantity": 1,
                            "moldNo": "M250238-P4",
                        }
                    ],
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                },
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.split_detail_request_id == 316
    assert procurement_orders.payloads == []
    assert result["erpSplit"]["requestId"] == 321
    assert result["routePreviews"][0]["routeStatus"] == "already_ordered"
    assert result["routePreviews"][1]["routeStatus"] == "already_ordered"
    assert session_state.snapshot.state["buyer_procurement_tasks"] == []
    history = session_state.snapshot.state["buyer_procurement_task_history"]
    assert history[0]["status"] == "route_resolved"


@pytest.mark.anyio
async def test_publish_inquiry_direct_award_confirms_order_and_creates_projection() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _FakeErpClient()
    erp_client.route_preview = {
        "groupId": 501,
        "groupNo": "PG20260610001",
        "routeStatus": "direct_award",
        "priceStatus": "priced",
        "routeReason": "候选供应商已有完整价格，可直接确认采购决策并生成采购订单",
        "recommendedSupplierId": 9001,
        "recommendedSupplierName": "青岛韩跃金属制品有限公司",
        "suggestedPrice": 17216.11,
        "finalConfirmedPrice": 17216.11,
        "deliveryDate": "2026-06-13T10:00:00",
        "pricingMode": "weight_based",
        "shouldDispatchQuote": False,
        "decisionPayload": {
            "supplierId": 9001,
            "supplierName": "青岛韩跃金属制品有限公司",
            "deliveryDate": "2026-06-13T10:00:00",
            "pricingMode": "weight_based",
            "suggestedPrice": 17216.11,
            "finalConfirmedPrice": 17216.11,
        },
    }
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-3",
            "requestId": 201,
            "requestNo": "PR-3",
            "details": [{"materialName": "零件A", "quantity": 1}],
            "suppliers": [
                {
                    "externalSupplierId": 9001,
                    "supplierCode": "S01",
                    "supplierName": "青岛韩跃金属制品有限公司",
                }
            ],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.preview_calls == [(501, None)]
    assert erp_client.confirm_decision_calls == []
    assert erp_client.create_order_calls == []
    assert erp_client.agent_calls[0]["path"] == "/api/agent/procurement/actions/award"
    assert erp_client.agent_calls[0]["payload"]["groupId"] == 501
    assert erp_client.agent_calls[0]["payload"]["supplierId"] == 9001
    assert erp_client.agent_calls[0]["payload"]["createOrder"] is True
    assert len(procurement_orders.payloads) == 1
    assert procurement_orders.payloads[0]["orderType"] == "purchase"
    assert procurement_orders.payloads[0]["externalOrderId"] == "8801"
    assert result["orders"][0]["businessStage"] == "purchase"
    assert result["awards"][0]["order"]["orderNo"] == "PO202606100001"
    assert result["routePreviews"][0]["routeStatus"] == "direct_award"
    assert result["routePreviews"][0]["priceStatus"] == "priced"
    assert result["routePreviews"][0]["shouldDispatchQuote"] is False
    history = session_state.snapshot.state["buyer_procurement_task_history"]
    assert history[0]["requestKey"] == "purchase-approved:PR-3"
    assert history[0]["status"] == "route_resolved"
    assert history[0]["publishResult"]["pricedGroupCount"] == 1
    assert history[0]["publishResult"]["directAwardCount"] == 1


@pytest.mark.anyio
async def test_publish_inquiry_creates_order_when_route_blocks_already_confirmed_decision() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _FakeErpClient()
    erp_client.route_preview = {
        "groupId": 501,
        "groupNo": "PG20260610001",
        "routeStatus": "blocked",
        "priceStatus": "blocked",
        "routeReason": "当前拆单组已完成采购决策，不能重复询价或定标",
        "blockedReason": "decision_confirmed",
        "shouldDispatchQuote": False,
    }
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-READY-ORDER",
            "requestId": 203,
            "requestNo": "PR-READY-ORDER",
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.confirm_decision_calls == []
    assert erp_client.create_order_calls == []
    assert erp_client.agent_calls[0]["path"] == "/api/agent/procurement/actions/award"
    assert erp_client.agent_calls[0]["payload"]["supplierId"] == 9001
    assert erp_client.agent_calls[0]["payload"]["createOrder"] is True
    assert len(procurement_orders.payloads) == 1
    assert procurement_orders.payloads[0]["orderType"] == "purchase"
    assert procurement_orders.payloads[0]["suppliers"][0]["supplierId"] == 9001
    assert result["routeActions"][0]["action"] == "direct_award"
    assert result["routeActions"][0]["status"] == "routed"
    assert result["routeActions"][0]["routePreview"]["routeStatus"] == "direct_award"


@pytest.mark.anyio
async def test_publish_inquiry_recovers_acceptance_when_route_blocks_already_ordered() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _FakeErpClient()
    erp_client.decision_detail = {
        **erp_client.decision_detail,
        "orderId": 8801,
    }
    erp_client.route_preview = {
        "groupId": 501,
        "groupNo": "PG20260610001",
        "routeStatus": "blocked",
        "priceStatus": "blocked",
        "routeReason": "当前拆单组已生成采购订单，不能重复询价或下单",
        "blockedReason": "ordered",
        "shouldDispatchQuote": False,
    }
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-ORDERED-RECOVERY",
            "requestId": 204,
            "requestNo": "PR-ORDERED-RECOVERY",
            "details": [{"materialName": "零件A", "quantity": 1}],
        },
        settings=settings,
    )

    result = await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert result is not None
    assert erp_client.confirm_decision_calls == []
    assert erp_client.create_order_calls == []
    assert erp_client.get_order_calls == []
    assert erp_client.agent_calls[0]["path"] == "/api/agent/procurement/actions/award"
    assert erp_client.agent_calls[0]["payload"]["createOrder"] is False
    assert erp_client.agent_calls[0]["payload"]["orderId"] == 8801
    assert len(procurement_orders.payloads) == 1
    assert procurement_orders.payloads[0]["requestKey"] == "erp-purchase-order:8801:purchase"
    assert procurement_orders.payloads[0]["orderNo"] == "PO202606100001"
    assert procurement_orders.payloads[0]["orderType"] == "purchase"
    assert result["routeActions"][0]["action"] == "direct_award"
    assert result["routeActions"][0]["status"] == "routed"


@pytest.mark.anyio
async def test_direct_award_projection_uses_created_order_supplier() -> None:
    session_state = _FakeSessionState()
    event_store = _FakeEventStore()
    procurement_orders = _FakeProcurementOrders()
    erp_client = _FakeErpClient()
    erp_client.route_preview = {
        "groupId": 501,
        "groupNo": "PG20260610001",
        "routeStatus": "direct_award",
        "priceStatus": "priced",
        "recommendedSupplierId": 9001,
        "recommendedSupplierName": "供应商A",
        "finalConfirmedPrice": 100,
        "deliveryDate": "2026-06-13T10:00:00",
        "pricingMode": "weight_based",
        "shouldDispatchQuote": False,
        "decisionPayload": {
            "supplierId": 9001,
            "supplierName": "供应商A",
            "deliveryDate": "2026-06-13T10:00:00",
            "pricingMode": "weight_based",
            "finalConfirmedPrice": 100,
        },
    }
    erp_client.create_order_result = {
        "orderCount": 1,
        "orders": [
            {
                "orderId": 8802,
                "orderNo": "PO202606100002",
                "partnerId": 9002,
                "partnerName": "供应商B",
            }
        ],
    }
    service = _service(
        session_state,
        event_store,
        procurement_orders=procurement_orders,
        erp_client=erp_client,
    )
    settings = Settings(ENV="dev", PROCUREMENT_BASE_URL="http://erp.test")

    created = await service.create_from_external_payload(
        {
            "requestKey": "purchase-approved:PR-4",
            "requestId": 202,
            "requestNo": "PR-4",
            "details": [{"materialName": "零件A", "quantity": 1}],
            "suppliers": [
                {"externalSupplierId": 9001, "supplierCode": "S01", "supplierName": "供应商A"},
                {"externalSupplierId": 9002, "supplierCode": "S02", "supplierName": "供应商B"},
            ],
        },
        settings=settings,
    )

    await service.publish_inquiry(
        task_id=created["task"]["id"],
        actor_user_id=session_state.owner.id,
        payload={
            "groups": [
                {
                    "groupKey": "group-1",
                    "receiveSiteId": 1,
                    "receiveSiteName": "青岛",
                    "receiveSiteType": "factory",
                    "receiveAddressSnapshot": "青岛",
                }
            ]
        },
        erp_token="erp-token",
        settings=settings,
    )

    assert len(procurement_orders.payloads) == 1
    payload = procurement_orders.payloads[0]
    assert payload["externalOrderId"] == "8801"
    assert payload["partnerId"] == 9001
    assert payload["deliveryDate"] == "2026-06-13T10:00:00"
    assert [supplier["externalSupplierId"] for supplier in payload["suppliers"]] == [9001]
