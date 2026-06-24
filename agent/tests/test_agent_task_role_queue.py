from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

from backend.app.dependencies import ErpUserContext
from backend.app.modules.approval.adapters.role_queue import resident_state_queue_items
from backend.app.modules.procurement.adapters.role_queue import (
    procurement_role_queue_kind_aliases,
    procurement_role_queue_role_keys,
    purchase_user_queue_items,
    supplier_queue_items,
)
from backend.app.modules.procurement.handlers.role_queue_summary import (
    build_role_queue_summary,
)
from backend.app.modules.role_queue import (
    register_default_role_queue_providers as default_role_queue_providers,
)
from backend.app.platform.tasks.role_queue import (
    RoleQueueTaskItem,
    role_queue_item_from_agent_task,
    role_queue_items_from_agent_tasks,
)
from backend.app.platform.tasks.role_queue_registry import (
    RoleQueueLoadContext,
    RoleQueueProvider,
    RoleQueueRegistry,
)
from backend.app.platform.tasks.schemas import AgentTaskRead
from backend.app.platform.tasks.service import AgentTaskAccessContext
from backend.app.routers.sessions import get_role_queue_summary

UTC = timezone.utc


def _task(
    *,
    task_id: str,
    task_type: str,
    role_key: str = "purchase_user",
    source_biz_id: str | None = None,
    status: str = "pending",
    title: str = "待处理采购任务",
    summary: str | None = None,
) -> AgentTaskRead:
    now = datetime.now(UTC)
    return AgentTaskRead(
        id=task_id,
        domain="procurement",
        task_type=task_type,
        source_system="agent",
        source_biz_type="purchase_request",
        source_biz_id=source_biz_id or f"source:{task_id}",
        role_key=role_key,
        assignee_user_id=None,
        assignee_partner_id=None,
        status=status,  # type: ignore[arg-type]
        priority=0,
        title=title,
        summary=summary,
        payload={},
        version=1,
        correlation_id=None,
        due_at=None,
        created_at=now,
        updated_at=now,
    )


class _FakeAgentTaskService:
    def __init__(self, tasks: list[AgentTaskRead]) -> None:
        self.tasks = tasks
        self.calls: list[dict[str, Any]] = []

    async def list_tasks(self, **kwargs: Any) -> list[AgentTaskRead]:
        self.calls.append(kwargs)
        role_key = kwargs.get("role_key")
        status = kwargs.get("status")
        return [
            task
            for task in self.tasks
            if task.role_key == role_key and task.status == status
        ]


class _FakeSessionState:
    def __init__(self, state: dict[str, Any]) -> None:
        self.state = state

    async def find_role_resident_session(self, role_key: str) -> Any:
        if role_key == "purchase_user":
            return SimpleNamespace(state=self.state)
        return None


class _FakeBuyerOrders:
    async def list_purchase_orders(self) -> list[dict[str, Any]]:
        return []


