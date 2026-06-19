from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.service import AgentService
from backend.app.agent.skills.scheduling_query import (
    build_scheduling_query_request,
    run_scheduling_query_skill,
)
from backend.app.llm import LLMResponse, MockLLM
from backend.app.modules.procurement.adapters import query_intent as procurement_query_intent
from backend.app.modules.scheduling.adapters import query_intent as scheduling_query_intent
from backend.app.modules.scheduling.adapters import query_presentation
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


def test_build_scheduling_request_infers_schedule_action_as_preplan_preview() -> None:
    payload = build_scheduling_query_request(
        question="WO202606120004\n这个工单进行排产",
        filters={},
    )

    assert payload["intent"] == "preplan_preview"
    assert payload["filters"]["order"] == "WO202606120004"
    assert payload["readOnly"] is False
    assert payload["riskLevel"] == "medium"


def test_build_scheduling_query_request_accepts_urgent_order_code() -> None:
    payload = build_scheduling_query_request(
        question="12321-D01 operations",
        intent="part_operations",
        filters={},
    )

    assert payload["intent"] == "part_operations"
    assert payload["filters"]["order"] == "12321-D01"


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
    row = query_presentation.scheduling_query_row(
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
        "order": "-",
        "sequence": 1,
        "operation": "M250238-P4-UB-07 CNC钻孔",
        "type": "time_per",
        "hours": "0.65h",
        "resource": "-",
        "status": "待排产",
    }


def test_scheduling_operation_widget_row_keeps_order_from_query_result() -> None:
    row = query_presentation.scheduling_query_row(
        "part_operations",
        {
            "order": "WO202606130003",
            "sequence": 1,
            "operation": "CNC钻孔",
            "duration_display": "0.44h",
            "resource": "CNC07",
            "business_status": "scheduled",
        },
    )

    assert row["order"] == "WO202606130003"
    assert row["operation"] == "CNC钻孔"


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
        "status": "unscheduled",
        "order": None,
        "project": None,
        "mold": None,
    }
    assert result["status"] == "ok"
    assert result["intent"] == "list_orders"
    assert result["rows"][0]["name"] == "WO202606110001"


def test_unscheduled_order_query_keeps_only_not_started_orders(monkeypatch: Any) -> None:
    def fake_list_orders(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        return {
            "orders": [
                {"name": "WO-PENDING", "scheduling_status": "pending"},
                {"name": "WO-DELAYED", "scheduling_status": "delayed"},
                {"name": "WO-SCHEDULED", "scheduling_status": "scheduled"},
                {"name": "WO-COMPLETED", "scheduling_status": "completed"},
                {"name": "WO-DELAYED-LABEL", "status": 0, "scheduleStatusLabel": "已延期"},
                {"name": "WO-SCHEDULED-LABEL", "status": 0, "schedule_status_label": "已排产"},
                {"name": "WO-NOT-STARTED-LABEL", "statusLabel": "未开始"},
            ],
            "total": 7,
        }

    monkeypatch.setattr(SchedulingApiClient, "list_orders", fake_list_orders)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="查看未排产的工单",
        intent="list_orders",
    )

    assert {row["name"] for row in result["rows"]} == {"WO-PENDING", "WO-NOT-STARTED-LABEL"}
    assert result["total"] == 2


def test_unscheduled_order_query_sorts_work_orders_by_number(monkeypatch: Any) -> None:
    def fake_list_orders(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        return {
            "orders": [
                {"name": "WO202606130014", "scheduling_status": "pending"},
                {"name": "WO202606130008", "scheduling_status": "pending"},
                {"name": "WO202606130009", "scheduling_status": "pending"},
                {"name": "WO202606130010", "scheduling_status": "pending"},
            ],
            "total": 4,
        }

    monkeypatch.setattr(SchedulingApiClient, "list_orders", fake_list_orders)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="查看未排产的工单",
        intent="list_orders",
    )

    assert [row["name"] for row in result["rows"]] == [
        "WO202606130008",
        "WO202606130009",
        "WO202606130010",
        "WO202606130014",
    ]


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
    assert captured["operations"] == [{"order": "WO202606110001", "part": "M250238-P4-UB-07", "item": "M250238-P4-UB-07"}]
    assert result["status"] == "ok"
    assert result["intent"] == "part_operations"
    assert result["rows"][0]["order"] == "WO202606110001"
    assert result["rows"][0]["part"] == "M250238-P4-UB-07"
    assert result["rows"][0]["operation"] == "CNC"


