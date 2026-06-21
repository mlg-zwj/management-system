from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.platform.tasks import router as task_router_module
from backend.app.platform.tasks.router import (
    append_agent_task_event,
    get_agent_task,
    list_agent_tasks,
    transition_agent_task,
)
from backend.app.platform.tasks.schemas import (
    AgentTaskEventCreate,
    AgentTaskEventRead,
    AgentTaskRead,
    AgentTaskTransition,
)
from backend.app.platform.tasks.service import AgentTaskAccessDenied

UTC = timezone.utc


class _FakeTaskService:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    async def list_tasks(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self.result

    async def get_task(self, task_id: str, **kwargs: Any) -> Any:
        self.calls.append({"task_id": task_id, **kwargs})
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def append_event(self, task_id: str, body: AgentTaskEventCreate, **kwargs: Any) -> Any:
        self.calls.append({"task_id": task_id, "body": body, **kwargs})
        return self.result

    async def transition_task(self, task_id: str, body: AgentTaskTransition, **kwargs: Any) -> Any:
        self.calls.append({"task_id": task_id, "body": body, **kwargs})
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


def _task_read() -> AgentTaskRead:
    now = datetime.now(UTC)
    return AgentTaskRead(
        id=str(uuid4()),
        domain="procurement",
        task_type="purchase_decision",
        source_system="erp",
        source_biz_type="purchase_request",
        source_biz_id="PR-1",
        role_key="purchase_user",
        assignee_user_id=None,
        assignee_partner_id=None,
        status="pending",
        priority=0,
        title="采购任务",
        summary=None,
        payload={},
        version=1,
        correlation_id="corr-1",
        due_at=None,
        created_at=now,
        updated_at=now,
    )


def _event_read(task_id: str) -> AgentTaskEventRead:
    return AgentTaskEventRead(
        id=str(uuid4()),
        task_id=task_id,
        event_type="note",
        actor_role_key="purchase_user",
        actor_user_id="1001",
        from_status=None,
        to_status=None,
        payload={"note": "ok"},
        correlation_id="corr-1",
        created_at=datetime.now(UTC),
    )


def test_router_exposes_agent_task_paths() -> None:
    routes = {
        (getattr(route, "path", ""), frozenset(getattr(route, "methods", set()) or set()))
        for route in task_router_module.router.routes
    }

    assert ("/api/tasks", frozenset({"GET"})) in routes
    assert ("/api/tasks/{task_id}", frozenset({"GET"})) in routes
    assert ("/api/tasks/{task_id}/events", frozenset({"POST"})) in routes
    assert ("/api/tasks/{task_id}/transition", frozenset({"POST"})) in routes


def test_list_tasks_builds_purchase_role_access_context() -> None:
    service = _FakeTaskService([_task_read()])

    result = _run(
        list_agent_tasks(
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
    assert access.actor_role_key == "purchase_user"


def test_supplier_access_context_keeps_partner_id() -> None:
    service = _FakeTaskService([])

    _run(
        list_agent_tasks(
            service=service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(scope_type="supplier", role_keys=("supplier",), partner_id="9001"),
            limit=100,
            offset=0,
        )
    )

    access = service.calls[0]["access"]
    assert access.is_supplier is True
    assert access.partner_id == "9001"
    assert access.allowed_role_keys == ("supplier",)


def test_local_auth_user_uses_role_resident_mapping() -> None:
    service = _FakeTaskService([])
    current_user = SimpleNamespace(id=uuid4(), role="buyer")

    _run(
        list_agent_tasks(
            service=service,  # type: ignore[arg-type]
            current_user=current_user,  # type: ignore[arg-type]
            erp_user=None,
            limit=100,
            offset=0,
        )
    )

    access = service.calls[0]["access"]
    assert access.allowed_role_keys == ("purchase_user",)


def test_local_auth_supplier_does_not_become_role_pool_viewer() -> None:
    service = _FakeTaskService([])
    current_user = SimpleNamespace(id=uuid4(), role="supplier")

    _run(
        list_agent_tasks(
            service=service,  # type: ignore[arg-type]
            current_user=current_user,  # type: ignore[arg-type]
            erp_user=None,
            limit=100,
            offset=0,
        )
    )

    access = service.calls[0]["access"]
    assert access.is_supplier is True
    assert access.partner_id is None
    assert access.allowed_role_keys == ("supplier",)


def test_get_task_maps_access_denied_to_403() -> None:
    service = _FakeTaskService(AgentTaskAccessDenied())

    with pytest.raises(HTTPException) as exc_info:
        _run(
            get_agent_task(
                "task-1",
                service=service,  # type: ignore[arg-type]
                current_user=None,
                erp_user=_erp_user(),
            )
        )

    assert exc_info.value.status_code == 403


def test_append_event_and_transition_delegate_to_service() -> None:
    task = _task_read()
    event_service = _FakeTaskService(_event_read(task.id))
    transition_service = _FakeTaskService(task)

    event = _run(
        append_agent_task_event(
            task.id,
            AgentTaskEventCreate(event_type="note", payload={"note": "ok"}),
            service=event_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )
    transitioned = _run(
        transition_agent_task(
            task.id,
            AgentTaskTransition(status="in_progress"),
            service=transition_service,  # type: ignore[arg-type]
            current_user=None,
            erp_user=_erp_user(),
        )
    )

    assert event.event_type == "note"
    assert event_service.calls[0]["body"].payload == {"note": "ok"}
    assert transitioned.id == task.id
    assert transition_service.calls[0]["body"].status == "in_progress"
