from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest

from backend.app.db.models import AgentTask, AgentTaskEvent
from backend.app.platform.tasks.schemas import AgentTaskCreate, AgentTaskTransition
from backend.app.platform.tasks.service import (
    AgentTaskAccessContext,
    AgentTaskService,
    AgentTaskVersionConflict,
)

UTC = timezone.utc


class _ScalarRows:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return list(self._rows)


class _ExecuteResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def scalars(self) -> _ScalarRows:
        return _ScalarRows(self._rows)


class _FakeSession:
    def __init__(
        self,
        tasks: dict[UUID, AgentTask],
        events: list[AgentTaskEvent],
    ) -> None:
        self.tasks = tasks
        self.events = events
        self.commits = 0

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, _stmt: object) -> _ExecuteResult:
        return _ExecuteResult(list(self.tasks.values()))

    async def get(self, model: type[Any], ident: UUID, **_kwargs: Any) -> Any:
        if model is AgentTask:
            return self.tasks.get(UUID(str(ident)))
        return None

    def add(self, row: Any) -> None:
        if isinstance(row, AgentTask):
            self.tasks[row.id] = row
        elif isinstance(row, AgentTaskEvent):
            self.events.append(row)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, _row: Any) -> None:
        return None

    async def delete(self, row: Any) -> None:
        if isinstance(row, AgentTask):
            self.tasks.pop(row.id, None)


class _FakeSessionFactory:
    def __init__(self, *tasks: AgentTask) -> None:
        self.tasks = {task.id: task for task in tasks}
        self.events: list[AgentTaskEvent] = []

    def __call__(self) -> _FakeSession:
        return _FakeSession(self.tasks, self.events)


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _task(
    *,
    role_key: str,
    domain: str = "procurement",
    task_type: str = "purchase_decision",
    assignee_partner_id: str | None = None,
    assignee_user_id: str | None = None,
    status: str = "pending",
    priority: int = 0,
) -> AgentTask:
    now = datetime.now(UTC)
    return AgentTask(
        id=uuid4(),
        domain=domain,
        task_type=task_type,
        source_system="erp",
        source_biz_type="purchase_request",
        source_biz_id="PR-1",
        role_key=role_key,
        assignee_user_id=assignee_user_id,
        assignee_partner_id=assignee_partner_id,
        status=status,
        priority=priority,
        title=f"{role_key} task",
        payload={"role": role_key},
        version=1,
        correlation_id="corr-1",
        created_at=now,
        updated_at=now,
    )


def test_create_task_records_created_event() -> None:
    factory = _FakeSessionFactory()
    service = AgentTaskService(factory)  # type: ignore[arg-type]

    result = _run(
        service.create_task(
            AgentTaskCreate(
                domain="procurement",
                task_type="purchase_decision",
                source_system="erp",
                source_biz_type="purchase_request",
                source_biz_id="PR-1",
                role_key="purchase_user",
                title="采购任务",
                payload={"requestNo": "PR-1"},
                correlation_id="corr-1",
            )
        )
    )

    assert result.role_key == "purchase_user"
    assert result.version == 1
    assert len(factory.tasks) == 1
    assert len(factory.events) == 1
    assert factory.events[0].event_type == "created"
    assert factory.events[0].actor_role_key is None
    assert factory.events[0].to_status == "pending"


def test_upsert_task_by_source_updates_existing_task() -> None:
    existing = _task(role_key="purchase_user")
    factory = _FakeSessionFactory(existing)
    service = AgentTaskService(factory)  # type: ignore[arg-type]

    result = _run(
        service.upsert_task_by_source(
            AgentTaskCreate(
                domain="procurement",
                task_type="purchase_decision",
                source_system="erp",
                source_biz_type="purchase_request",
                source_biz_id="PR-1",
                role_key="purchase_user",
                status="waiting_external",
                priority=5,
                title="更新后的采购任务",
                payload={"requestNo": "PR-1", "updated": True},
                correlation_id="corr-2",
            )
        )
    )

    assert result.id == str(existing.id)
    assert result.status == "waiting_external"
    assert result.version == 2
    assert result.priority == 5
    assert result.title == "更新后的采购任务"
    assert len(factory.tasks) == 1
    assert factory.events[-1].event_type == "upserted"
    assert factory.events[-1].from_status == "pending"
    assert factory.events[-1].to_status == "waiting_external"