def test_part_operations_for_urgent_order_uses_order_parts(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {"parts": [], "operations": []}

    def fake_list_parts(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["parts"].append(params)
        return {"parts": [{"name": "23132-12"}]}

    def fake_list_operations(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["operations"].append(params)
        return {"operations": [{"operation": "CNC"}]}

    monkeypatch.setattr(SchedulingApiClient, "list_parts", fake_list_parts)
    monkeypatch.setattr(SchedulingApiClient, "list_operations", fake_list_operations)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="",
        question="12321-D01 operations",
        intent="part_operations",
    )

    assert captured["parts"] == [{"order": "12321-D01"}]
    assert captured["operations"] == [{"order": "12321-D01", "part": "23132-12", "item": "23132-12"}]
    assert result["status"] == "ok"
    assert result["rows"][0]["order"] == "12321-D01"
    assert result["rows"][0]["part"] == "23132-12"
    assert result["rows"][0]["operation"] == "CNC"


def test_run_scheduling_query_skill_calls_operations_with_item_param(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_list_operations(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["params"] = params
        return {
            "operations": [
                {
                    "operation": "CNC",
                    "duration": 120,
                }
            ]
        }

    monkeypatch.setattr(SchedulingApiClient, "list_operations", fake_list_operations)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="查看 WO202606110001 的 UB-07 工序",
        intent="part_operations",
        filters={"order": "WO202606110001", "part": "M250238-P4-UB-07"},
    )

    assert captured["params"] == {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
    }
    assert result["status"] == "ok"
    assert result["intent"] == "part_operations"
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


def test_run_scheduling_query_skill_previews_preplan_with_risk_summary(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_preview_preplan(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured["payload"] = payload
        return {
            "session_id": "PP-20260612-001",
            "summary": "预排完成",
            "risk_summary": {
                "estimated_completion_time": "2026-06-13 18:00",
                "risk_level": "medium",
                "delayed_count": 1,
            },
            "tasks": [
                {
                    "sequence": 1,
                    "operation": "CNC",
                    "resource": "MC-01",
                    "startdate": "2026-06-12 10:00",
                    "enddate": "2026-06-12 12:00",
                }
            ],
            "outsource_suggestions": [{"operation": "热处理"}],
        }

    monkeypatch.setattr(SchedulingApiClient, "preview_preplan", fake_preview_preplan)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="给 WO202606110001 做预排产",
        intent="preplan_preview",
        filters={"order": "WO202606110001", "part": "M250238-P4-UB-07"},
    )

    assert captured["payload"]["order"] == "WO202606110001"
    assert captured["payload"]["scope_type"] == "part"
    assert captured["payload"]["part"] == "M250238-P4-UB-07"
    assert captured["payload"]["solver_mode"] == "enhanced"
    assert result["status"] == "ok"
    assert result["intent"] == "preplan_preview"
    assert result["sessionId"] == "PP-20260612-001"
    assert result["tasks"][0]["operation"] == "CNC"
    assert result["riskSummary"]["risk_level"] == "medium"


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
    decision = skill_tool_calls.decision_from_tool_calls(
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
    assert (
        procurement_query_intent.fallback_has_procurement_query_intent(
            "查询 WO202606110001 的零件清单",
            scheduling_order_code_re=scheduling_query_intent.SCHEDULING_ORDER_CODE_RE,
        )
        is False
    )

    greeting = service._role_scoped_preflight_route(
        "你好",
        active_role_key="production_planner",
        reason="test",
    )
    assert greeting.skill_name is None


def test_outsource_manager_preflight_routes_outsource_order_queries_before_scheduling() -> None:
    service = object.__new__(AgentService)

    decision = service._role_scoped_preflight_route(
        "看看有哪些委外单",
        active_role_key="outsource_manager",
        reason="test",
    )

    assert decision.skill_name == "outsource_query"
    assert decision.payload is None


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
    assert captured["token"] == "erp-token"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert assistant_events
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.list_orders"
    assert message["uiActions"][0]["riskLevel"] == "low"


def test_agent_handles_preplan_preview_with_state_widget_and_interaction(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            "request": {
                "filters": {
                    "order": "WO202606110001",
                    "part": "M250238-P4-UB-07",
                }
            },
            "sessionId": "PP-20260612-001",
            "summary": "预计 2026-06-13 18:00 完成。",
            "riskSummary": {
                "estimated_completion_time": "2026-06-13 18:00",
                "risk_level": "medium",
                "delayed_count": 1,
                "unscheduled_count": 0,
                "core_message": "交期存在轻微风险",
            },
            "tasks": [
                {
                    "sequence": 1,
                    "operation": "CNC",
                    "resource": "MC-01",
                    "startdate": "2026-06-12 10:00",
                    "enddate": "2026-06-12 12:00",
                }
            ],
            "outsourceSuggestions": [
                {
                    "operation": "热处理",
                    "reason": "机台窗口不足",
                    "impact": "预计节省 4 小时",
                }
            ],
            "machineAssignments": [],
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
            bearer_token="erp-token",
            content="给 WO202606110001 的 M250238-P4-UB-07 做预排产",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.preplan_preview"
    assert captured["intent"] == "preplan_preview"
    assert captured["write_timeout"] == 180.0
    state = service.session_state.snapshot.state
    assert state["scheduling_preplan"]["sessionId"] == "PP-20260612-001"
    assert state["scheduling_preplan"]["order"] == "WO202606110001"
    persisted_message = state["messages"][-1]
    assert persisted_message["widgets"][0]["sections"][1]["title"] == "风险摘要"
    assert persisted_message["interaction"]["actionType"] == "scheduling.preplan.select"
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.preplan.preview"
    sections = message["widgets"][0]["sections"]
    assert [section["title"] for section in sections] == ["工序安排", "风险摘要", "委外建议"]
    assert sections[1]["rows"][0]["risk"] == "交期存在轻微风险"
    assert sections[2]["rows"][0]["reason"] == "机台窗口不足"
    assert message["interaction"]["actionType"] == "scheduling.preplan.select"
    assert message["interaction"]["riskLevel"] == "medium"


def test_agent_treats_schedule_this_order_as_preplan_preview(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            "intent": str(kwargs.get("intent") or ""),
            "request": {"filters": dict(kwargs.get("filters") or {})},
            "sessionId": "PP-20260612-004",
            "summary": "预计 2026-06-12 18:00 完成。",
            "riskSummary": {
                "estimated_completion_time": "2026-06-12 18:00",
                "risk_level": "medium",
                "delayed_count": 0,
                "unscheduled_count": 0,
                "core_message": "可进入确认排产",
            },
            "tasks": [
                {
                    "sequence": 1,
                    "operation": "CNC",
                    "resource": "MC-01",
                    "startdate": "2026-06-12 15:00",
                    "enddate": "2026-06-12 16:00",
                }
            ],
            "outsourceSuggestions": [],
            "machineAssignments": [],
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
            bearer_token="erp-token",
            content="WO202606120004\n这个工单进行排产",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.preplan_preview"
    assert captured["intent"] == "preplan_preview"
    assert captured["filters"]["order"] == "WO202606120004"
    assert captured["write_timeout"] == 180.0
    assistant_events = [event for event in event_bus.events if event.type == "message.assistant.created"]
    assert assistant_events
    message = assistant_events[-1].payload
    assert message["widgets"][0]["type"] == "scheduling.preplan.preview"
    assert message["interaction"]["actionType"] == "scheduling.preplan.select"


def test_preplan_message_uses_structured_summary_when_returned_summary_is_mojibake() -> None:
    mojibake_summary = (
        "\u8def\u9e3d\u6d63\u7eda\u56fe  \u9ca4\u89c4\u53e3\uff1a"
        "\u9884\u6392\u5df2\u7ed9\u51fa\u5012\u6392\u65f6\u95f4\u8981\u6c42\uff0c"
        "\u53ef\u7528\u4e8e\u50ac\u6599\u4e0e\u5230\u6599\u627f\u8bfa"
    )

    message = query_presentation.scheduling_query_message(
        {
            "status": "ok",
            "intent": "preplan_preview",
            "sessionId": "508",
            "summary": mojibake_summary,
            "riskSummary": {
                "estimated_completion_time": "2026-06-11T20:18:37+08:00",
                "risk_level": "medium",
                "delayed_count": 0,
            },
            "tasks": [{"sequence": 1}, {"sequence": 2}],
            "outsourceSuggestions": [],
        }
    )

    assert "\u8def\u9e3d" not in message
    assert "\u9ca4\u89c4\u53e3" not in message
    assert "共 2 道工序" in message
    assert "预计完成 2026-06-11T20:18:37+08:00" in message


def test_agent_uses_saved_preplan_session_for_result_query(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            **snapshot.state,
            "scheduling_preplan": {
                "sessionId": "PP-20260612-001",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
            },
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "preplan_result",
            "request": {"filters": kwargs["filters"]},
            "sessionId": "PP-20260612-001",
            "summary": "历史预排产方案。",
            "riskSummary": {},
            "tasks": [],
            "outsourceSuggestions": [],
            "machineAssignments": [],
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看刚才预排产结果",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.preplan_result"
    assert captured["filters"]["preplanSessionId"] == "PP-20260612-001"


def test_agent_uses_saved_preplan_session_for_outsource_suggestions(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            **snapshot.state,
            "scheduling_preplan": {
                "sessionId": "PP-20260612-001",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "outsourceSuggestions": [
                    {
                        "operation": "热处理",
                        "resource": "HT-01",
                        "reason": "机台窗口不足",
                        "impact": "预计节省 4 小时",
                    }
                ],
            },
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "outsource_suggestions",
            "request": {"filters": kwargs["filters"]},
            "sessionId": "PP-20260612-001",
            "outsourceSuggestions": [
                {
                    "operation": "热处理",
                    "resource": "HT-01",
                    "reason": "机台窗口不足",
                    "impact": "预计节省 4 小时",
                }
            ],
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_query_skill",
        fake_run_scheduling_query_skill,
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看这个预排产方案的委外建议",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.outsource_suggestions"
    assert captured["intent"] == "outsource_suggestions"
    assert captured["filters"]["preplanSessionId"] == "PP-20260612-001"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.outsource.suggestion"
    assert message["widgets"][0]["sections"][0]["rows"][0]["reason"] == "机台窗口不足"
    assert message["interaction"]["actionType"] == "scheduling.outsource.select"


def test_run_scheduling_query_skill_lists_outsource_suppliers(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_list_outsource_suppliers(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["params"] = params
        return {
            "suppliers": [
                {
                    "supplier_id": 17,
                    "supplier_name": "热处理A厂",
                    "score": 92,
                    "lead_time_days": 3,
                }
            ]
        }

    monkeypatch.setattr(SchedulingApiClient, "list_outsource_suppliers", fake_list_outsource_suppliers)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="查看热处理委外候选供应商",
        intent="outsource_suppliers",
        filters={"order": "WO202606110001", "part": "M250238-P4-UB-07", "operation": "热处理"},
    )

    assert captured["params"] == {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "operation": "热处理",
    }
    assert result["status"] == "ok"
    assert result["intent"] == "outsource_suppliers"
    assert result["rows"][0]["supplier_name"] == "热处理A厂"


def test_run_scheduling_query_skill_previews_route_adjustment(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_preview_route_adjustment(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured["payload"] = payload
        return {
            "preview": {
                "operation": "热处理",
                "before_resource": "HT-01",
                "after_resource": "HT-02",
                "impact": "预计提前 2 小时",
            },
            "rows": [
                {
                    "operation": "热处理",
                    "before_resource": "HT-01",
                    "after_resource": "HT-02",
                    "impact": "预计提前 2 小时",
                }
            ],
        }

    monkeypatch.setattr(SchedulingApiClient, "preview_route_adjustment", fake_preview_route_adjustment)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="预览 WO202606110001 的热处理工艺调整到 HT-02",
        intent="route_adjustment_preview",
        filters={
            "order": "WO202606110001",
            "part": "M250238-P4-UB-07",
            "operation": "热处理",
            "targetResource": "HT-02",
        },
    )

    assert captured["payload"]["work_id"] == "WO202606110001"
    assert captured["payload"]["part"] == "M250238-P4-UB-07"
    assert captured["payload"]["operation"] == "热处理"
    assert captured["payload"]["targetResource"] == "HT-02"
    assert result["status"] == "ok"
    assert result["intent"] == "route_adjustment_preview"
    assert result["rows"][0]["impact"] == "预计提前 2 小时"


def test_route_adjustment_preview_requires_work_id_before_api_call(monkeypatch: Any) -> None:
    def fake_preview_route_adjustment(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("route adjustment preview without work_id must not call scheduling API")

    monkeypatch.setattr(SchedulingApiClient, "preview_route_adjustment", fake_preview_route_adjustment)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="工艺路线调整",
        intent="route_adjustment_preview",
        filters={},
    )

    assert result["status"] == "invalid_request"
    assert result["intent"] == "route_adjustment_preview"
    assert "工单号" in result["message"]
    assert "work_id is required" not in result["message"]


def test_agent_handles_route_adjustment_preview_with_apply_interaction(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "route_adjustment_preview",
            "request": {"filters": kwargs["filters"]},
            "rows": [
                {
                    "operation": "热处理",
                    "before_resource": "HT-01",
                    "after_resource": "HT-02",
                    "impact": "预计提前 2 小时",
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
            content="预览 WO202606110001 的热处理工艺调整到 HT-02",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.route_adjustment_preview"
    assert captured["intent"] == "route_adjustment_preview"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.route_adjustment_preview"
    assert message["interaction"]["actionType"] == "scheduling.route_adjustment.apply"
    assert message["interaction"]["riskLevel"] == "high"


def test_preplan_view_outsource_returns_selection_interaction() -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            **snapshot.state,
            "scheduling_preplan": {
                "sessionId": "PP-20260612-001",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "outsourceSuggestions": [
                    {
                        "operation": "热处理",
                        "resource": "HT-01",
                        "reason": "机台窗口不足",
                        "impact": "预计节省 4 小时",
                    }
                ],
            },
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.preplan.select",
                "selectedValue": "view_outsource",
                "preplanSessionId": "PP-20260612-001",
            },
        )
    )

    assert response.decision == "scheduling.preplan.view_outsource"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.outsource.suggestion"
    assert message["interaction"]["actionType"] == "scheduling.outsource.select"


def test_outsource_select_view_suppliers_queries_candidates(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "outsource_suppliers",
            "request": {"filters": kwargs["filters"]},
            "rows": [
                {
                    "supplier_name": "热处理A厂",
                    "score": 92,
                    "lead_time_days": 3,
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
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.outsource.select",
                "selectedValue": "view_suppliers",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operation": "热处理",
            },
        )
    )

    assert response.decision == "scheduling.query.outsource_suppliers"
    assert captured["intent"] == "outsource_suppliers"
    assert captured["filters"] == {
        "order": "WO202606110001",
        "part": "M250238-P4-UB-07",
        "operation": "热处理",
    }
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.outsource_suppliers"


def test_outsource_select_accept_returns_confirmation_when_scope_is_complete() -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.outsource.select",
                "selectedValue": "accept",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operation": "热处理",
                "supplier": "热处理A厂",
                "reason": "机台窗口不足",
            },
        )
    )

    assert response.decision == "scheduling.outsource.confirmation_required"
    message = service.session_state.snapshot.state["messages"][-1]
    interaction = message["interaction"]
    assert interaction["actionType"] == "scheduling.outsource.confirm"
    assert interaction["riskLevel"] == "high"
    assert interaction["values"]["confirmed"] is True
    assert interaction["values"]["operation"] == "热处理"
    assert interaction["values"]["supplier"] == "热处理A厂"
    assert interaction["values"]["idempotencyKey"].startswith("scheduling:outsource:")


def test_outsource_select_accept_requires_supplier_and_operation() -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.outsource.select",
                "selectedValue": "accept",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
            },
        )
    )

    assert response.decision == "scheduling.outsource.confirmation_missing_scope"
    message = service.session_state.snapshot.state["messages"][-1]
    assert "工序" in message["content"]
    assert "供应商" in message["content"]


def test_preplan_formal_schedule_returns_high_risk_confirmation() -> None:
    snapshot = _planner_snapshot()
    snapshot = SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={
            **snapshot.state,
            "scheduling_preplan": {
                "sessionId": "PP-20260612-001",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
            },
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.preplan.select",
                "selectedValue": "formal_schedule",
            },
        )
    )

    assert response.decision == "scheduling.action.confirmation_required"
    message = service.session_state.snapshot.state["messages"][-1]
    interaction = message["interaction"]
    assert interaction["actionType"] == "scheduling.formal_schedule.confirm"
    assert interaction["riskLevel"] == "high"
    assert interaction["values"]["idempotencyKey"].startswith("scheduling:formal_schedule_part:")


def test_formal_schedule_confirmation_calls_scheduling_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_action_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "formal_schedule_part",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "result": {
                "order": kwargs["payload"]["order"],
                "part": kwargs["payload"]["part"],
                "scheduled_operations": 12,
            },
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_action_skill",
        fake_run_scheduling_action_skill,
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.formal_schedule.confirm",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "preplanSessionId": "PP-20260612-001",
                "confirmed": True,
                "idempotencyKey": "scheduling:formal:WO202606110001:M250238-P4-UB-07",
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_part"
    assert captured["action"] == "formal_schedule_part"
    assert captured["base_url"] == "http://schedule.local"
    assert captured["token"] == "schedule-token"
    assert captured["confirmed"] is True
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.formal.result"


def test_batch_schedule_confirmation_calls_scheduling_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_action_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "formal_schedule_batch",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "result": {"scheduled_count": 2},
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_action_skill",
        fake_run_scheduling_action_skill,
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.batch_schedule.confirm",
                "orders": ["WO202606110001", "WO202606110002"],
                "confirmed": True,
                "idempotencyKey": "scheduling:batch:1",
            },
        )
    )

    assert response.decision == "scheduling.action.formal_schedule_batch"
    assert captured["action"] == "formal_schedule_batch"
    assert captured["payload"]["orders"] == ["WO202606110001", "WO202606110002"]
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.formal.result"