class _FakeSupplierOrderQuery:
    def __init__(self, orders: list[dict[str, Any]] | None = None) -> None:
        self.orders = orders or []
        self.calls: list[dict[str, Any]] = []

    async def list_supplier_orders_for_supplier(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append({"method": "erp", **kwargs})
        return self.orders

    async def list_supplier_orders(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append({"method": "auth", **kwargs})
        return self.orders


def _erp_user() -> ErpUserContext:
    return ErpUserContext(
        token="token",
        scope_type="purchase",
        user_id="1001",
        user_name="buyer",
        nick_name=None,
        role_keys=("purchase_user",),
        permissions=(),
        partner_id=None,
        partner_name=None,
        dept={},
        site={},
        raw={},
    )


def _supplier_erp_user() -> ErpUserContext:
    return ErpUserContext(
        token="token",
        scope_type="supplier",
        user_id="supplier-erp-user",
        user_name="supplier",
        nick_name=None,
        role_keys=("supplier",),
        permissions=(),
        partner_id="701",
        partner_name="测试供应商",
        dept={},
        site={},
        raw={},
    )


def test_role_queue_maps_agent_task_to_existing_queue_kind() -> None:
    item = role_queue_item_from_agent_task(
        _task(
            task_id="task-1",
            task_type="procurement_intake",
            title="PR-1 待拆单",
            summary="3 条明细",
        ),
        kind_aliases=procurement_role_queue_kind_aliases(),
    )

    assert item.id == "source:task-1"
    assert item.kind == "buyer_procurement_task"
    assert item.title == "PR-1 待拆单"
    assert item.subtitle == "3 条明细"


def test_role_queue_reads_active_agent_tasks_for_role() -> None:
    service = _FakeAgentTaskService(
        [
            _task(task_id="pending", task_type="procurement_intake", status="pending"),
            _task(task_id="doing", task_type="procurement_intake", status="in_progress"),
            _task(
                task_id="waiting",
                task_type="supplier_order_response",
                role_key="supplier",
                status="waiting_external",
            ),
            _task(task_id="done", task_type="procurement_intake", status="done"),
        ]
    )

    items = asyncio.run(
        role_queue_items_from_agent_tasks(
            service=service,  # type: ignore[arg-type]
            access=AgentTaskAccessContext(allowed_role_keys=("purchase_user",)),
            role_keys=("purchase_user",),
        )
    )

    assert [item.id for item in items] == ["source:pending", "source:doing"]
    assert {call["status"] for call in service.calls} == {
        "pending",
        "in_progress",
        "waiting_external",
    }


def test_role_queue_registry_merges_providers_and_skips_failed_provider() -> None:
    registry = RoleQueueRegistry()

    async def first_provider(_context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
        return [
            RoleQueueTaskItem(
                id="task-1",
                kind="approval_todo",
                title="采购审批：PR-1",
                dedupe_key="PR-1",
            )
        ]

    async def duplicate_provider(_context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
        return [
            RoleQueueTaskItem(
                id="task-1",
                kind="approval_todo",
                title="重复审批：PR-1",
                dedupe_key="PR-1",
            )
        ]

    async def failed_provider(_context: RoleQueueLoadContext) -> list[RoleQueueTaskItem]:
        raise RuntimeError("provider failed")

    def failed_supports_role(_role_key: str) -> bool:
        raise RuntimeError("supports failed")

    registry.register(RoleQueueProvider(id="first", load=first_provider))
    registry.register(RoleQueueProvider(id="duplicate", load=duplicate_provider))
    registry.register(RoleQueueProvider(id="failed", load=failed_provider))
    registry.register(
        RoleQueueProvider(
            id="failed-supports",
            supports_role=failed_supports_role,
            load=first_provider,
        )
    )

    async def find_role_resident_session(_role_key: str) -> Any:
        return None

    async def list_purchase_orders() -> list[dict[str, Any]]:
        return []

    summary = asyncio.run(
        registry.load_summary(
            RoleQueueLoadContext(
                role_key="purchase_manager",
                label="采购主管",
                dependencies={
                    "find_role_resident_session": find_role_resident_session,
                    "list_purchase_orders": list_purchase_orders,
                    "supplier_order_query": _FakeSupplierOrderQuery(),
                    "agent_tasks": _FakeAgentTaskService([]),
                },
            )
        )
    )

    assert summary.pending_count == 1
    assert summary.items[0].title == "采购审批：PR-1"


def test_default_role_queue_registration_skips_failed_registrar(monkeypatch: Any) -> None:
    calls: list[str] = []

    def failed_registrar() -> None:
        calls.append("failed")
        raise RuntimeError("registration failed")

    def working_registrar() -> None:
        calls.append("working")

    monkeypatch.setattr(default_role_queue_providers, "_registered", False)
    monkeypatch.setattr(
        default_role_queue_providers,
        "DEFAULT_ROLE_QUEUE_REGISTRARS",
        (failed_registrar, working_registrar),
    )

    default_role_queue_providers.ensure_default_role_queue_providers_registered()

    assert calls == ["failed", "working"]


def test_session_role_queue_dedupes_legacy_task_and_agent_task() -> None:
    request_key = "purchase-approved:PR-1"
    session_state = _FakeSessionState(
        {
            "buyer_procurement_tasks": [
                {
                    "id": "legacy-task-1",
                    "status": "pending_split",
                    "requestKey": request_key,
                    "requestNo": "PR-1",
                    "details": [{"id": 1}],
                }
            ]
        }
    )
    agent_tasks = _FakeAgentTaskService(
        [
            _task(
                task_id="agent-task-1",
                task_type="procurement_intake",
                source_biz_id=request_key,
                status="pending",
                title="PR-1 待拆单",
            )
        ]
    )

    summary = asyncio.run(
        get_role_queue_summary(
            "purchase_user",
            session_state=session_state,  # type: ignore[arg-type]
            agent_tasks=agent_tasks,  # type: ignore[arg-type]
            supplier_order_query=_FakeSupplierOrderQuery(),  # type: ignore[arg-type]
            buyer_orders=_FakeBuyerOrders(),  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )

    assert summary.pendingCount == 1
    assert len(summary.items) == 1
    assert summary.items[0].kind == "buyer_procurement_task"
    assert summary.items[0].title == "PR-1 待拆单"


def test_purchase_manager_role_queue_includes_purchase_execution_tasks() -> None:
    assert procurement_role_queue_role_keys("purchase_manager") == (
        "purchase_manager",
        "purchase_user",
    )


def test_procurement_role_queue_summary_merges_resident_legacy_and_agent_tasks() -> None:
    request_key = "purchase-approved:PR-MGR"
    session_state = _FakeSessionState(
        {
            "buyer_procurement_tasks": [
                {
                    "id": "legacy-task",
                    "status": "pending_split",
                    "requestKey": request_key,
                    "requestNo": "PR-MGR",
                }
            ]
        }
    )
    agent_tasks = _FakeAgentTaskService(
        [
            _task(
                task_id="agent-task",
                task_type="procurement_intake",
                source_biz_id=request_key,
                role_key="purchase_user",
                status="pending",
                title="PR-MGR 待拆单",
            )
        ]
    )

    summary = asyncio.run(
        build_role_queue_summary(
            role_key="purchase_manager",
            label="采购主管",
            initial_items=[
                RoleQueueTaskItem(
                    id="approval-1",
                    kind="purchase_approval",
                    title="采购审批：PR-MGR",
                )
            ],
            find_role_resident_session=session_state.find_role_resident_session,
            list_purchase_orders=_FakeBuyerOrders().list_purchase_orders,
            supplier_order_query=_FakeSupplierOrderQuery(),
            agent_tasks=agent_tasks,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )

    assert summary.role_key == "purchase_manager"
    assert [item.kind for item in summary.items] == [
        "purchase_approval",
        "buyer_procurement_task",
    ]
    assert summary.pending_count == 2
    assert summary.has_pending is True


def test_procurement_role_queue_summary_uses_erp_supplier_identity() -> None:
    supplier_query = _FakeSupplierOrderQuery(
        [{"id": "supplier-order-1", "status": "published", "payload": {"orderNo": "PO-1"}}]
    )

    summary = asyncio.run(
        build_role_queue_summary(
            role_key="supplier",
            label="供应商",
            initial_items=[],
            find_role_resident_session=_FakeSessionState({}).find_role_resident_session,
            list_purchase_orders=_FakeBuyerOrders().list_purchase_orders,
            supplier_order_query=supplier_query,
            agent_tasks=_FakeAgentTaskService([]),  # type: ignore[arg-type]
            current_user=None,
            erp_user=_supplier_erp_user(),
        )
    )

    assert supplier_query.calls == [{"method": "erp", "supplier_external_id": 701}]
    assert summary.pending_count == 1
    assert summary.items[0].title == "报价：PO-1"


def test_supplier_role_queue_prefers_agent_task_over_legacy_order() -> None:
    supplier_query = _FakeSupplierOrderQuery(
        [{"id": "supplier-order-1", "status": "published", "payload": {"orderNo": "PO-1"}}]
    )
    agent_tasks = _FakeAgentTaskService(
        [
            _task(
                task_id="supplier-agent-task",
                task_type="supplier_order_response",
                role_key="supplier",
                source_biz_id="supplier-order-1",
                status="pending",
                title="供应商待办：PO-1",
            )
        ]
    )

    summary = asyncio.run(
        build_role_queue_summary(
            role_key="supplier",
            label="供应商",
            initial_items=[],
            find_role_resident_session=_FakeSessionState({}).find_role_resident_session,
            list_purchase_orders=_FakeBuyerOrders().list_purchase_orders,
            supplier_order_query=supplier_query,
            agent_tasks=agent_tasks,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_supplier_erp_user(),
        )
    )

    assert summary.pending_count == 1
    assert summary.items[0].kind == "supplier_order"
    assert summary.items[0].title == "供应商待办：PO-1"


def test_procurement_role_queue_summary_uses_auth_supplier_identity() -> None:
    supplier_query = _FakeSupplierOrderQuery(
        [{"id": "supplier-order-1", "status": "published", "payload": {"orderNo": "PO-1"}}]
    )

    summary = asyncio.run(
        build_role_queue_summary(
            role_key="supplier",
            label="供应商",
            initial_items=[],
            find_role_resident_session=_FakeSessionState({}).find_role_resident_session,
            list_purchase_orders=_FakeBuyerOrders().list_purchase_orders,
            supplier_order_query=supplier_query,
            agent_tasks=_FakeAgentTaskService([]),  # type: ignore[arg-type]
            current_user=SimpleNamespace(role="supplier", id="auth-supplier"),
            erp_user=None,
        )
    )

    assert supplier_query.calls == [{"method": "auth", "auth_user_id": "auth-supplier"}]
    assert summary.pending_count == 1
    assert summary.items[0].title == "报价：PO-1"


def test_purchase_user_queue_merges_legacy_split_task_and_quote_notice() -> None:
    async def find_role_resident_session(role_key: str) -> Any:
        assert role_key == "purchase_user"
        return SimpleNamespace(
            state={
                "buyer_procurement_tasks": [
                    {
                        "id": "split-1",
                        "status": "pending_split",
                        "requestNo": "PR-1",
                        "details": [{"id": 1}, {"id": 2}],
                    }
                ]
            }
        )

    async def list_purchase_orders() -> list[dict[str, Any]]:
        return [
            {
                "id": "order-1",
                "status": "quote_collecting",
                "businessStage": "quote",
                "payload": {
                    "orderNo": "PO-1",
                    "quoteResults": [
                        {
                            "orderSupplierId": "supplier-assignment-1",
                            "supplierName": "A 供应商",
                        }
                    ],
                },
            }
        ]

    items = asyncio.run(
        purchase_user_queue_items(
            find_role_resident_session=find_role_resident_session,
            list_purchase_orders=list_purchase_orders,
        )
    )

    assert [(item.kind, item.title, item.subtitle) for item in items] == [
        ("buyer_procurement_task", "待拆单：PR-1", "2 条明细"),
        ("buyer_quote_notification", "报价确认：PO-1", "A 供应商 已提交报价"),
    ]


def test_supplier_queue_reads_actionable_supplier_orders() -> None:
    async def list_supplier_orders() -> list[dict[str, Any]]:
        return [
            {
                "id": "supplier-order-1",
                "status": "published",
                "payload": {"orderNo": "PO-1", "requiresPrice": True},
            },
            {
                "id": "supplier-order-2",
                "status": "accepted",
                "payload": {"orderNo": "PO-2"},
            },
            {
                "id": "supplier-order-3",
                "status": "expired",
                "payload": {"orderNo": "PO-3"},
            },
        ]

    items = asyncio.run(supplier_queue_items(list_supplier_orders=list_supplier_orders))

    assert len(items) == 1
    assert items[0].kind == "supplier_order"
    assert items[0].title == "报价：PO-1"
    assert items[0].subtitle == "请提交报价和交期"


def test_resident_state_queue_keeps_design_approval_filter() -> None:
    items = resident_state_queue_items(
        "design_manager",
        {
            "design_order_transfer": {
                "rows": [
                    {"requestId": 1, "requestNo": "PR-DESIGN", "approvalStatus": "design_pending"},
                    {"requestId": 2, "requestNo": "PR-TRANSFERRED", "canDesignApprove": False},
                    {"requestId": 3, "requestNo": "PR-UNKNOWN"},
                ]
            }
        },
    )

    assert [item.title for item in items] == ["设计审批：PR-DESIGN"]