def test_upsert_task_by_source_creates_when_source_not_found() -> None:
    service = AgentTaskService(_FakeSessionFactory())  # type: ignore[arg-type]

    result = _run(
        service.upsert_task_by_source(
            AgentTaskCreate(
                domain="procurement",
                task_type="supplier_order_response",
                source_system="erp",
                source_biz_type="procurement_order_supplier",
                source_biz_id="ASSIGN-1",
                role_key="supplier",
                assignee_partner_id="9001",
                title="供应商响应",
            )
        )
    )

    assert result.role_key == "supplier"
    assert result.assignee_partner_id == "9001"
    assert result.source_biz_id == "ASSIGN-1"


def test_supplier_can_only_list_own_partner_tasks() -> None:
    own = _task(role_key="supplier", assignee_partner_id="9001")
    other = _task(role_key="supplier", assignee_partner_id="9002")
    buyer = _task(role_key="purchase_user")
    service = AgentTaskService(_FakeSessionFactory(own, other, buyer))  # type: ignore[arg-type]

    result = _run(
        service.list_tasks(
            access=AgentTaskAccessContext(
                is_supplier=True,
                partner_id="9001",
                allowed_role_keys=("supplier",),
            )
        )
    )

    assert [task.id for task in result] == [str(own.id)]


def test_normal_role_can_only_list_allowed_role_tasks() -> None:
    buyer = _task(role_key="purchase_user")
    warehouse = _task(role_key="warehouse_user")
    service = AgentTaskService(_FakeSessionFactory(buyer, warehouse))  # type: ignore[arg-type]

    result = _run(
        service.list_tasks(
            access=AgentTaskAccessContext(allowed_role_keys=("purchase_user",)),
        )
    )

    assert [task.id for task in result] == [str(buyer.id)]


def test_normal_actor_can_list_multiple_allowed_role_tasks() -> None:
    buyer = _task(role_key="purchase_user", domain="procurement")
    warehouse = _task(
        role_key="warehouse_user",
        domain="warehouse",
        task_type="warehouse_inbound_confirm",
    )
    quality = _task(role_key="quality_user", domain="quality", task_type="quality_issue")
    service = AgentTaskService(_FakeSessionFactory(buyer, warehouse, quality))  # type: ignore[arg-type]

    result = _run(
        service.list_tasks(
            access=AgentTaskAccessContext(
                allowed_role_keys=("purchase_user", "warehouse_user"),
            ),
        )
    )

    assert {task.id for task in result} == {str(buyer.id), str(warehouse.id)}
    assert {task.domain for task in result} == {"procurement", "warehouse"}


def test_normal_role_can_only_list_own_assigned_tasks() -> None:
    shared = _task(role_key="purchase_user")
    own = _task(role_key="purchase_user", assignee_user_id="1001")
    other = _task(role_key="purchase_user", assignee_user_id="1002")
    service = AgentTaskService(_FakeSessionFactory(shared, own, other))  # type: ignore[arg-type]

    result = _run(
        service.list_tasks(
            access=AgentTaskAccessContext(
                allowed_role_keys=("purchase_user",),
                actor_user_id="1001",
            ),
        )
    )

    assert {task.id for task in result} == {str(shared.id), str(own.id)}


def test_admin_can_list_all_tasks() -> None:
    buyer = _task(role_key="purchase_user")
    supplier = _task(role_key="supplier", assignee_partner_id="9001")
    service = AgentTaskService(_FakeSessionFactory(buyer, supplier))  # type: ignore[arg-type]

    result = _run(service.list_tasks(access=AgentTaskAccessContext(is_admin=True)))

    assert {task.id for task in result} == {str(buyer.id), str(supplier.id)}


def test_delete_tasks_by_business_keys_matches_source_and_nested_payload() -> None:
    stale = _task(
        role_key="purchase_user",
        task_type="procurement_intake",
        status="pending",
    )
    stale.source_biz_type = "buyer_procurement_task"
    stale.source_biz_id = "purchase-approval:460"
    stale.payload = {
        "requestNo": "PR20260623001",
        "erpPayload": {"externalRequestId": "460"},
    }
    kept = _task(
        role_key="purchase_user",
        task_type="procurement_intake",
        status="pending",
    )
    kept.source_biz_type = "buyer_procurement_task"
    kept.source_biz_id = "purchase-approval:999"
    kept.payload = {"requestNo": "PR-KEEP"}
    kept_wrong_domain = _task(
        domain="other",
        role_key="purchase_user",
        task_type="procurement_intake",
        status="pending",
    )
    kept_wrong_domain.source_biz_id = "purchase-approval:460"
    kept_wrong_type = _task(
        role_key="purchase_user",
        task_type="supplier_quote",
        status="pending",
    )
    kept_wrong_type.source_biz_id = "purchase-approval:460"
    kept_wrong_role = _task(
        role_key="purchase_manager",
        task_type="procurement_intake",
        status="pending",
    )
    kept_wrong_role.source_biz_id = "purchase-approval:460"
    factory = _FakeSessionFactory(
        stale,
        kept,
        kept_wrong_domain,
        kept_wrong_type,
        kept_wrong_role,
    )
    service = AgentTaskService(factory)  # type: ignore[arg-type]

    deleted = _run(
        service.delete_tasks_by_business_keys(
            keys={"purchase-approval:460", "PR20260623001"},
            domain="procurement",
            task_type="procurement_intake",
            role_key="purchase_user",
        )
    )

    assert deleted == 1
    assert set(factory.tasks) == {
        kept.id,
        kept_wrong_domain.id,
        kept_wrong_type.id,
        kept_wrong_role.id,
    }