def test_outsource_confirmation_calls_scheduling_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_action_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "outsource_operation",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "result": {
                "order": kwargs["payload"]["order"],
                "part": kwargs["payload"]["part"],
                "operation": kwargs["payload"]["operation"],
                "supplier": kwargs["payload"]["supplier"],
            },
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_action_skill",
        fake_run_scheduling_action_skill,
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.outsource.confirm",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operation": "热处理",
                "supplier": "热处理A厂",
                "confirmed": True,
                "idempotencyKey": "scheduling:outsource:1",
            },
        )
    )

    assert response.decision == "scheduling.action.outsource_operation"
    assert captured["action"] == "outsource_operation"
    assert captured["payload"]["operation"] == "热处理"
    assert captured["payload"]["supplier"] == "热处理A厂"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.outsource.result"


def test_route_adjustment_apply_calls_scheduling_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_action_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "apply_route_adjustment",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "result": {
                "operation": kwargs["payload"]["operation"],
                "targetResource": kwargs["payload"]["targetResource"],
                "applied": True,
            },
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_action_skill",
        fake_run_scheduling_action_skill,
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.route_adjustment.apply",
                "order": "WO202606110001",
                "part": "M250238-P4-UB-07",
                "operation": "热处理",
                "targetResource": "HT-02",
                "confirmed": True,
                "idempotencyKey": "scheduling:route:1",
            },
        )
    )

    assert response.decision == "scheduling.action.apply_route_adjustment"
    assert captured["action"] == "apply_route_adjustment"
    assert captured["payload"]["targetResource"] == "HT-02"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.route_adjustment.result"


