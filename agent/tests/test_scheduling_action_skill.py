from __future__ import annotations

import asyncio
import importlib
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import httpx
import pytest

from backend.app.agent.service import AgentService
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.scheduling.client import SchedulingApiClient


class _FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot

    async def get_session(self, _session_id: str) -> SessionSnapshot:
        return self.snapshot

    async def patch_state(self, _session_id: str, patch: dict[str, Any]) -> None:
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )


class _FakeEventBus:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> Any:
        self.events.append(event)
        return event


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _planner_snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="production planner session",
        state={
            "status": "created",
            "roleResidentKey": "production_planner",
            "roleResidentLabel": "production planner",
            "messages": [],
            "scheduling_preplan": {
                "sessionId": "PP-20260611-001",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "summary": {"expected_finish": "2026-06-13 18:00"},
                "tasks": [{"sequence": 1, "operation": "CNC", "resource": "CNC01"}],
                "outsourceSuggestions": [],
            },
        },
    )


def _scheduling_action_module() -> Any:
    try:
        return importlib.import_module("backend.app.agent.skills.scheduling_action")
    except ModuleNotFoundError as exc:  # pragma: no cover - failure path documents missing phase-4 module
        pytest.fail(
            "Phase 4 requires backend.app.agent.skills.scheduling_action with "
            "run_scheduling_action_skill()."
        )
        raise exc


@pytest.mark.parametrize(
    ("method_name", "expected_path", "payload"),
    [
        (
            "run_order_action",
            "/scheduling/api/order-scheduling/action/",
            {"order": "WO202606110001", "part": "M250238-P4-UB-07", "action": "run"},
        ),
        (
            "run_batch_action",
            "/scheduling/api/order-scheduling/batch-action/",
            {"orders": ["WO202606110001", "WO202606110002"], "action": "run"},
        ),
        (
            "outsource_operation",
            "/scheduling/api/machine-schedule/outsource/",
            {"operationId": "OP-1", "supplierId": "SUP-1", "reason": "capacity"},
        ),
        (
            "apply_route_adjustment",
            "/scheduling/api/route-adjustment/apply/",
            {
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operationId": "OP-1",
                "targetResource": "MC-02",
            },
        ),
        (
            "move_gantt_item",
            "/scheduling/api/gantt/move/",
            {"ganttItemId": "G-1", "targetStart": "2026-06-13T08:00:00+08:00"},
        ),
        (
            "report_exception",
            "/scheduling/api/exceptions/",
            {"machine": "CNC04", "durationHours": 2, "reason": "故障"},
        ),
        (
            "schedule_urgent_order",
            "/scheduling/api/urgent-order/schedule/",
            {"order": "WO202606120001", "reason": "客户急单"},
        ),
    ],
)
def test_scheduling_client_write_methods_pass_idempotency_key(
    monkeypatch: Any,
    method_name: str,
    expected_path: str,
    payload: dict[str, Any],
) -> None:
    captured: dict[str, Any] = {}

    class FakeHttpClient:
        def __init__(self, **kwargs: Any) -> None:
            captured["base_url"] = str(kwargs.get("base_url"))
            captured["timeout"] = kwargs.get("timeout")

        def __enter__(self) -> "FakeHttpClient":
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
            captured["method"] = method
            captured["path"] = path
            captured["json"] = kwargs.get("json")
            captured["headers"] = kwargs.get("headers")
            return httpx.Response(200, json={"status": "ok", "result": {"accepted": True}})

    monkeypatch.setattr(httpx, "Client", FakeHttpClient)

    client = SchedulingApiClient("http://schedule.local")
    write_method = getattr(client, method_name)
    result = write_method(payload, idempotency_key="idem-phase4-001")

    assert result["status"] == "ok"
    assert captured["base_url"] == "http://schedule.local"
    assert captured["timeout"] == 60.0
    assert captured["method"] == "POST"
    assert captured["path"] == expected_path
    assert captured["json"] == payload
    assert captured["headers"]["Idempotency-Key"] == "idem-phase4-001"
    assert captured["headers"]["x-idempotency-key"] == "idem-phase4-001"
    assert captured["headers"]["x-correlation-id"]
    assert captured["headers"]["x-trace-id"] == captured["headers"]["x-correlation-id"]
    assert captured == {
        "base_url": "http://schedule.local",
        "timeout": 60.0,
        "method": "POST",
        "path": expected_path,
        "json": payload,
        "headers": captured["headers"],
    }


