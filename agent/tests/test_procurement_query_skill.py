from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.service import AgentService
from backend.app.agent.skills.procurement_query import (
    build_procurement_query_request,
    run_procurement_query_skill,
)
from backend.app.agent.skills.registry import (
    available_skill_tools,
    build_skill_router_system_prompt,
)
from backend.app.llm import LLMResponse, MockLLM
from backend.app.modules.procurement.adapters import query_intent as procurement_query_intent
from backend.app.modules.procurement.adapters.query_presentation import (
    procurement_query_presentation,
)
from backend.app.modules.scheduling.adapters import query_intent as scheduling_query_intent
from backend.app.routers.messages import _procurement_token
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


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


def test_build_order_detail_request_from_chinese_question() -> None:
    payload = build_procurement_query_request(
        question="帮我查一下采购订单 PO20260605-001 的明细",
        query="PO20260605-001",
    )

    assert payload["intent"] == "order_detail"
    assert payload["scope"] == "current_user"
    assert payload["readOnly"] is True
    assert payload["filters"] == {"orderNo": "PO20260605-001"}


def test_build_order_detail_request_from_tight_chinese_question() -> None:
    payload = build_procurement_query_request(
        question="查看PO20260606015明细",
        query="查看PO20260606015明细",
    )

    assert payload["intent"] == "order_detail"
    assert payload["filters"] == {"orderNo": "PO20260606015"}


def test_build_dispatch_request_from_supplier_question() -> None:
    payload = build_procurement_query_request(question="看一下我的供应商询价和接单任务")

    assert payload["intent"] == "list_dispatches"
    assert payload["scope"] == "current_user"
    assert payload["filters"] == {}


def test_generic_procurement_query_does_not_apply_keyword_filter() -> None:
    payload = build_procurement_query_request(
        question="查看采购订单",
        query="查看采购订单",
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {}


def test_all_procurement_orders_query_does_not_apply_keyword_filter() -> None:
    payload = build_procurement_query_request(
        question="查看一下所有的采购订单",
        query="查看一下所有的采购订单",
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {}


def test_generic_order_list_query_does_not_keep_single_character_keyword() -> None:
    payload = build_procurement_query_request(
        question="有哪些订单",
        query="有哪些订单",
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {}


def test_current_user_related_orders_query_does_not_apply_keyword_filter() -> None:
    payload = build_procurement_query_request(
        question="我当前关联的有哪些订单",
        query="我 关联的",
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {}


def test_structured_procurement_query_uses_intent_and_filters() -> None:
    payload = build_procurement_query_request(
        question="我当前关联的有哪些订单",
        query="",
        intent="list_orders",
        filters={},
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {}


def test_structured_supplier_filter_maps_to_keyword() -> None:
    payload = build_procurement_query_request(
        question="查青岛科宝的订单",
        query="",
        intent="list_orders",
        filters={"supplierName": "青岛科宝"},
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {"keyword": "青岛科宝"}


def test_specific_procurement_query_keeps_keyword_filter() -> None:
    payload = build_procurement_query_request(
        question="查一下青岛科宝的采购订单",
        query="青岛科宝",
    )

    assert payload["intent"] == "list_orders"
    assert payload["filters"] == {"keyword": "青岛科宝"}


def test_agent_routes_llm_tool_call_to_procurement_query_skill() -> None:
    decision = skill_tool_calls.decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "procurement_query",
                    "arguments": '{"query":"PO20260606001 明细物料是否发货"}',
                },
            }
        ],
        "PO20260606001 明细物料是否发货",
    )

    assert decision.skill_name == "procurement_query"
    assert decision.query == "PO20260606001 明细物料是否发货"
    assert decision.source == "llm"


def test_agent_keeps_empty_query_for_structured_procurement_tool_call() -> None:
    decision = skill_tool_calls.decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "procurement_query",
                    "arguments": '{"query":"","intent":"list_orders","filters":{}}',
                },
            }
        ],
        "我当前关联的有哪些订单",
    )

    assert decision.skill_name == "procurement_query"
    assert decision.query == ""
    assert decision.payload == {"intent": "list_orders", "filters": {}}
    assert decision.source == "llm"


def test_skill_router_prompt_loads_procurement_skill_document() -> None:
    prompt = build_skill_router_system_prompt()
    tools = available_skill_tools()

    assert "# procurement_query" in prompt
    assert "# procurement_action" in prompt
    assert "泛查询" in prompt
    assert "必须传空字符串" in prompt
    assert "intent" in prompt
    by_name = {tool["function"]["name"]: tool for tool in tools}
    assert "filters" in by_name["procurement_query"]["function"]["parameters"]["properties"]
    assert "procurement_action" in by_name