def test_gantt_move_confirmation_calls_scheduling_action(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_api_token="schedule-token",
            scheduling_timeout_seconds=15.0,
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_action_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "action": "move_gantt_item",
            "idempotencyKey": kwargs["payload"]["idempotencyKey"],
            "result": {
                "ganttItemId": kwargs["payload"]["ganttItemId"],
                "targetStart": kwargs["payload"]["targetStart"],
                "moved": True,
            },
            "errors": [],
        }

    monkeypatch.setattr(
        "backend.app.agent.service.run_scheduling_action_skill",
        fake_run_scheduling_action_skill,
    )

    response = _run(
        service.submit_scheduling_interaction(
            snapshot=snapshot,
            payload={
                "actionType": "scheduling.gantt.move.confirm",
                "ganttItemId": "G-1",
                "targetStart": "2026-06-12 10:00",
                "targetEnd": "2026-06-12 12:00",
                "confirmed": True,
                "idempotencyKey": "scheduling:gantt:1",
            },
        )
    )

    assert response.decision == "scheduling.action.move_gantt_item"
    assert captured["action"] == "move_gantt_item"
    assert captured["payload"]["ganttItemId"] == "G-1"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.gantt.result"


def test_production_planner_message_bypasses_llm_router(monkeypatch: Any) -> None:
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


