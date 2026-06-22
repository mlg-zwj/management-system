from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest

from backend.app.db.models import WorkflowEvent, WorkflowInstance, WorkflowStep
from backend.app.platform.tasks.service import AgentTaskAccessContext
from backend.app.platform.workflows.schemas import (
    WorkflowInstanceCreate,
    WorkflowStepCreate,
    WorkflowStepTransition,
)
from backend.app.platform.workflows.service import (
    WorkflowAccessDenied,
    WorkflowService,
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
        instances: dict[UUID, WorkflowInstance],
        steps: dict[UUID, WorkflowStep],
        events: list[WorkflowEvent],
    ) -> None:
        self.instances = instances
        self.steps = steps
        self.events = events
        self.commits = 0

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, stmt: object) -> _ExecuteResult:
        entity = (getattr(stmt, "column_descriptions", None) or [{}])[0].get("entity")
        if entity is WorkflowEvent:
            return _ExecuteResult(list(self.events))
        if entity is WorkflowStep:
            return _ExecuteResult(list(self.steps.values()))
        return _ExecuteResult(list(self.instances.values()))

    async def get(self, model: type[Any], ident: UUID, **_kwargs: Any) -> Any:
        if model is WorkflowInstance:
            return self.instances.get(UUID(str(ident)))
        if model is WorkflowStep:
            return self.steps.get(UUID(str(ident)))
        return None

    def add(self, row: Any) -> None:
        if isinstance(row, WorkflowInstance):
            self.instances[row.id] = row
        elif isinstance(row, WorkflowStep):
            self.steps[row.id] = row
        elif isinstance(row, WorkflowEvent):
            self.events.append(row)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, _row: Any) -> None:
        return None


class _FakeSessionFactory:
    def __init__(
        self,
        instances: list[WorkflowInstance] | None = None,
        steps: list[WorkflowStep] | None = None,
        events: list[WorkflowEvent] | None = None,
    ) -> None:
        self.instances = {item.id: item for item in instances or []}
        self.steps = {item.id: item for item in steps or []}
        self.events = list(events or [])

    def __call__(self) -> _FakeSession:
        return _FakeSession(self.instances, self.steps, self.events)


class _FakeAgentTaskService:
    def __init__(self) -> None:
        self.upserts: list[dict[str, Any]] = []

    async def upsert_task_by_source(self, body: Any, *, event_type: str = "upserted") -> Any:
        self.upserts.append({"body": body, "event_type": event_type})
        return body


class _FailingAgentTaskService:
    async def upsert_task_by_source(self, *_args: Any, **_kwargs: Any) -> Any:
        raise RuntimeError("task projection failed")


class _FailFirstAgentTaskService:
    def __init__(self) -> None:
        self.calls = 0
        self.upserts: list[dict[str, Any]] = []

    async def upsert_task_by_source(self, body: Any, *, event_type: str = "upserted") -> Any:
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("first task projection failed")
        self.upserts.append({"body": body, "event_type": event_type})
        return body


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _workflow(
    *,
    owner_role_key: str | None = "purchase_user",
    owner_user_id: str | None = None,
    owner_partner_id: str | None = None,
    status: str = "pending",
) -> WorkflowInstance:
    now = datetime.now(UTC)
    return WorkflowInstance(
        id=uuid4(),
        workflow_key="procurement.approval",
        workflow_version="v1",
        domain="procurement",
        source_system="erp",
        source_biz_type="purchase_request",
        source_biz_id="PR-1",
        status=status,
        current_step_key="buyer_confirm",
        owner_role_key=owner_role_key,
        owner_user_id=owner_user_id,
        owner_partner_id=owner_partner_id,
        payload={"requestNo": "PR-1"},
        result={},
        correlation_id="corr-1",
        started_at=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
    )


def _step(
    instance: WorkflowInstance,
    *,
    step_key: str = "buyer_confirm",
    role_key: str | None = "purchase_user",
    assignee_user_id: str | None = None,
    assignee_partner_id: str | None = None,
    status: str = "pending",
) -> WorkflowStep:
    now = datetime.now(UTC)
    return WorkflowStep(
        id=uuid4(),
        workflow_instance_id=instance.id,
        step_key=step_key,
        step_type="approval",
        role_key=role_key,
        assignee_user_id=assignee_user_id,
        assignee_partner_id=assignee_partner_id,
        status=status,
        input_payload={"step": step_key},
        output_payload={},
        error={},
        started_at=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
    )


