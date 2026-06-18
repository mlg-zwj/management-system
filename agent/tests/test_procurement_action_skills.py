from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.agent.skills.erp_context import normalize_erp_context
from backend.app.agent.skills.procurement_actions import (
    available_procurement_action_specs,
    run_procurement_action_skill,
)
from backend.app.llm import LLMResponse, MockLLM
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


def test_normalize_erp_context_from_get_info_payload() -> None:
    context = normalize_erp_context(
        {
            "user": {
                "userId": 8,
                "userName": "supplier01",
                "nickName": "供应商一",
                "partnerId": 920207,
                "partnerName": "测试供应商",
                "dept": {"deptId": 3, "deptName": "供应商门户"},
                "role": [{"roleKey": "supplier"}],
            },
            "roles": ["supplier_user"],
            "permissions": ["purchase:ai:reply"],
        }
    )

    assert context["scopeType"] == "supplier"
    assert context["userId"] == 8
    assert context["partnerId"] == 920207
    assert context["roleKeys"] == ["supplier", "supplier_user"]
    assert context["dept"] == {"deptId": 3, "deptName": "供应商门户"}
    assert context["permissions"] == ["purchase:ai:reply"]


def test_action_specs_document_write_boundaries() -> None:
    specs = {item["name"]: item for item in available_procurement_action_specs()}

    assert "dispatch_quote" in specs
    assert "supplier_reply" in specs
    assert "supplier" in specs["supplier_reply"]["allowedRoleKeys"]
    assert (
        specs["submit_quote_results"]["erpPath"]
        == "/api/agent/procurement/actions/quote-results"
    )
    assert "idempotencyFields" in specs["supplier_exception"]


def test_action_skill_requires_erp_token() -> None:
    result = run_procurement_action_skill(
        skill_name="supplier_reply",
        base_url="http://erp.local",
        token="",
        payload={"dispatchId": 11},
    )

    assert result["status"] == "missing_token"
    assert "ERP 登录 token" in result["message"]


