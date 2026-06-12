from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.agent.skills.scheduling_query import (
    build_scheduling_query_request,
    run_scheduling_query_skill,
)
from backend.app.llm import LLMResponse, MockLLM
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
        title="排产人员常驻会话",
        state={
            "status": "created",
            "roleResidentKey": "production_planner",
            "roleResidentLabel": "排产人员",
            "messages": [],
        },
    )


def _plain_snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="排产人员常驻会话",
        state={
            "status": "created",
            "messages": [],
        },
    )


def test_build_scheduling_query_request_is_read_only() -> None:
    payload = build_scheduling_query_request(
        question="查看 WO202606110001 的零件清单",
        intent="order_parts",
        filters={"orderNo": "WO202606110001"},
    )

    assert payload["intent"] == "order_parts"
    assert payload["filters"] == {"order": "WO202606110001"}
    assert payload["readOnly"] is True


def test_build_scheduling_query_request_combines_mold_and_short_part() -> None:
    payload = build_scheduling_query_request(
        question="模具号：M250238-P4，零件号：UB-07，查询未排产工序",
        intent="part_operations",
        filters={},
    )

    assert payload["intent"] == "part_operations"
    assert payload["filters"]["mold"] == "M250238-P4"
    assert payload["filters"]["part"] == "M250238-P4-UB-07"


def test_build_scheduling_preplan_preview_is_low_risk_write() -> None:
    payload = build_scheduling_query_request(
        question="给 WO202606110001 做预排产",
        intent="preplan_preview",
        filters={},
    )

    assert payload["intent"] == "preplan_preview"
    assert payload["filters"]["order"] == "WO202606110001"
    assert payload["readOnly"] is False
    assert payload["riskLevel"] == "medium"