def test_scheduling_action_requires_confirmation_before_write(monkeypatch: Any) -> None:
    module = _scheduling_action_module()
    calls: list[dict[str, Any]] = []

    def fail_write(*args: Any, **kwargs: Any) -> dict[str, Any]:
        calls.append({"args": args, "kwargs": kwargs})
        raise AssertionError("unconfirmed scheduling action must not call write client")

    monkeypatch.setattr(SchedulingApiClient, "run_order_action", fail_write, raising=False)

    result = module.run_scheduling_action_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        action="formal_schedule_part",
        payload={
            "order": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "action": "run",
            "preplanSessionId": "PP-20260611-001",
            "confirmed": False,
            "idempotencyKey": "schedule:formal:WO202606110001:M250238-P4-UB-07",
        },
    )

    assert calls == []
    assert result["status"] != "ok"
    assert result["action"] == "formal_schedule_part"
    assert result["request"]["confirmed"] is False
    assert result["idempotencyKey"] == "schedule:formal:WO202606110001:M250238-P4-UB-07"
    assert any(error["field"] == "confirmed" for error in result["errors"])


@pytest.mark.parametrize(
    ("action", "client_method", "payload", "idempotency_key"),
    [
        (
            "formal_schedule_part",
            "run_order_action",
            {
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "action": "run",
            },
            "schedule:formal:WO202606110001:M250238-P4-UB-07",
        ),
        (
            "formal_schedule_batch",
            "run_batch_action",
            {
                "orders": ["WO202606110001", "WO202606110002"],
                "action": "run",
            },
            "schedule:batch:WO202606110001:WO202606110002",
        ),
        (
            "outsource_operation",
            "outsource_operation",
            {
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operationId": "OP-1",
                "supplierId": "SUP-1",
                "reason": "capacity",
            },
            "schedule:outsource:OP-1:SUP-1",
        ),
        (
            "apply_route_adjustment",
            "apply_route_adjustment",
            {
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operationId": "OP-1",
                "targetResource": "MC-02",
            },
            "schedule:route:OP-1:MC-02",
        ),
        (
            "move_gantt_item",
            "move_gantt_item",
            {
                "ganttItemId": "G-1",
                "targetStart": "2026-06-13T08:00:00+08:00",
            },
            "schedule:gantt:G-1:20260613T080000",
        ),
        (
            "create_exception",
            "report_exception",
            {
                "machine": "CNC04",
                "durationHours": 2,
                "reason": "故障",
            },
            "schedule:exception:CNC04:20260613",
        ),
        (
            "schedule_urgent_order",
            "schedule_urgent_order",
            {
                "order": "WO202606120001",
                "reason": "客户急单",
            },
            "schedule:urgent:WO202606120001",
        ),
    ],
)
def test_scheduling_action_confirmed_dispatches_to_write_client(
    monkeypatch: Any,
    action: str,
    client_method: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> None:
    module = _scheduling_action_module()
    captured: list[dict[str, Any]] = []

    def fake_write(
        self: SchedulingApiClient,
        write_payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        captured.append(
            {
                "base_url": self.base_url,
                "token": self.token,
                "payload": write_payload,
                "idempotency_key": idempotency_key,
            }
        )
        return {"status": "ok", "result": {"accepted": True, "action": action}}

    monkeypatch.setattr(SchedulingApiClient, client_method, fake_write, raising=False)

    result = module.run_scheduling_action_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        action=action,
        payload={**payload, "confirmed": True, "idempotencyKey": idempotency_key},
    )

    expected_payload = dict(payload)
    if action == "apply_route_adjustment":
        expected_payload["work_id"] = "WO202606110001"
        expected_payload["workId"] = "WO202606110001"
    assert captured == [
        {
            "base_url": "http://schedule.local",
            "token": "schedule-token",
            "payload": expected_payload,
            "idempotency_key": idempotency_key,
        }
    ]
    assert result["status"] == "ok"
    assert result["action"] == action
    assert result["idempotencyKey"] == idempotency_key
    assert result["raw"]["result"]["accepted"] is True


def test_scheduling_action_order_only_auto_selects_part_before_write(monkeypatch: Any) -> None:
    module = _scheduling_action_module()
    captured: dict[str, Any] = {}

    def fake_list_parts(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["list_parts"] = params
        return {
            "parts": [
                {"name": "M250238-P4-LB-01", "scheduling_status": "scheduled", "unscheduled_count": 0},
                {"name": "M250238-P4-UB-07", "scheduling_status": "pending", "unscheduled_count": 2},
            ]
        }

    def fake_write(
        self: SchedulingApiClient,
        write_payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        captured["write"] = {
            "payload": write_payload,
            "idempotency_key": idempotency_key,
        }
        return {"status": "ok", "rows": [{"order": write_payload["order"], "part": write_payload["part"]}]}

    monkeypatch.setattr(SchedulingApiClient, "list_parts", fake_list_parts, raising=False)
    monkeypatch.setattr(SchedulingApiClient, "run_order_action", fake_write, raising=False)

    result = module.run_scheduling_action_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        action="formal_schedule_part",
        payload={
            "order": "WO202606110001",
            "action": "run",
            "confirmed": True,
            "idempotencyKey": "schedule:formal:WO202606110001",
        },
    )

    assert captured["list_parts"] == {"order": "WO202606110001"}
    assert captured["write"] == {
        "payload": {"order": "WO202606110001", "action": "run", "part": "M250238-P4-UB-07"},
        "idempotency_key": "schedule:formal:WO202606110001",
    }
    assert result["status"] == "ok"


def test_scheduling_batch_pending_scope_fetches_orders_before_write(monkeypatch: Any) -> None:
    module = _scheduling_action_module()
    captured: dict[str, Any] = {}

    def fake_list_orders(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["list_orders"] = params
        return {
            "orders": [
                {"name": "WO202606120001", "scheduling_status": "pending"},
                {"name": "WO202606120002", "scheduling_status": "pending"},
                {"name": "WO202606120003", "scheduling_status": "pending"},
            ]
        }

    def fake_write(
        self: SchedulingApiClient,
        write_payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        captured["write"] = {
            "payload": write_payload,
            "idempotency_key": idempotency_key,
        }
        return {"status": "ok", "rows": [{"order": item} for item in write_payload["orders"]]}

    monkeypatch.setattr(SchedulingApiClient, "list_orders", fake_list_orders, raising=False)
    monkeypatch.setattr(SchedulingApiClient, "run_batch_action", fake_write, raising=False)

    result = module.run_scheduling_action_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        action="formal_schedule_batch",
        payload={
            "batchScope": "pending_orders",
            "status": "pending",
            "action": "run",
            "confirmed": True,
            "idempotencyKey": "schedule:batch:pending",
        },
    )

    assert captured["list_orders"] == {"status": "pending"}
    assert captured["write"] == {
        "payload": {
            "orders": ["WO202606120001", "WO202606120002", "WO202606120003"],
            "action": "run",
        },
        "idempotency_key": "schedule:batch:pending",
    }
    assert result["status"] == "ok"


def test_agent_scheduling_interaction_unconfirmed_returns_confirmation_card(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    calls: list[dict[str, Any]] = []

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        raise AssertionError("unconfirmed interaction must not execute scheduling write action")

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-phase4-unconfirmed",
            payload={
                "actionType": "scheduling.formal_schedule.confirm",
                "confirmed": False,
                "values": {
                    "order": "WO202606110001",
                    "part": "M250238-P4-UB-07",
                    "action": "run",
                    "idempotencyKey": "schedule:formal:WO202606110001:M250238-P4-UB-07",
                },
            },
        )
    )

    assert calls == []
    assert response.decision == "scheduling.action.confirmation_required"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    message = assistant_events[-1].payload
    assert message["interaction"]["type"] == "approval"
    assert message["interaction"]["actionType"] == "scheduling.formal_schedule.confirm"
    assert message["interaction"]["riskLevel"] == "high"
    pending = service.session_state.snapshot.state["scheduling_pending_confirmation"]
    assert pending["action"] == "formal_schedule_part"
    assert pending["idempotencyKey"] == "schedule:formal:WO202606110001:M250238-P4-UB-07"


def test_route_adjustment_action_normalizes_order_to_work_id(monkeypatch: Any) -> None:
    module = _scheduling_action_module()
    captured: dict[str, Any] = {}

    def fake_apply_route_adjustment(
        self: SchedulingApiClient,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        captured["payload"] = payload
        captured["idempotency_key"] = idempotency_key
        return {"status": "ok", "rows": [{"applied": True}]}

    monkeypatch.setattr(SchedulingApiClient, "apply_route_adjustment", fake_apply_route_adjustment)

    result = module.run_scheduling_action_skill(
        action="apply_route_adjustment",
        base_url="http://schedule.local",
        token="schedule-token",
        confirmed=True,
        idempotency_key="schedule:route:WO202606110001:OP-1:HT-02",
        payload={
            "order": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "operationId": "OP-1",
            "targetResource": "HT-02",
        },
    )

    assert result["status"] == "ok"
    assert captured["payload"]["work_id"] == "WO202606110001"
    assert captured["payload"]["operationId"] == "OP-1"
    assert captured["payload"]["targetResource"] == "HT-02"


def test_route_adjustment_scope_accepts_work_id_alias() -> None:
    snapshot = _planner_snapshot()
    service = AgentService(_FakeSessionState(snapshot), _FakeEventBus())

    missing = service._scheduling_missing_action_scope(
        "apply_route_adjustment",
        {
            "work_id": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "operation": "热处理",
            "targetResource": "HT-02",
        },
    )

    assert missing == []


def test_agent_direct_formal_schedule_text_returns_confirmation_card_without_preplan(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            "status": "created",
            "roleResidentKey": "production_planner",
            "roleResidentLabel": "production planner",
            "messages": [],
        },
    )
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        raise AssertionError("direct formal scheduling text must require confirmation before write")

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)
    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )
    monkeypatch.setattr(
        SchedulingApiClient,
        "list_parts",
        lambda self, **params: {
            "parts": [
                {"name": "M250238-P4-LB-01", "scheduling_status": "scheduled", "unscheduled_count": 0},
                {"name": "M250238-P4-UB-07", "scheduling_status": "pending", "unscheduled_count": 3},
            ]
        },
        raising=False,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            trace_id="trace-direct-formal",
            content="给 WO202606110001 做正式排产",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.action.confirmation_required"
    pending = service.session_state.snapshot.state["scheduling_pending_confirmation"]
    assert pending["action"] == "formal_schedule_part"
    assert pending["payload"]["order"] == "WO202606110001"
    assert pending["payload"]["part"] == "M250238-P4-UB-07"
    assert pending["payload"]["autoSelectedPart"] == "M250238-P4-UB-07"
    assert pending["payload"]["action"] == "run"
    assert "preplanSessionId" not in pending["payload"]


def test_agent_confirmed_formal_schedule_accepts_order_only(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    monkeypatch.setattr(
        SchedulingApiClient,
        "list_parts",
        lambda self, **params: {"parts": [{"name": "M250238-P4-UB-07", "scheduling_status": "pending"}]},
        raising=False,
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "formal_schedule_part",
            "confirmed": True,
            "rows": [{"order": "WO202606110001", "status": "scheduled"}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-phase4-confirmed-order-only",
            payload={
                "actionType": "scheduling.formal_schedule.confirm",
                "confirmed": True,
                "values": {
                    "order": "WO202606110001",
                    "action": "run",
                    "idempotencyKey": "schedule:formal:WO202606110001",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_part"
    assert captured["action"] == "formal_schedule_part"
    assert captured["payload"]["order"] == "WO202606110001"
    assert captured["payload"]["action"] == "run"
    assert captured["payload"]["part"] == "M250238-P4-UB-07"
    assert captured["payload"]["idempotencyKey"] == "schedule:formal:WO202606110001"
    assert captured["idempotency_key"] == "schedule:formal:WO202606110001"


def test_agent_confirmed_batch_schedule_pending_scope_fetches_orders(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    monkeypatch.setattr(
        SchedulingApiClient,
        "list_orders",
        lambda self, **params: {
            "orders": [
                {"name": "WO202606120001", "scheduling_status": "pending"},
                {"name": "WO202606120002", "scheduling_status": "pending"},
                {"name": "WO202606120003", "scheduling_status": "pending"},
            ]
        },
        raising=False,
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "formal_schedule_batch",
            "confirmed": True,
            "rows": [{"order": item, "status": "scheduled"} for item in kwargs["payload"]["orders"]],
            "total": 3,
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-phase4-confirmed-batch-pending",
            payload={
                "actionType": "scheduling.batch_schedule.confirm",
                "confirmed": True,
                "values": {
                    "batchScope": "pending_orders",
                    "status": "pending",
                    "action": "run",
                    "idempotencyKey": "schedule:batch:pending",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_batch"
    assert captured["action"] == "formal_schedule_batch"
    assert captured["payload"]["orders"] == [
        "WO202606120001",
        "WO202606120002",
        "WO202606120003",
    ]
    assert captured["payload"]["action"] == "run"
    assert captured["payload"]["idempotencyKey"] == "schedule:batch:pending"
    assert captured["idempotency_key"] == "schedule:batch:pending"


def test_agent_batch_schedule_widget_uses_normalized_rows_and_summary(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "action": "formal_schedule_batch",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "request": {"orders": {"count": 2, "hash": "orders-hash"}},
            "rows": [
                {"order": "WO202606120001", "status": "scheduled"},
                {"order": "WO202606120002", "status": "scheduled"},
            ],
            "total": 2,
            "raw": {"status": "ok"},
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-batch-widget-normalized",
            payload={
                "actionType": "scheduling.batch_schedule.confirm",
                "confirmed": True,
                "values": {
                    "orders": ["WO202606120001", "WO202606120002"],
                    "action": "run",
                    "idempotencyKey": "schedule:batch:normalized",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_batch"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    widget = assistant_events[-1].payload["widgets"][0]
    assert widget["stats"][0]["value"] == 2
    assert widget["stats"][1]["value"] == 2
    assert widget["sections"][0]["rows"] == [
        {"target": "WO202606120001", "type": "工单", "status": "scheduled"},
        {"target": "WO202606120002", "type": "工单", "status": "scheduled"},
    ]


def test_agent_preplan_selection_can_start_formal_schedule_confirmation(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        raise AssertionError("preplan selection must still require explicit confirmation before write")

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-preplan-formal",
            payload={
                "actionType": "scheduling.preplan.select",
                "selectedValue": "formal_schedule",
                "values": {
                    "order": "WO202606110001",
                    "part": "M250238-P4-UB-07",
                    "preplanSessionId": "PP-20260611-001",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.confirmation_required"
    pending = service.session_state.snapshot.state["scheduling_pending_confirmation"]
    assert pending["action"] == "formal_schedule_part"
    assert pending["payload"]["order"] == "WO202606110001"
    assert pending["payload"]["part"] == "M250238-P4-UB-07"
    assert pending["payload"]["preplanSessionId"] == "PP-20260611-001"


def test_agent_scheduling_interaction_confirmed_returns_result_card(
    monkeypatch: Any,
) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "formal_schedule_part",
            "confirmed": True,
            "result": {
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "scheduled_count": 12,
            },
            "rows": [{"sequence": 1, "operation": "CNC", "resource": "CNC01"}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-phase4-confirmed",
            payload={
                "actionType": "scheduling.formal_schedule.confirm",
                "confirmed": True,
                "values": {
                    "order": "WO202606110001",
                    "part": "M250238-P4-UB-07",
                    "action": "run",
                    "idempotencyKey": "schedule:formal:WO202606110001:M250238-P4-UB-07",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_part"
    assert captured["base_url"] == "http://schedule.local"
    assert captured["token"] == "schedule-token"
    assert captured["action"] == "formal_schedule_part"
    assert captured["confirmed"] is True
    assert captured["idempotency_key"] == "schedule:formal:WO202606110001:M250238-P4-UB-07"
    assert captured["payload"]["order"] == "WO202606110001"
    assert captured["payload"]["part"] == "M250238-P4-UB-07"
    assert captured["payload"]["action"] == "run"
    assert (
        captured["payload"]["idempotencyKey"]
        == "schedule:formal:WO202606110001:M250238-P4-UB-07"
    )
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.formal.result"
    assert message["widgets"][0]["sections"][0]["rows"][0]["operation"] == "CNC"


def test_agent_urgent_order_interaction_confirmed_dispatches_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "schedule_urgent_order",
            "result": {"order": "WO202606120001", "scheduled_count": 1},
            "rows": [{"order": "WO202606120001", "status": "scheduled"}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-urgent-confirmed",
            payload={
                "actionType": "scheduling.urgent.schedule.confirm",
                "confirmed": True,
                "values": {
                    "order": "WO202606120001",
                    "reason": "客户急单",
                    "idempotencyKey": "schedule:urgent:WO202606120001",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.schedule_urgent_order"
    assert captured["action"] == "schedule_urgent_order"
    assert captured["payload"]["order"] == "WO202606120001"
    assert captured["payload"]["reason"] == "客户急单"
    assert captured["idempotency_key"] == "schedule:urgent:WO202606120001"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert assistant_events[-1].payload["widgets"][0]["type"] == "scheduling.urgent.result"


def test_agent_exception_interaction_confirmed_dispatches_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        ),
    )

    def fake_action(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "create_exception",
            "result": {"machine": "CNC04", "status": "open"},
            "rows": [{"machine": "CNC04", "status": "open", "reason": "故障"}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_action_skill", fake_action, raising=False)

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            trace_id="trace-exception-confirmed",
            payload={
                "actionType": "scheduling.exception.create.confirm",
                "confirmed": True,
                "values": {
                    "machine": "CNC04",
                    "durationHours": 2,
                    "reason": "故障",
                    "idempotencyKey": "schedule:exception:CNC04:20260613",
                },
            },
        )
    )

    assert response.decision == "scheduling.action.create_exception"
    assert captured["action"] == "create_exception"
    assert captured["payload"]["machine"] == "CNC04"
    assert captured["payload"]["durationHours"] == 2
    assert captured["idempotency_key"] == "schedule:exception:CNC04:20260613"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert assistant_events[-1].payload["widgets"][0]["type"] == "scheduling.exception.result"


def test_production_planner_exception_handling_text_does_not_query_orders(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(_FakeSessionState(snapshot), event_bus)

    def fake_query(**kwargs: Any) -> dict[str, Any]:
        raise AssertionError("异常处理 should not fall back to order query")

    monkeypatch.setattr("backend.app.agent.service.run_scheduling_query_skill", fake_query, raising=False)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="异常处理",
            trace_id="trace-exception-text",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.action.create_exception.missing_scope"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert "machine" in assistant_events[-1].payload["content"]