def test_action_skill_calls_erp_with_idempotency(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_call(
        self: ProcurementApiClient,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        captured["base_url"] = self.base_url
        captured["token"] = self.token
        captured["path"] = path
        captured["payload"] = payload
        captured["idempotency_key"] = idempotency_key
        return {"message": "ok"}

    monkeypatch.setattr(ProcurementApiClient, "call_agent_procurement_endpoint", fake_call)

    result = run_procurement_action_skill(
        skill_name="supplier_reply",
        base_url="http://erp.local",
        token="erp-token",
        payload={"dispatchId": 11, "reply": {"accepted": True}},
    )

    assert result["status"] == "ok"
    assert captured["path"] == "/api/agent/procurement/actions/supplier-reply"
    assert captured["idempotency_key"] == "supplier_reply|11"
    assert captured["payload"]["skillName"] == "supplier_reply"
    assert captured["payload"]["idempotencyKey"] == "supplier_reply|11"
    assert captured["payload"]["replyType"] == "accept_order"


def test_action_skill_rejects_missing_business_payload(monkeypatch: Any) -> None:
    called = False

    def fake_call(
        self: ProcurementApiClient,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        nonlocal called
        called = True
        return {"message": "should not happen"}

    monkeypatch.setattr(ProcurementApiClient, "call_agent_procurement_endpoint", fake_call)

    result = run_procurement_action_skill(
        skill_name="supplier_reply",
        base_url="http://erp.local",
        token="erp-token",
        payload={"dispatchId": 11},
    )

    assert result["status"] == "invalid_payload"
    assert called is False
    assert result["errors"][0]["code"] == "missing_required_business_field"


def test_action_skill_rejects_role_mismatch_before_erp_call(monkeypatch: Any) -> None:
    called = False

    def fake_call(
        self: ProcurementApiClient,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        nonlocal called
        called = True
        return {"message": "should not happen"}

    monkeypatch.setattr(ProcurementApiClient, "call_agent_procurement_endpoint", fake_call)

    result = run_procurement_action_skill(
        skill_name="submit_quote_results",
        base_url="http://erp.local",
        token="erp-token",
        payload={
            "requestKey": "REQ-1",
            "quoteResults": [{"supplierCode": "S001", "totalPrice": 12}],
            "erpContext": {"roleKeys": ["supplier"]},
        },
    )

    assert result["status"] == "role_mismatch"
    assert called is False
    assert result["errors"][0]["roleKeys"] == ["supplier"]


def test_supplier_reply_requires_price_for_quote_submit() -> None:
    result = run_procurement_action_skill(
        skill_name="supplier_reply",
        base_url="http://erp.local",
        token="erp-token",
        payload={"dispatchId": 11, "replyType": "quote_submit", "reply": {"accepted": True}},
    )

    assert result["status"] == "invalid_payload"
    assert any(error["code"] == "missing_quote_price" for error in result["errors"])


def test_workbench_followup_payload_routes_to_procurement_action() -> None:
    service = AgentService(_FakeSessionState(SessionSnapshot(id=uuid4(), user_id=uuid4(), title="x", state={})), _FakeEventBus())
    content = (
        "请跟进采购工作台订单。\n"
        '采购跟单payload：{"eventType":"followup_inquiry_sent","status":"sent",'
        '"action":"send_inquiry","message":"请确认能否按期交付。",'
        '"dispatchId":88,"orderNo":"PO20260612001","supplierCode":"S001",'
        '"supplierName":"测试供应商","deadlineDate":"2026-06-18"}\n'
    )

    decision = service._fallback_skill_route(content, reason="test")

    assert decision.skill_name == "procurement_action.followup_status"
    assert decision.payload["dispatchId"] == 88
    assert decision.payload["orderNo"] == "PO20260612001"
    assert decision.payload["message"] == "请确认能否按期交付。"


def test_workbench_exception_payload_routes_to_procurement_action() -> None:
    service = AgentService(_FakeSessionState(SessionSnapshot(id=uuid4(), user_id=uuid4(), title="x", state={})), _FakeEventBus())
    content = (
        "请为采购订单上报交付异常。\n"
        '采购跟单payload：{"eventType":"followup_exception","status":"exception_reported",'
        '"action":"report_exception","message":"供应商反馈缺料，可能延期。",'
        '"orderSupplierId":"os-88","orderNo":"PO20260612001","supplierCode":"S001"}\n'
    )

    decision = service._fallback_skill_route(content, reason="test")

    assert decision.skill_name == "procurement_action.followup_status"
    assert decision.payload["orderSupplierId"] == "os-88"
    assert decision.payload["eventType"] == "followup_exception"
    assert decision.payload["action"] == "report_exception"


def test_workbench_exception_action_message_acknowledges_feedback() -> None:
    service = AgentService(_FakeSessionState(SessionSnapshot(id=uuid4(), user_id=uuid4(), title="x", state={})), _FakeEventBus())

    message = service._procurement_action_message(
        {
            "skillName": "followup_status",
            "status": "ok",
            "idempotencyKey": "followup_status|os-88",
            "request": {
                "eventType": "followup_exception",
                "status": "exception_reported",
                "action": "report_exception",
                "reason": "供应商反馈缺料，可能延期。",
                "orderSupplierId": "os-88",
                "orderNo": "PO20260612001",
                "supplierName": "测试供应商",
            },
            "response": {"status": "ok"},
        }
    )

    assert "收到异常上报，已反馈" in message
    assert "供应商「测试供应商」" in message
    assert "订单 PO20260612001" in message


def test_action_skill_surfaces_erp_auth_error(monkeypatch: Any) -> None:
    def fake_call(
        self: ProcurementApiClient,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        raise ProcurementApiError("POST", path, 403, "forbidden")

    monkeypatch.setattr(ProcurementApiClient, "call_agent_procurement_endpoint", fake_call)

    result = run_procurement_action_skill(
        skill_name="supplier_reply",
        base_url="http://erp.local",
        token="erp-token",
        payload={"dispatchId": 11, "reply": {"accepted": True}},
    )

    assert result["status"] == "erp_auth_error"
    assert "ERP 已拒绝" in result["message"]
    assert result["errors"][0]["statusCode"] == 403


def test_agent_routes_procurement_action_tool_and_loads_erp_context(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="动作会话",
        state={"status": "created", "messages": []},
    )
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_action",
                            "arguments": (
                                '{"skillName":"supplier_reply",'
                                '"payload":{"dispatchId":11,"reply":{"accepted":true}}}'
                            ),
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
            procurement_token="",
            llm_timeout_seconds=60.0,
        ),
    )
    monkeypatch.setattr(
        "backend.app.agent.service.run_erp_context_skill",
        lambda **_: {
            "status": "ok",
            "context": {"scopeType": "supplier", "roleKeys": ["supplier"], "partnerId": 920207},
            "errors": [],
        },
    )
    monkeypatch.setattr(
        "backend.app.agent.service.run_procurement_action_skill",
        lambda **kwargs: {
            "status": "ok",
            "skillName": kwargs["skill_name"],
            "idempotencyKey": "supplier_reply|11",
            "request": kwargs["payload"],
            "response": {"message": "ERP 已接收"},
            "errors": [],
        },
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="确认接单",
            actor_role="supplier",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "procurement.action.supplier_reply"
    assert "supplier_reply" in response.assistant_message
    assert "supplier_reply|11" in response.assistant_message
    context_events = [
        event
        for event in event_bus.events
        if event.type == "workflow.procurement.erp_context.loaded"
    ]
    assert context_events[-1].payload["context"]["partnerId"] == 920207
    action_events = [
        event
        for event in event_bus.events
        if event.type == "workflow.procurement.action.completed"
    ]
    assert action_events[-1].payload["status"] == "ok"


def test_workbench_followup_payload_preempts_llm_query_route(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="跟单会话",
        state={"status": "created", "messages": [], "roleContextKey": "purchase_user"},
    )
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output="{}",
                parsed_text=None,
                tool_calls=[
                    {
                        "type": "function",
                        "function": {
                            "name": "procurement_query",
                            "arguments": '{"query":"PO20260612001","intent":"order_detail"}',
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
            procurement_token="",
            llm_timeout_seconds=60.0,
        ),
    )
    monkeypatch.setattr(
        "backend.app.agent.service.run_erp_context_skill",
        lambda **_: {
            "status": "ok",
            "context": {"scopeType": "user", "roleKeys": ["purchase_user"]},
            "errors": [],
        },
    )
    action_calls: list[dict[str, Any]] = []

    def fake_procurement_action(**kwargs: Any) -> dict[str, Any]:
        action_calls.append(kwargs)
        return {
            "status": "ok",
            "skillName": kwargs["skill_name"],
            "idempotencyKey": "followup_status|88",
            "request": kwargs["payload"],
            "response": {"message": "ERP 已记录跟单询问"},
            "errors": [],
        }

    monkeypatch.setattr("backend.app.agent.service.run_procurement_action_skill", fake_procurement_action)
    content = (
        "请跟进采购工作台订单。\n"
        '采购跟单payload：{"eventType":"followup_inquiry_sent","status":"sent",'
        '"action":"send_inquiry","message":"请确认能否按期交付。",'
        '"dispatchId":88,"orderNo":"PO20260612001","supplierCode":"S001",'
        '"supplierName":"测试供应商","deadlineDate":"2026-06-18"}\n'
    )

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content=content,
            display_content="跟单 PO20260612001，供应商：测试供应商，交期：2026-06-18。",
            actor_role="buyer",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "procurement.action.followup_status"
    assert "followup_status" in response.assistant_message
    assert "已向供应商「测试供应商」发送跟单询问，订单 PO20260612001" in response.assistant_message
    assert "当前暂未收到供应商回复" in response.assistant_message
    assert action_calls[-1]["skill_name"] == "followup_status"
    assert action_calls[-1]["payload"]["dispatchId"] == 88
    messages = event_bus.events[0].payload
    assert messages["content"] == "跟单 PO20260612001，供应商：测试供应商，交期：2026-06-18。"
    route_events = [event for event in event_bus.events if event.type == "workflow.skill.routing.completed"]
    assert route_events[-1].payload["source"] == "explicit"


def test_agent_rejects_action_without_erp_token(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="动作会话",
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
                            "name": "procurement_action",
                            "arguments": (
                                '{"skillName":"supplier_reply","payload":{"dispatchId":11}}'
                            ),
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
            procurement_token="",
            llm_timeout_seconds=60.0,
        ),
    )
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="确认接单",
            actor_role="supplier",
            bearer_token=None,
        )
    )

    assert response.decision == "procurement.action.missing_token"
    assert "ERP 当前登录 token" in response.assistant_message


def test_agent_stops_procurement_action_when_active_role_disallows_skill(monkeypatch: Any) -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="动作会话",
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
                            "name": "procurement_action",
                            "arguments": (
                                '{"skillName":"submit_quote_results",'
                                '"payload":{"requestKey":"REQ-1",'
                                '"quoteResults":[{"supplierCode":"S001","totalPrice":12}]}}'
                            ),
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )

    context_called = False

    def fake_erp_context(**_: Any) -> dict[str, Any]:
        nonlocal context_called
        context_called = True
        return {"status": "ok", "context": {"roleKeys": ["supplier"]}, "errors": []}

    monkeypatch.setattr("backend.app.agent.service.run_erp_context_skill", fake_erp_context)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="把报价结果提交给 ERP",
            actor_role="supplier",
            bearer_token="erp-token",
        )
    )

    assert response.decision == "permission.denied.role_skill"
    assert "当前 activeRole 是 供应商" in response.assistant_message
    assert context_called is False