def test_create_workflow_records_instance_and_steps() -> None:
    factory = _FakeSessionFactory()
    agent_tasks = _FakeAgentTaskService()
    service = WorkflowService(factory, agent_tasks=agent_tasks)  # type: ignore[arg-type]

    result = _run(
        service.create_workflow(
            WorkflowInstanceCreate(
                workflow_key="procurement.approval",
                domain="procurement",
                owner_role_key="purchase_user",
                steps=[
                    WorkflowStepCreate(
                        step_key="buyer_confirm",
                        step_type="approval",
                        role_key="purchase_user",
                    )
                ],
            ),
            access=AgentTaskAccessContext(is_admin=True),
        )
    )

    assert result.workflow_key == "procurement.approval"
    assert result.current_step_key == "buyer_confirm"
    assert len(result.steps) == 1
    assert len(factory.instances) == 1
    assert len(factory.steps) == 1
    assert len(factory.events) == 1
    assert factory.events[0].event_type == "workflow.created"
    assert factory.events[0].to_status == "pending"
    assert len(agent_tasks.upserts) == 1
    projected = agent_tasks.upserts[0]["body"]
    assert projected.domain == "approval"
    assert projected.task_type == "approval_step"
    assert projected.source_system == "agent_workflow"
    assert projected.source_biz_type == "workflow_step"
    assert projected.role_key == "purchase_user"
    assert projected.payload["approval"]["workflowKey"] == "procurement.approval"
    assert agent_tasks.upserts[0]["event_type"] == "workflow.step.projected"


def test_create_workflow_requires_admin_when_access_is_provided() -> None:
    service = WorkflowService(_FakeSessionFactory())  # type: ignore[arg-type]

    with pytest.raises(WorkflowAccessDenied):
        _run(
            service.create_workflow(
                WorkflowInstanceCreate(
                    workflow_key="procurement.approval",
                    domain="procurement",
                ),
                access=AgentTaskAccessContext(allowed_role_keys=("purchase_user",)),
            )
        )


def test_create_workflow_does_not_fail_when_task_projection_fails() -> None:
    factory = _FakeSessionFactory()
    service = WorkflowService(factory, agent_tasks=_FailingAgentTaskService())  # type: ignore[arg-type]

    result = _run(
        service.create_workflow(
            WorkflowInstanceCreate(
                workflow_key="procurement.approval",
                domain="procurement",
                owner_role_key="purchase_user",
                steps=[
                    WorkflowStepCreate(
                        step_key="buyer_confirm",
                        step_type="approval",
                        role_key="purchase_user",
                    )
                ],
            ),
            access=AgentTaskAccessContext(is_admin=True),
        )
    )

    assert result.workflow_key == "procurement.approval"
    assert len(factory.instances) == 1
    assert len(factory.steps) == 1
    assert [event.event_type for event in factory.events] == ["workflow.created"]


def test_create_workflow_continues_projecting_later_steps_after_task_failure() -> None:
    factory = _FakeSessionFactory()
    agent_tasks = _FailFirstAgentTaskService()
    service = WorkflowService(factory, agent_tasks=agent_tasks)  # type: ignore[arg-type]

    _run(
        service.create_workflow(
            WorkflowInstanceCreate(
                workflow_key="procurement.approval",
                domain="procurement",
                owner_role_key="purchase_user",
                steps=[
                    WorkflowStepCreate(
                        step_key="buyer_confirm",
                        step_type="approval",
                        role_key="purchase_user",
                    ),
                    WorkflowStepCreate(
                        step_key="manager_confirm",
                        step_type="approval",
                        role_key="purchase_manager",
                    ),
                ],
            ),
            access=AgentTaskAccessContext(is_admin=True),
        )
    )

    assert agent_tasks.calls == 2
    assert len(agent_tasks.upserts) == 1
    assert agent_tasks.upserts[0]["body"].role_key == "purchase_manager"


def test_supplier_can_only_list_workflows_with_own_partner_step() -> None:
    own = _workflow(owner_role_key="purchase_user")
    other = _workflow(owner_role_key="purchase_user")
    own_step = _step(
        own,
        step_key="supplier_reply",
        role_key="supplier",
        assignee_partner_id="9001",
    )
    other_step = _step(
        other,
        step_key="supplier_reply",
        role_key="supplier",
        assignee_partner_id="9002",
    )
    service = WorkflowService(_FakeSessionFactory([own, other], [own_step, other_step]))  # type: ignore[arg-type]

    result = _run(
        service.list_workflows(
            access=AgentTaskAccessContext(
                is_supplier=True,
                partner_id="9001",
                allowed_role_keys=("supplier",),
            )
        )
    )

    assert [item.id for item in result] == [str(own.id)]