def test_transition_increments_version_and_appends_event() -> None:
    task = _task(role_key="purchase_user")
    factory = _FakeSessionFactory(task)
    service = AgentTaskService(factory)  # type: ignore[arg-type]

    result = _run(
        service.transition_task(
            task.id,
            AgentTaskTransition(
                status="in_progress",
                expected_version=1,
                payload={"action": "claim"},
            ),
            access=AgentTaskAccessContext(
                is_admin=True,
                actor_role_key="admin",
                actor_user_id="admin-1",
            ),
        )
    )

    assert result.status == "in_progress"
    assert result.version == 2
    assert factory.events[-1].event_type == "task.status_changed"
    assert factory.events[-1].from_status == "pending"
    assert factory.events[-1].to_status == "in_progress"
    assert factory.events[-1].actor_role_key == "admin"


def test_transition_rejects_stale_version() -> None:
    task = _task(role_key="purchase_user")
    service = AgentTaskService(_FakeSessionFactory(task))  # type: ignore[arg-type]

    with pytest.raises(AgentTaskVersionConflict):
        _run(
            service.transition_task(
                task.id,
                AgentTaskTransition(status="done", expected_version=9),
                access=AgentTaskAccessContext(is_admin=True),
            )
        )


def test_transition_rejects_visible_non_admin_actor() -> None:
    from backend.app.platform.tasks.service import AgentTaskAccessDenied

    task = _task(role_key="purchase_user", assignee_user_id="1001")
    service = AgentTaskService(_FakeSessionFactory(task))  # type: ignore[arg-type]

    with pytest.raises(AgentTaskAccessDenied):
        _run(
            service.transition_task(
                task.id,
                AgentTaskTransition(status="done", expected_version=1),
                access=AgentTaskAccessContext(
                    allowed_role_keys=("purchase_user",),
                    actor_role_key="purchase_user",
                    actor_user_id="1001",
                ),
            )
        )


def test_append_event_uses_current_actor_not_client_payload() -> None:
    from backend.app.platform.tasks.schemas import AgentTaskEventCreate

    task = _task(role_key="purchase_user", assignee_user_id="1001")
    factory = _FakeSessionFactory(task)
    service = AgentTaskService(factory)  # type: ignore[arg-type]

    result = _run(
        service.append_event(
            task.id,
            AgentTaskEventCreate(
                event_type="note",
                actor_role_key="admin",
                actor_user_id="9999",
                payload={"note": "ok"},
            ),
            access=AgentTaskAccessContext(
                allowed_role_keys=("purchase_user",),
                actor_role_key="purchase_user",
                actor_user_id="1001",
            ),
        )
    )

    assert result.actor_role_key == "purchase_user"
    assert result.actor_user_id == "1001"


def test_append_event_rejects_unassigned_role_pool_task_for_non_admin() -> None:
    from backend.app.platform.tasks.schemas import AgentTaskEventCreate
    from backend.app.platform.tasks.service import AgentTaskAccessDenied

    task = _task(role_key="purchase_user")
    service = AgentTaskService(_FakeSessionFactory(task))  # type: ignore[arg-type]

    with pytest.raises(AgentTaskAccessDenied):
        _run(
            service.append_event(
                task.id,
                AgentTaskEventCreate(event_type="note"),
                access=AgentTaskAccessContext(
                    allowed_role_keys=("purchase_user",),
                    actor_role_key="purchase_user",
                    actor_user_id="1001",
                ),
            )
        )


def test_invalid_task_id_is_reported_as_not_found() -> None:
    from backend.app.platform.tasks.service import AgentTaskNotFound

    service = AgentTaskService(_FakeSessionFactory())  # type: ignore[arg-type]

    with pytest.raises(AgentTaskNotFound):
        _run(service.get_task("not-a-uuid", access=AgentTaskAccessContext(is_admin=True)))