def test_scheduling_client_maps_operation_part_to_item(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_request(
        self: SchedulingApiClient,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        captured["method"] = method
        captured["path"] = path
        captured["params"] = kwargs.get("params")
        return {"operations": []}

    monkeypatch.setattr(SchedulingApiClient, "_request", fake_request)

    SchedulingApiClient("http://schedule.local").list_operations(
        order="WO202606110001",
        part="M250238-P4-UB-07",
    )

    assert captured == {
        "method": "GET",
        "path": "/scheduling/api/order-scheduling/operations/",
        "params": {
            "order": "WO202606110001",
            "item": "M250238-P4-UB-07",
        },
    }


def test_scheduling_client_calls_preplan_preview_endpoint(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_request(
        self: SchedulingApiClient,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        captured["method"] = method
        captured["path"] = path
        captured["json"] = kwargs.get("json")
        return {"data": {"session": {"session_id": "PP-1"}, "tasks": []}}

    monkeypatch.setattr(SchedulingApiClient, "_request", fake_request)

    SchedulingApiClient("http://schedule.local").preview_preplan(
        {"order": "WO202606110001", "empty": ""},
    )

    assert captured == {
        "method": "POST",
        "path": "/scheduling/api/preplan/preview/",
        "json": {"order": "WO202606110001"},
    }


def test_scheduling_operation_widget_row_uses_pending_status_and_duration_display() -> None:
    service = object.__new__(AgentService)

    row = service._scheduling_query_row(
        "part_operations",
        {
            "sequence": 1,
            "name": "M250238-P4-UB-07 CNC钻孔",
            "type": "time_per",
            "duration_display": "0.65h",
            "business_status": "pending",
        },
    )

    assert row == {
        "sequence": 1,
        "operation": "M250238-P4-UB-07 CNC钻孔",
        "type": "time_per",
        "hours": "0.65h",
        "resource": "-",
        "status": "pending",
    }


def test_run_scheduling_query_skill_calls_orders_endpoint(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_list_orders(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["base_url"] = self.base_url
        captured["token"] = self.token
        captured["params"] = params
        return {
            "orders": [
                {
                    "name": "WO202606110001",
                    "project_code": "M250238",
                    "mold_code": "M250238-P4",
                    "steel_material": "UB-07",
                    "scheduling_status": "pending",
                }
            ]
        }

    monkeypatch.setattr(SchedulingApiClient, "list_orders", fake_list_orders)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="看看待排产工单",
        intent="list_orders",
    )

    assert captured["base_url"] == "http://schedule.local"
    assert captured["token"] == "schedule-token"
    assert captured["params"] == {
        "q": None,
        "status": None,
        "order": None,
        "project": None,
        "mold": None,
    }
    assert result["status"] == "ok"
    assert result["intent"] == "list_orders"
    assert result["rows"][0]["name"] == "WO202606110001"


def test_part_operations_without_part_uses_order_parts(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {"parts": [], "operations": []}

    def fake_list_parts(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["parts"].append(params)
        return {"parts": [{"name": "M250238-P4-UB-07", "description": "上垫板"}]}

    def fake_list_operations(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["operations"].append(params)
        return {
            "operations": [
                {
                    "sequence": 10,
                    "operation": "CNC",
                    "standard_hours": 2.5,
                    "resource": "CNC01",
                }
            ]
        }

    monkeypatch.setattr(SchedulingApiClient, "list_parts", fake_list_parts)
    monkeypatch.setattr(SchedulingApiClient, "list_operations", fake_list_operations)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="",
        question="查看 WO202606110001 的工序工时",
        intent="part_operations",
    )

    assert captured["parts"] == [{"order": "WO202606110001"}]
    assert captured["operations"] == [{"order": "WO202606110001", "part": "M250238-P4-UB-07"}]
    assert result["status"] == "ok"
    assert result["intent"] == "part_operations"
    assert result["rows"][0]["part"] == "M250238-P4-UB-07"
    assert result["rows"][0]["operation"] == "CNC"


def test_run_scheduling_preplan_preview_normalizes_result(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_preview_preplan(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured["payload"] = payload
        return {
            "data": {
                "session": {"session_id": "PP-20260611-001", "order": "WO202606110001"},
                "summary": {"expected_finish": "2026-06-13 18:00"},
                "tasks": [{"sequence": 1, "operation": "CNC", "resource": "CNC01"}],
                "outsource_suggestions": [{"operation": "EDM", "reason": "机台窗口不足"}],
            }
        }

    monkeypatch.setattr(SchedulingApiClient, "preview_preplan", fake_preview_preplan)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="",
        question="给 WO202606110001 做预排产",
        intent="preplan_preview",
    )

    assert captured["payload"]["order"] == "WO202606110001"
    assert captured["payload"]["scope_type"] == "order"
    assert captured["payload"]["part"] is None
    assert captured["payload"]["schedule_mode"] == "backward"
    assert captured["payload"]["solver_mode"] == "enhanced"
    assert captured["payload"]["enable_outsource_suggestion"] is True
    assert result["status"] == "ok"
    assert result["intent"] == "preplan_preview"
    assert result["preplanSessionId"] == "PP-20260611-001"
    assert result["rows"][0]["operation"] == "CNC"
    assert result["outsourceSuggestions"][0]["reason"] == "机台窗口不足"


def test_run_scheduling_preplan_preview_defaults_to_all_orders(monkeypatch: Any) -> None:
    captured: list[dict[str, Any]] = []

    def fake_list_orders(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        return {
            "data": {
                "orders": [
                    {"name": "WO202606110001"},
                    {"gongdan_id": "WO202606110002"},
                ]
            }
        }

    def fake_preview_preplan(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured.append(payload)
        order = str(payload["order"])
        return {
            "data": {
                "session": {"session_id": f"PP-{order[-3:]}", "order": order},
                "tasks": [{"sequence": 1, "operation": "CNC", "resource": "CNC01"}],
                "outsource_suggestions": [{"operation": "EDM", "reason": "机台窗口不足"}],
            }
        }

    monkeypatch.setattr(SchedulingApiClient, "list_orders", fake_list_orders)
    monkeypatch.setattr(SchedulingApiClient, "preview_preplan", fake_preview_preplan)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="",
        question="生成预排产",
        intent="preplan_preview",
    )

    assert [payload["order"] for payload in captured] == ["WO202606110001", "WO202606110002"]
    assert all(payload["scope_type"] == "order" for payload in captured)
    assert all(payload["part"] is None for payload in captured)
    assert all(payload["schedule_mode"] == "backward" for payload in captured)
    assert all(payload["solver_mode"] == "enhanced" for payload in captured)
    assert result["status"] == "ok"
    assert result["summary"]["batch"] is True
    assert result["summary"]["success_count"] == 2
    assert result["summary"]["failure_count"] == 0
    assert result["total"] == 2
    assert result["rows"][0]["order"] == "WO202606110001"
    assert result["outsourceSuggestions"][1]["order_name"] == "WO202606110002"


def test_agent_routes_llm_tool_call_to_scheduling_query() -> None:
    service = object.__new__(AgentService)

    decision = service._decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "scheduling_query",
                    "arguments": '{"query":"查看待排产工单","intent":"list_orders","filters":{}}',
                },
            }
        ],
        "查看待排产工单",
    )

    assert decision.skill_name == "scheduling_query"
    assert decision.query == "查看待排产工单"
    assert decision.payload == {"intent": "list_orders", "filters": {}}


def test_production_planner_preflight_routes_only_explicit_scheduling_queries() -> None:
    service = object.__new__(AgentService)

    decision = service._role_scoped_preflight_route(
        "查看机台排程",
        active_role_key="production_planner",
        reason="test",
    )

    assert decision.skill_name == "scheduling_query"
    assert decision.payload == {"intent": "machine_schedule", "filters": {}}

    work_order_decision = service._role_scoped_preflight_route(
        "看看哪些工单可下达",
        active_role_key="production_planner",
        reason="test",
    )
    assert work_order_decision.skill_name is None

    detail_decision = service._role_scoped_preflight_route(
        "查询 WO202606110001 的零件清单",
        active_role_key="production_planner",
        reason="test",
    )
    assert detail_decision.skill_name is None
    assert service._fallback_has_procurement_query_intent("查询 WO202606110001 的零件清单") is False

    greeting = service._role_scoped_preflight_route(
        "你好",
        active_role_key="production_planner",
        reason="test",
    )
    assert greeting.skill_name is None


def test_agent_handles_scheduling_query_with_widget(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "scheduling_query",
                            "arguments": '{"query":"查看待排产工单","intent":"list_orders","filters":{}}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )
    captured: dict[str, Any] = {}

    def fake_settings() -> SimpleNamespace:
        return SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
        )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "list_orders",
            "request": {"filters": {}},
            "rows": [
                {
                    "name": "WO202606110001",
                    "project_code": "M250238",
                    "mold_code": "M250238-P4",
                    "steel_material": "UB-07",
                    "priority": 3,
                    "due": "2026-06-11 20:18:37",
                    "scheduling_status": "pending",
                }
            ],
            "total": 1,
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.get_settings", fake_settings)
    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看待排产工单",
            bearer_token="erp-token",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.list_orders"
    assert captured["base_url"] == "http://schedule.local"
    assert captured["token"] == "schedule-token"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert assistant_events
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.list_orders"
    assert message["uiActions"][0]["riskLevel"] == "low"


def test_agent_handles_scheduling_preplan_with_widget_and_interaction(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text="{}",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    def fake_settings() -> SimpleNamespace:
        return SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=180.0,
        )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "preplan_preview",
            "request": {"filters": {"order": "WO202606110001"}},
            "rows": [{"sequence": 1, "operation": "CNC", "resource": "CNC01"}],
            "total": 1,
            "session": {"session_id": "PP-20260611-001", "order": "WO202606110001"},
            "preplanSessionId": "PP-20260611-001",
            "summary": {"expected_finish": "2026-06-13 18:00"},
            "outsourceSuggestions": [{"operation": "EDM", "reason": "机台窗口不足"}],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.get_settings", fake_settings)
    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="给 WO202606110001 做预排产",
            bearer_token="erp-token",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.preplan_preview"
    assert captured["intent"] == "preplan_preview"
    assert captured["timeout"] == 180.0
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.preplan.preview"
    assert message["interaction"]["actionType"] == "scheduling.preplan.select"
    assert service.session_state.snapshot.state["scheduling_preplan"]["sessionId"] == "PP-20260611-001"


def test_production_planner_explicit_scheduling_message_bypasses_llm_router(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not answer directly"}',
                parsed_text="should not answer directly",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="",
            scheduling_timeout_seconds=15.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "machine_schedule",
            "request": {"filters": {}},
            "rows": [],
            "total": 0,
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看机台排程",
            actor_role="dev",
        )
    )

    assert response.decision == "scheduling.query.machine_schedule"
    assert captured["question"] == "查看机台排程"


def test_production_planner_combines_mold_and_short_part_before_query(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not be used"}',
                parsed_text="should not be used",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="",
            scheduling_timeout_seconds=15.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "part_operations",
            "request": {"filters": kwargs["filters"]},
            "rows": [
                {
                    "name": "M250238-P4-UB-07 CNC钻孔",
                    "item_id": "M250238-P4-UB-07",
                    "sequence": 1,
                    "business_status": "pending",
                    "duration_display": "0.65h",
                }
            ],
            "total": 1,
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="模具号：M250238-P4，零件号：UB-07，查询未排产工序",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.part_operations"
    assert captured["intent"] == "part_operations"
    assert captured["filters"]["mold"] == "M250238-P4"
    assert captured["filters"]["part"] == "M250238-P4-UB-07"


def test_production_planner_asks_for_part_when_only_mold_for_operations() -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not be used"}',
                parsed_text="should not be used",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="模具号：M250238-P4，查询未排产工序",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.missing_part"
    context = service.session_state.snapshot.state["scheduling_context"]
    assert context["pendingIntent"] == "part_operations"
    assert context["lastMold"] == "M250238-P4"


def test_production_planner_short_part_reply_continues_pending_operation_query(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            **snapshot.state,
            "scheduling_context": {
                "pendingIntent": "part_operations",
                "lastMold": "M250238-P4",
            },
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not be used"}',
                parsed_text="should not be used",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="",
            scheduling_timeout_seconds=15.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "part_operations",
            "request": {"filters": kwargs["filters"]},
            "rows": [
                {
                    "name": "M250238-P4-UB-07 CNC钻孔",
                    "item_id": "M250238-P4-UB-07",
                    "sequence": 1,
                    "business_status": "pending",
                    "duration_display": "0.65h",
                }
            ],
            "total": 1,
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="UB-07",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.part_operations"
    assert captured["filters"]["mold"] == "M250238-P4"
    assert captured["filters"]["part"] == "M250238-P4-UB-07"


def test_message_active_role_key_forces_scheduling_domain(monkeypatch: Any) -> None:
    snapshot = _plain_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not be used"}',
                parsed_text="should not be used",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    def fake_settings() -> SimpleNamespace:
        return SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="",
            scheduling_timeout_seconds=15.0,
        )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "machine_schedule",
            "request": {"filters": {}},
            "rows": [],
            "total": 0,
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.get_settings", fake_settings)
    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看机台排程",
            actor_role="dev",
            active_role_key="production_planner",
        )
    )

    assert response.decision == "scheduling.query.machine_schedule"
    assert captured["question"] == "查看机台排程"
    assert service.session_state.snapshot.state["roleContextKey"] == "production_planner"


def test_scheduling_title_forces_scheduling_domain_without_role_param(monkeypatch: Any) -> None:
    snapshot = _plain_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"should not be used"}',
                parsed_text="should not be used",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            scheduling_base_url="http://schedule.local",
            scheduling_api_token="",
            scheduling_timeout_seconds=15.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "machine_schedule",
            "request": {"filters": {}},
            "rows": [],
            "total": 0,
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看机台排程",
            actor_role="dev",
        )
    )

    assert response.decision == "scheduling.query.machine_schedule"
    assert captured["question"] == "查看机台排程"
    assert service.session_state.snapshot.state["roleContextKey"] == "production_planner"