def test_build_scheduling_query_request_infers_risk_summary() -> None:
    payload = build_scheduling_query_request(
        question="今天排产风险有哪些，哪些设备负载最高？",
        filters={},
    )

    assert payload["intent"] == "risk_summary"
    assert payload["readOnly"] is True


def test_run_scheduling_query_skill_fetches_risk_summary(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_get_monitor_data(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["params"] = params
        return {
            "data": {
                "summary": {"order_count": 12, "delayed_count": 2},
                "risks": [{"title": "CNC04 负载高", "risk_level": "high"}],
                "machine_loads": [{"resource": "CNC04", "load_rate": 0.96}],
            }
        }

    monkeypatch.setattr(SchedulingApiClient, "get_monitor_data", fake_get_monitor_data)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="今天排产风险有哪些？",
        intent="risk_summary",
        filters={"date": "2026-06-13"},
    )

    assert captured["params"] == {"date": "2026-06-13"}
    assert result["status"] == "ok"
    assert result["intent"] == "risk_summary"
    assert result["summary"]["delayed_count"] == 2
    assert result["rows"][0]["title"] == "CNC04 负载高"
    assert result["machineLoads"][0]["resource"] == "CNC04"


def test_run_scheduling_query_skill_analyzes_urgent_impact(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_analyze_insertion_impact(self: SchedulingApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured["payload"] = payload
        return {
            "impact_orders": [
                {"order": "WO202606120002", "delay_hours": 3, "resource": "CNC04", "risk_level": "high"}
            ],
            "recommended": False,
            "risk_level": "high",
        }

    monkeypatch.setattr(SchedulingApiClient, "analyze_insertion_impact", fake_analyze_insertion_impact)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="评估 WO202606120001 插单影响",
        intent="urgent_impact",
        filters={"order": "WO202606120001"},
    )

    assert captured["payload"]["order"] == "WO202606120001"
    assert result["status"] == "ok"
    assert result["intent"] == "urgent_impact"
    assert result["rows"][0]["order"] == "WO202606120002"
    assert result["riskLevel"] == "high"


def test_run_scheduling_query_skill_lists_exceptions(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_list_exceptions(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["params"] = params
        return {"data": {"exceptions": [{"machine": "CNC04", "level": "urgent", "status": "open"}], "total": 1}}

    monkeypatch.setattr(SchedulingApiClient, "list_exceptions", fake_list_exceptions)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="CNC04 今天有什么异常？",
        intent="exception_list",
        filters={"machine": "CNC04", "date": "2026-06-13"},
    )

    assert captured["params"] == {"machine": "CNC04", "date": "2026-06-13"}
    assert result["status"] == "ok"
    assert result["intent"] == "exception_list"
    assert result["rows"][0]["machine"] == "CNC04"


def test_run_scheduling_query_skill_fetches_machine_status(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_get_machine_schedule_detail(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        captured["params"] = params
        return {
            "data": {
                "machine": {"resource": "CNC04", "status": "running", "load_rate": 0.82},
                "tasks": [{"order": "WO202606120001", "operation": "CNC", "status": "running"}],
            }
        }

    monkeypatch.setattr(SchedulingApiClient, "get_machine_schedule_detail", fake_get_machine_schedule_detail)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="CNC04 现在在加工什么？",
        intent="machine_status",
        filters={"machine": "CNC04"},
    )

    assert captured["params"] == {"resource": "CNC04"}
    assert result["status"] == "ok"
    assert result["intent"] == "machine_status"
    assert result["machine"]["status"] == "running"
    assert result["rows"][0]["order"] == "WO202606120001"


def test_run_scheduling_query_skill_summarizes_project_progress(monkeypatch: Any) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake_molds(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        calls.append(("molds", params))
        return {"data": {"molds": [{"mold": "M250238-P4", "project": "M250238"}]}}

    def fake_tasks(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        calls.append(("tasks", params))
        return {"data": {"tasks": [{"part": "UB-08", "current_node": "CNC", "risk": "延期"}]}}

    def fake_parts(self: SchedulingApiClient, **params: Any) -> dict[str, Any]:
        calls.append(("parts", params))
        return {"data": {"parts": [{"part": "UB-08", "status": "in_progress"}]}}

    monkeypatch.setattr(SchedulingApiClient, "list_business_molds", fake_molds)
    monkeypatch.setattr(SchedulingApiClient, "list_business_tasks", fake_tasks)
    monkeypatch.setattr(SchedulingApiClient, "list_business_parts", fake_parts)

    result = run_scheduling_query_skill(
        base_url="http://schedule.local",
        token="schedule-token",
        question="M250238-P4 这套模具进度怎么样？",
        intent="project_progress",
        filters={"mold": "M250238-P4"},
    )

    assert calls == [
        ("molds", {"project": None, "mold": "M250238-P4", "q": None}),
        ("tasks", {"project": None, "mold": "M250238-P4", "q": None}),
        ("parts", {"project": None, "mold": "M250238-P4", "q": None}),
    ]
    assert result["status"] == "ok"
    assert result["intent"] == "project_progress"
    assert result["rows"][0]["part"] == "UB-08"


def test_agent_handles_urgent_impact_with_schedule_confirmation(monkeypatch: Any) -> None:
    snapshot = _planner_snapshot()
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"ok"}',
                parsed_text="ok",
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
            scheduling_write_timeout_seconds=120.0,
        ),
    )

    def fake_run_scheduling_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "urgent_impact",
            "request": {"filters": kwargs["filters"]},
            "rows": [
                {"order": "WO202606120002", "delayHours": 3, "resource": "CNC04", "risk": "high"}
            ],
            "riskLevel": "high",
            "recommended": False,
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
            content="评估 WO202606120001 插单影响",
            actor_role="production_planner",
        )
    )

    assert response.decision == "scheduling.query.urgent_impact"
    assert captured["intent"] == "urgent_impact"
    message = service.session_state.snapshot.state["messages"][-1]
    assert message["widgets"][0]["type"] == "scheduling.urgent.impact"
    assert message["interaction"]["actionType"] == "scheduling.urgent.schedule.confirm"
    assert message["interaction"]["riskLevel"] == "high"