def test_normal_role_can_list_workflows_by_visible_step() -> None:
    buyer = _workflow(owner_role_key="warehouse_user")
    warehouse = _workflow(owner_role_key="warehouse_user")
    buyer_step = _step(buyer, role_key="purchase_user", assignee_user_id="1001")
    warehouse_step = _step(warehouse, role_key="warehouse_user")
    service = WorkflowService(
        _FakeSessionFactory([buyer, warehouse], [buyer_step, warehouse_step])
    )  # type: ignore[arg-type]

    result = _run(
        service.list_workflows(
            access=AgentTaskAccessContext(
                allowed_role_keys=("purchase_user",),
                actor_user_id="1001",
            )
        )
    )

    assert [item.id for item in result] == [str(buyer.id)]


def test_transition_step_updates_step_and_instance_status() -> None:
    instance = _workflow(owner_role_key="purchase_user")
    step = _step(instance, role_key="purchase_user", assignee_user_id="1001")
    factory = _FakeSessionFactory([instance], [step])
    agent_tasks = _FakeAgentTaskService()
    service = WorkflowService(factory, agent_tasks=agent_tasks)  # type: ignore[arg-type]

    result = _run(
        service.transition_step(
            instance.id,
            step.id,
            WorkflowStepTransition(status="approved", output_payload={"ok": True}),
            access=AgentTaskAccessContext(
                allowed_role_keys=("purchase_user",),
                actor_user_id="1001",
                actor_role_key="purchase_user",
            ),
        )
    )

    assert result.current_step_key == "buyer_confirm"
    assert result.status == "done"
    assert result.steps[0].status == "approved"
    assert result.steps[0].output_payload == {"ok": True}
    assert factory.steps[step.id].completed_at is not None
    assert factory.events[-1].event_type == "workflow.step_transitioned"
    assert factory.events[-1].from_status == "pending"
    assert factory.events[-1].to_status == "approved"
    assert factory.events[-1].actor_role_key == "purchase_user"
    assert len(agent_tasks.upserts) == 1
    projected = agent_tasks.upserts[0]["body"]
    assert projected.status == "approved"
    assert projected.source_biz_id == str(step.id)
    assert projected.payload["step"]["output"] == {"ok": True}


def test_transition_step_rejects_supplier_partner_mismatch() -> None:
    instance = _workflow(owner_role_key="purchase_user")
    step = _step(
        instance,
        step_key="supplier_reply",
        role_key="supplier",
        assignee_partner_id="9002",
    )
    service = WorkflowService(_FakeSessionFactory([instance], [step]))  # type: ignore[arg-type]

    with pytest.raises(WorkflowAccessDenied):
        _run(
            service.transition_step(
                instance.id,
                step.id,
                WorkflowStepTransition(status="approved"),
                access=AgentTaskAccessContext(
                    is_supplier=True,
                    partner_id="9001",
                    allowed_role_keys=("supplier",),
                ),
            )
        )


def test_list_and_append_workflow_events() -> None:
    from backend.app.platform.workflows.schemas import WorkflowEventCreate

    instance = _workflow(owner_role_key="purchase_user")
    step = _step(instance, role_key="purchase_user", assignee_user_id="1001")
    service = WorkflowService(_FakeSessionFactory([instance], [step]))  # type: ignore[arg-type]
    access = AgentTaskAccessContext(
        allowed_role_keys=("purchase_user",),
        actor_user_id="1001",
        actor_role_key="purchase_user",
    )

    created = _run(
        service.append_event(
            instance.id,
            WorkflowEventCreate(
                event_type="workflow.note",
                workflow_step_id=str(step.id),
                payload={"note": "ok"},
            ),
            access=access,
        )
    )
    events = _run(service.list_events(instance.id, access=access))

    assert created.event_type == "workflow.note"
    assert created.workflow_step_id == str(step.id)
    assert created.actor_role_key == "purchase_user"
    assert created.payload == {"note": "ok"}
    assert [event.id for event in events] == [created.id]