def test_procurement_query_keyword_route_is_only_fallback() -> None:
    service = object.__new__(AgentService)

    has_procurement_query_intent = (
        lambda content: procurement_query_intent.fallback_has_procurement_query_intent(
            content,
            scheduling_order_code_re=scheduling_query_intent.SCHEDULING_ORDER_CODE_RE,
        )
    )

    assert has_procurement_query_intent("看一下我的供应商询价和接单任务") is True
    assert has_procurement_query_intent("我的采购订单") is True
    assert has_procurement_query_intent("我当前关联的有哪些订单") is True
    assert procurement_query_intent.extract_procurement_query("我当前关联的有哪些订单") == ""
    assert has_procurement_query_intent("还有多少没干完") is True
    assert has_procurement_query_intent("PO20260606001 明细物料是否发货") is True
    assert (
        scheduling_query_intent.fallback_has_scheduling_query_intent(
            "查询我的采购订单",
            has_procurement_query_intent=has_procurement_query_intent("查询我的采购订单"),
        )
        is False
    )
    decision = service._fallback_skill_route("查询我的采购订单", reason="test")
    assert decision.skill_name == "procurement_query"


def test_agent_falls_back_to_procurement_query_when_llm_returns_no_tool_call(
    monkeypatch: Any,
) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"普通回复"}',
                parsed_text="普通回复",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**_: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "query": "",
            "total": 1,
            "orders": [{"orderNo": "PO20260606001", "status": 1}],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查询我的采购订单",
            actor_role="buyer",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert "PO20260606001" in response.assistant_message


def test_agent_procurement_trace_query_uses_agent_trace_projection(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="设计会话",
        state={"status": "created", "messages": [], "roleContextKey": "design_user"},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"普通回复"}',
                parsed_text="普通回复",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    captured: dict[str, Any] = {}

    class FakeTraceService:
        async def list_traces(self, **kwargs: Any) -> list[Any]:
            captured.update(kwargs)
            return [
                SimpleNamespace(
                    trace_key="PR20260620009",
                    current_status_label="供应商已接单",
                    responsible_role="supplier",
                    blocker=None,
                    next_action="供应商生产或备货",
                    identifiers={
                        "requestNo": "PR20260620009",
                        "orderNo": "PO20260620009",
                        "moldNo": "M250238-P4",
                        "partNo": "U2-13",
                    },
                    events=[
                        SimpleNamespace(status_label="设计已提交"),
                        SimpleNamespace(status_label="询价中"),
                        SimpleNamespace(status_label="供应商已接单"),
                    ],
                )
            ]

    def fail_erp_query(**_: Any) -> dict[str, Any]:
        raise AssertionError("trace query should not call ERP procurement query")

    monkeypatch.setattr(
        "backend.app.modules.procurement.handlers.agent_entrypoints.default_procurement_trace_service",
        lambda: FakeTraceService(),
    )
    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fail_erp_query)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="我这个模号 M250238-P4 采购到哪了？",
            actor_role="buyer",
            active_role_key="design_user",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "procurement.trace_query"
    assert "M250238-P4" in response.assistant_message
    assert "供应商已接单" in response.assistant_message
    assert captured["query"] == "M250238-P4"
    assert captured["role_key"] == "design_user"
    assert captured["access"].role_keys == ("design_user",)


def test_message_router_extracts_dedicated_procurement_token() -> None:
    assert _procurement_token("Bearer erp-token", "Bearer ignored") == "erp-token"
    assert _procurement_token("", "raw-erp-token") == "raw-erp-token"
    assert _procurement_token(None, None) is None


