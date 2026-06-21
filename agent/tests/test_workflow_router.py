from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.platform.workflows import router as workflow_router_module
from backend.app.platform.workflows.router import (
    add_workflow_step,
    append_workflow_event,
    create_workflow,
    get_workflow,
    list_workflow_events,
    list_workflows,
    transition_workflow_step,
)
from backend.app.platform.workflows.schemas import (
    WorkflowEventCreate,
    WorkflowEventRead,
    WorkflowInstanceCreate,
    WorkflowInstanceRead,
    WorkflowInstanceSummaryRead,
    WorkflowStepCreate,
    WorkflowStepRead,
    WorkflowStepTransition,
)
from backend.app.platform.workflows.service import WorkflowAccessDenied

UTC = timezone.utc


class _FakeWorkflowService:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    async def list_workflows(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self.result

    async def create_workflow(self, body: WorkflowInstanceCreate, **kwargs: Any) -> Any:
        self.calls.append({"body": body, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def get_workflow(self, workflow_id: str, **kwargs: Any) -> Any:
        self.calls.append({"workflow_id": workflow_id, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def list_events(self, workflow_id: str, **kwargs: Any) -> Any:
        self.calls.append({"workflow_id": workflow_id, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def append_event(
        self,
        workflow_id: str,
        body: WorkflowEventCreate,
        **kwargs: Any,
    ) -> Any:
        self.calls.append({"workflow_id": workflow_id, "body": body, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def add_step(self, workflow_id: str, body: WorkflowStepCreate, **kwargs: Any) -> Any:
        self.calls.append({"workflow_id": workflow_id, "body": body, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def transition_step(
        self,
        workflow_id: str,
        step_id: str,
        body: WorkflowStepTransition,
        **kwargs: Any,
    ) -> Any:
        self.calls.append(
            {"workflow_id": workflow_id, "step_id": step_id, "body": body, **kwargs}
        )
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _erp_user(
    *,
    scope_type: str = "purchase",
    role_keys: tuple[str, ...] = ("purchase_user",),
    partner_id: str | None = None,
) -> ErpUserContext:
    return ErpUserContext(
        token="token",
        scope_type=scope_type,
        user_id="1001",
        user_name="agent_user",
        nick_name=None,
        role_keys=role_keys,
        permissions=(),
        partner_id=partner_id,
        partner_name=None,
        dept={},
        site={},
        raw={},
    )


def _summary_read() -> WorkflowInstanceSummaryRead:
    now = datetime.now(UTC)
    return WorkflowInstanceSummaryRead(
        id=str(uuid4()),
        workflow_key="procurement.approval",
        workflow_version="v1",
        domain="procurement",
        source_system="erp",
        source_biz_type="purchase_request",
        source_biz_id="PR-1",
        status="pending",
        current_step_key="buyer_confirm",
        owner_role_key="purchase_user",
        owner_user_id=None,
        owner_partner_id=None,
        payload={},
        result={},
        correlation_id="corr-1",
        started_at=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
    )


def _workflow_read() -> WorkflowInstanceRead:
    summary = _summary_read()
    return WorkflowInstanceRead(**summary.model_dump(), steps=[])


def _step_read(workflow_id: str) -> WorkflowStepRead:
    now = datetime.now(UTC)
    return WorkflowStepRead(
        id=str(uuid4()),
        workflow_instance_id=workflow_id,
        step_key="buyer_confirm",
        step_type="approval",
        role_key="purchase_user",
        assignee_user_id=None,
        assignee_partner_id=None,
        status="pending",
        input_payload={},
        output_payload={},
        error={},
        started_at=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
    )


def _event_read(workflow_id: str) -> WorkflowEventRead:
    return WorkflowEventRead(
        id=str(uuid4()),
        workflow_instance_id=workflow_id,
        workflow_step_id=None,
        event_type="workflow.note",
        actor_role_key="purchase_user",
        actor_user_id="1001",
        from_status=None,
        to_status=None,
        payload={"note": "ok"},
        correlation_id="corr-1",
        created_at=datetime.now(UTC),
    )


def test_router_exposes_workflow_paths() -> None:
    routes = {
        (getattr(route, "path", ""), frozenset(getattr(route, "methods", set()) or set()))
        for route in workflow_router_module.router.routes
    }

    assert ("/api/workflows", frozenset({"GET"})) in routes
    assert ("/api/workflows", frozenset({"POST"})) in routes
    assert ("/api/workflows/{workflow_id}", frozenset({"GET"})) in routes
    assert ("/api/workflows/{workflow_id}/events", frozenset({"GET"})) in routes
    assert ("/api/workflows/{workflow_id}/events", frozenset({"POST"})) in routes
    assert ("/api/workflows/{workflow_id}/steps", frozenset({"POST"})) in routes
    assert (
        "/api/workflows/{workflow_id}/steps/{step_id}/transition",
        frozenset({"POST"}),
    ) in routes


def test_list_workflows_builds_role_access_context() -> None:
    service = _FakeWorkflowService([_summary_read()])

    result = _run(
        list_workflows(
            service=service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
            limit=100,
            offset=0,
        )
    )

    assert len(result) == 1
    access = service.calls[0]["access"]
    assert "purchase_user" in access.allowed_role_keys
    assert access.actor_user_id == "1001"


def test_create_workflow_maps_access_denied_to_403() -> None:
    service = _FakeWorkflowService(WorkflowAccessDenied())

    with pytest.raises(HTTPException) as exc_info:
        _run(
            create_workflow(
                WorkflowInstanceCreate(workflow_key="procurement.approval", domain="procurement"),
                service=service,  # type: ignore[arg-type]
                current_user=SimpleNamespace(id=uuid4(), role="buyer"),  # type: ignore[arg-type]
                erp_user=None,
            )
        )

    assert exc_info.value.status_code == 403


def test_get_workflow_and_step_actions_delegate_to_service() -> None:
    workflow = _workflow_read()
    workflow_service = _FakeWorkflowService(workflow)
    step_service = _FakeWorkflowService(_step_read(workflow.id))

    read = _run(
        get_workflow(
            workflow.id,
            service=workflow_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(scope_type="admin", role_keys=("admin",)),
        )
    )
    step = _run(
        add_workflow_step(
            workflow.id,
            WorkflowStepCreate(
                step_key="buyer_confirm",
                step_type="approval",
                role_key="purchase_user",
            ),
            service=step_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(scope_type="admin", role_keys=("admin",)),
        )
    )
    transitioned = _run(
        transition_workflow_step(
            workflow.id,
            step.id,
            WorkflowStepTransition(status="in_progress"),
            service=workflow_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )

    assert read.id == workflow.id
    assert step.workflow_instance_id == workflow.id
    assert transitioned.id == workflow.id
    assert workflow_service.calls[-1]["body"].status == "in_progress"


def test_workflow_event_routes_delegate_to_service() -> None:
    workflow = _workflow_read()
    event = _event_read(workflow.id)
    service = _FakeWorkflowService([event])
    append_service = _FakeWorkflowService(event)

    events = _run(
        list_workflow_events(
            workflow.id,
            service=service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )
    created = _run(
        append_workflow_event(
            workflow.id,
            WorkflowEventCreate(event_type="workflow.note", payload={"note": "ok"}),
            service=append_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )

    assert events == [event]
    assert created.event_type == "workflow.note"
    assert append_service.calls[0]["body"].payload == {"note": "ok"}