def test_agent_handles_procurement_query_with_real_skill_branch(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"查一下我的采购订单"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": "最近记录",
            "orders": [
                {
                    "orderNo": "PO20260606001",
                    "status": 1,
                    "partnerName": "测试供应商",
                    "requestNo": "PR20260606001",
                    "details": [{"partName": "不应展示的内部明细", "quantity": 1}],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查一下我的采购订单",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert captured["base_url"] == "http://erp.local"
    assert captured["token"] == "erp-token"
    assert "我查到当前用户可见范围内有 1 张采购订单" in response.assistant_message
    assert "PO20260606001" in response.assistant_message
    assert "已确认" in response.assistant_message
    assert "已预留" not in response.assistant_message
    assistant_events = [
        event for event in service.event_bus.events if event.type == "message.assistant.created"
    ]
    widget = assistant_events[-1].payload["widgets"][0]
    assert widget["type"] == "procurement.order.list"
    assert widget["sections"][0]["title"] == "订单列表"
    assert widget["sections"][0]["rows"][0]["orderNo"] == "PO20260606001"
    assert len(widget["sections"]) == 1
    assert widget["stats"] == []
    assert "不应展示的内部明细" not in response.assistant_message


def test_agent_does_not_reuse_last_order_no_for_order_list_query(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={
            "status": "created",
            "messages": [],
            "procurement_query_context": {"orderNo": "PO20260606015"},
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"查看一下所有的采购订单"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": "最近采购订单",
            "request": {
                "intent": "list_orders",
                "question": "查看一下所有的采购订单",
                "filters": {},
            },
            "total": 2,
            "orders": [
                {"orderNo": "PO20260606015", "status": 1, "partnerName": "测试供应商"},
                {"orderNo": "PO20260606016", "status": 1, "partnerName": "测试供应商"},
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看一下所有的采购订单",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert captured["query"] == "查看一下所有的采购订单"
    assert "当前用户可见范围内有 2 张采购订单" in response.assistant_message
    assert "与“PO20260606015”" not in response.assistant_message


def test_agent_accepts_tight_order_no_for_detail_query(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"查看PO20260606015明细"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": "PO20260606015",
            "intent": "order_detail",
            "request": {
                "intent": "order_detail",
                "question": "查看PO20260606015明细",
                "filters": {"orderNo": "PO20260606015"},
            },
            "orders": [
                {
                    "orderNo": "PO20260606015",
                    "status": 1,
                    "partnerName": "测试供应商",
                    "details": [{"partName": "测试物料", "quantity": 1}],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查看PO20260606015明细",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert captured["query"] == "查看PO20260606015明细"
    assert "查询订单明细需要" not in response.assistant_message
    assistant_events = [
        event for event in service.event_bus.events if event.type == "message.assistant.created"
    ]
    section = assistant_events[-1].payload["widgets"][0]["sections"][1]
    assert section["title"] == "订单明细（1项）"
    assert section["rows"][0]["name"] == "测试物料"


def test_agent_accepts_ai_normalized_user_supplied_order_no(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"PO20260606015 订单明细"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": "PO20260606015",
            "intent": "order_detail",
            "request": {
                "intent": "order_detail",
                "question": "PO 20260606015 订单明细",
                "filters": {"orderNo": "PO20260606015"},
            },
            "orders": [
                {
                    "orderNo": "PO20260606015",
                    "status": 1,
                    "partnerName": "测试供应商",
                    "details": [{"partName": "测试物料", "quantity": 1}],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="PO 20260606015 订单明细",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert captured["query"] == "PO20260606015 订单明细"
    assert "查询订单明细需要" not in response.assistant_message


def test_agent_rejects_ai_invented_order_no_for_detail_query(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"PO20260606015 订单明细"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    called = False

    def fake_query_skill(**_: Any) -> dict[str, Any]:
        nonlocal called
        called = True
        return {"status": "ok", "orders": [], "dispatches": []}

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="看看明细",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query.missing_order_no"
    assert called is False
    assert "具体采购订单号" in response.assistant_message


def test_agent_requires_order_no_for_detail_query(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={
            "status": "created",
            "messages": [],
            "procurement_query_context": {"orderNo": "PO20260606002"},
        },
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"看看明细"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    captured: dict[str, Any] = {}

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": "PO20260606002",
            "intent": "order_detail",
            "orders": [
                {
                    "orderNo": "PO20260606002",
                    "status": 2,
                    "partnerName": "测试供应商",
                    "requestNo": "PR20260606002",
                    "details": [{"partName": "测试物料", "quantity": 1}],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="看看明细",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query.missing_order_no"
    assert captured == {}
    assert "采购订单号" in response.assistant_message
    assert "PO20260606002 订单明细" in response.assistant_message
    assistant_events = [
        event for event in service.event_bus.events if event.type == "message.assistant.created"
    ]
    payload = assistant_events[-1].payload
    assert "widgets" not in payload
    assert "uiActions" not in payload


def test_agent_renders_details_when_order_no_is_explicit(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"PO20260606002 订单明细"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    monkeypatch.setattr(
        "backend.app.agent.service.get_settings",
        lambda: SimpleNamespace(
            procurement_base_url="http://erp.local",
            procurement_token="fixed-test-token",
            llm_timeout_seconds=60.0,
        ),
    )

    def fake_query_skill(**_: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "query": "PO20260606002",
            "intent": "order_detail",
            "request": {
                "question": "PO20260606002 订单明细",
                "filters": {"orderNo": "PO20260606002"},
            },
            "orders": [
                {
                    "orderNo": "PO20260606002",
                    "status": 2,
                    "partnerName": "测试供应商",
                    "requestNo": "PR20260606002",
                    "details": [{"partName": "测试物料", "quantity": 1}],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="PO20260606002 订单明细",
            actor_role="buyer",
            bearer_token="Bearer erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assistant_events = [
        event for event in service.event_bus.events if event.type == "message.assistant.created"
    ]
    payload = assistant_events[-1].payload
    assert payload["widgets"][0]["sections"][1]["title"] == "订单明细（1项）"
    assert payload["widgets"][0]["sections"][1]["rows"][0]["name"] == "测试物料"
    assert payload["uiActions"][1]["actionType"] == "procurement.query.order_detail.render"


def test_supplier_role_can_use_procurement_query_skill(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(
        _FakeSessionState(snapshot),
        _FakeEventBus(),
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"还有多少没干完"}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    def fake_query_skill(**_: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "query": "最近记录",
            "scope": {"type": "supplier"},
            "total": 1,
            "orders": [
                {
                    "orderNo": "PO20260606001",
                    "deliveryStatus": "部分发货",
                    "remainingQuantity": 3,
                    "expectedDate": "2026-06-09",
                    "details": [
                        {
                            "materialName": "可展示物料",
                            "materialNo": "MAT-01",
                            "quantity": 5,
                            "deliveredQuantity": 2,
                            "remainingQuantity": 3,
                            "deliveryStatus": "部分发货",
                            "unitPrice": 99,
                            "inboundQuantity": 1,
                        }
                    ],
                }
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_query_skill", fake_query_skill)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="还有多少没干完",
            actor_role="supplier",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "procurement.query"
    assert "当前有 1 个订单待交付完成" in response.assistant_message
    assert "PO20260606001" in response.assistant_message
    assert "剩余未完成数量 3" in response.assistant_message
    assert "物料发货状态" in response.assistant_message
    assert "可展示物料" in response.assistant_message
    assert "已发货 2" in response.assistant_message
    assert "未发货 3" in response.assistant_message
    assert "99" not in response.assistant_message
    assert "入库" not in response.assistant_message


def test_procurement_query_message_does_not_show_reserved_placeholder() -> None:
    message = procurement_query_presentation.query_message(
        {
            "status": "not_implemented",
            "query": "最近记录",
            "orders": [],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }
    )

    assert "采购查询接口" in message
    assert "已预留" not in message


def test_procurement_query_message_uses_business_friendly_summary() -> None:
    result = {
        "status": "ok",
        "query": "最近采购订单明细",
        "total": 1,
        "request": {
            "intent": "order_detail",
            "question": "PO20260606002 订单明细",
            "filters": {"orderNo": "PO20260606002"},
        },
        "orders": [
            {
                "orderNo": "PO20260606002",
                "status": 2,
                "partnerName": "青岛科宝新材料科技有限公司",
                "requestNo": "PR20260606100224",
                "details": [
                    {"partName": "下模板", "specification": "706L*705W", "quantity": 1},
                    {"partName": "下垫板", "specification": "255L*226W", "quantity": 1},
                    {"partName": "上模板", "specification": "100L*100W", "quantity": 2},
                    {"partName": "上垫板", "specification": "120L*120W", "quantity": 3},
                ],
                "deliveryPlans": [{"deliveryNo": "PSD202606060002", "status": "shipping"}],
                "inbounds": [{"inboundNo": "IN202606060001", "status": 1}],
            }
        ],
        "dispatches": [],
        "deliveryPlans": [{"deliveryNo": "PSD202606060002", "status": "shipping"}],
        "arrivals": [],
        "inbounds": [{"inboundNo": "IN202606060001", "status": 1}],
        "errors": [],
    }
    message = procurement_query_presentation.query_message(result)
    structured_message = procurement_query_presentation.query_message(
        result,
        structured=True,
    )
    widgets = procurement_query_presentation.query_widgets(result)

    assert "查询条件" not in message
    assert "状态 2" not in message
    assert "交付中" in message
    assert "明细共 4 项" in message
    assert "独立送货" not in message
    assert "独立入库" not in message
    assert "详情已放到下方订单卡片" in structured_message
    assert "先看 3 项" not in structured_message
    assert widgets[0]["stats"][0] == {"label": "明细", "value": 4}
    assert widgets[0]["sections"][0]["columns"][0]["key"] == "orderNo"
    assert widgets[0]["sections"][0]["rows"][0]["orderNo"] == "PO20260606002"
    assert widgets[0]["sections"][1]["rows"][0]["name"] == "下模板"


def test_procurement_query_widgets_render_six_orders_without_truncation() -> None:
    widgets = procurement_query_presentation.query_widgets(
        {
            "status": "ok",
            "query": "最近采购订单",
            "request": {"intent": "list_orders", "filters": {}},
            "orders": [
                {
                    "orderNo": f"PO2026060600{index}",
                    "status": 2,
                    "partnerName": "测试供应商",
                    "details": [{"partName": f"物料{index}", "quantity": 1}],
                }
                for index in range(1, 7)
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }
    )

    assert len(widgets) == 1
    assert widgets[0]["type"] == "procurement.order.list"
    section = widgets[0]["sections"][0]
    assert section["total"] == 6
    assert section["truncated"] is False
    assert section["unit"] == "张"
    assert len(section["rows"]) == 6
    assert section["rows"][0]["orderNo"] == "PO20260606001"
    assert section["rows"][-1]["orderNo"] == "PO20260606006"


def test_procurement_query_widgets_limit_after_ten_orders() -> None:
    widgets = procurement_query_presentation.query_widgets(
        {
            "status": "ok",
            "query": "最近采购订单",
            "request": {"intent": "list_orders", "filters": {}},
            "orders": [
                {
                    "orderNo": f"PO20260606{index:04d}",
                    "status": 2,
                    "partnerName": "测试供应商",
                }
                for index in range(1, 12)
            ],
            "dispatches": [],
            "deliveryPlans": [],
            "arrivals": [],
            "inbounds": [],
            "errors": [],
        }
    )

    section = widgets[0]["sections"][0]
    assert section["total"] == 11
    assert section["truncated"] is True
    assert section["unit"] == "张"
    assert len(section["rows"]) == 10
    assert section["rows"][-1]["orderNo"] == "PO202606060010"
    assert "按状态筛选" in widgets[0]["subtitle"]


def test_procurement_non_query_intent_does_not_ask_for_upload_file() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="测试会话",
        state={"status": "created", "messages": []},
    )
    service = AgentService(_FakeSessionState(snapshot), _FakeEventBus(), llm=None)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="我要上传采购单下单",
            actor_role="buyer",
        )
    )

    assert response.decision == "workflow.procurement.unavailable"
    assert "只开放采购查询" in response.assistant_message
    assert "请先" not in response.assistant_message
    assert "Excel/CSV" not in response.assistant_message


def test_run_skill_normalizes_order_detail_response(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_query(self: ProcurementApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        captured.update(payload)
        return {
            "scope": {"type": "buyer"},
            "total": 1,
            "order": {
                "orderNo": "PO20260605-001",
                "status": "待接单",
                "partnerName": "测试供应商",
            },
            "details": [
                {
                    "materialName": "钢板",
                    "specification": "10mm",
                    "quantity": 2,
                }
            ],
        }

    monkeypatch.setattr(ProcurementApiClient, "query_procurement", fake_query)

    result = run_procurement_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="帮我查一下采购订单 PO20260605-001 的明细",
        query="PO20260605-001",
    )

    assert captured["intent"] == "order_detail"
    assert captured["filters"]["orderNo"] == "PO20260605-001"
    assert result["status"] == "ok"
    assert result["scope"] == {"type": "buyer"}
    assert result["total"] == 1
    assert result["orders"][0]["orderNo"] == "PO20260605-001"
    assert result["orders"][0]["details"][0]["materialName"] == "钢板"


def test_run_skill_requires_erp_current_user_token() -> None:
    result = run_procurement_query_skill(
        base_url="http://erp.local",
        token="",
        question="查一下我的采购订单",
    )

    assert result["status"] == "missing_token"
    assert "ERP 登录 token" in result["message"]


def test_run_skill_requires_order_no_for_order_detail() -> None:
    result = run_procurement_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="查一下订单明细",
    )

    assert result["status"] == "missing_order_no"
    assert "采购订单号" in result["message"]


def test_run_skill_reports_erp_auth_error_without_low_level_step(monkeypatch: Any) -> None:
    def fake_query(self: ProcurementApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        raise ProcurementApiError(
            "POST",
            "/api/ai/procurement/query",
            200,
            "用户token已失效，请重新登录",
        )

    monkeypatch.setattr(ProcurementApiClient, "query_procurement", fake_query)

    result = run_procurement_query_skill(
        base_url="http://erp.local",
        token="bad-token",
        question="查一下我的采购订单",
    )
    message = procurement_query_presentation.query_message(result)

    assert result["status"] == "erp_auth_error"
    assert "ERP 登录 token 已失效" in message
    assert "Admin-Token" in message
    assert "erp.procurement.query" not in message
