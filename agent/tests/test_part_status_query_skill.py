from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.service import AgentService
from backend.app.agent.skills.part_status_query import (
    build_part_status_query_request,
    run_part_status_query_skill,
)
from backend.app.llm import LLMResponse, MockLLM
from backend.app.modules.part_status.adapters import (
    query_intent as part_status_query_intent,
)
from backend.app.modules.part_status.adapters import (
    query_presentation as part_status_query_presentation,
)
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


class _FakeSessionState:
    def __init__(self, snapshot: SessionSnapshot) -> None:
        self.snapshot = snapshot

    async def get_session(self, _session_id: str) -> SessionSnapshot:
        return self.snapshot

    async def patch_state(self, _session_id: str, patch: dict[str, Any]) -> SessionSnapshot:
        self.snapshot = SessionSnapshot(
            id=self.snapshot.id,
            user_id=self.snapshot.user_id,
            title=self.snapshot.title,
            state={**self.snapshot.state, **patch},
        )
        return self.snapshot


class _FakeEventBus:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, event: Any) -> Any:
        self.events.append(event)
        return event


def _decision(**kwargs: Any) -> dict[str, Any]:
    return kwargs


def _run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def _purchase_snapshot(state_patch: dict[str, Any] | None = None) -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "status": "created",
            "roleResidentKey": "purchase_user",
            "roleResidentLabel": "采购人员",
            "messages": [],
            **(state_patch or {}),
        },
    )


def _role_snapshot(role_key: str, label: str) -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title=f"{label}常驻会话",
        state={
            "status": "created",
            "roleResidentKey": role_key,
            "roleResidentLabel": label,
            "messages": [],
        },
    )


def test_build_part_status_request_is_read_only() -> None:
    payload = build_part_status_query_request(
        question="查 M250238-P4 UB-08 零件状态",
        mold_no="M250238-P4",
        part_no="UB-08",
    )

    assert payload == {
        "intent": "part_status_query",
        "moldNo": "M250238-P4",
        "partNo": "UB-08",
        "projectNo": "",
        "question": "查 M250238-P4 UB-08 零件状态",
        "readOnly": True,
    }


def test_run_part_status_query_skill_calls_erp_endpoint(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_query(self: ProcurementApiClient, **kwargs: Any) -> dict[str, Any]:
        del self
        captured.update(kwargs)
        return {
            "query": {"moldNo": "M250238-P4", "partNo": "UB-08"},
            "part": {"partName": "上垫板"},
            "currentStatus": {"label": "待开工", "description": "WO202606120003：待开工 / 待排产"},
            "quantitySummary": {"totalQty": 1, "unit": "件"},
            "summary": {"sourceCount": 8},
        }

    monkeypatch.setattr(ProcurementApiClient, "query_part_status", fake_query)

    result = run_part_status_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="查状态",
        mold_no="M250238-P4",
        part_no="UB-08",
        project_no="",
    )

    assert captured == {"mold_no": "M250238-P4", "part_no": "UB-08", "project_no": None}
    assert result["status"] == "ok"
    assert result["request"]["readOnly"] is True
    assert result["currentStatus"]["label"] == "待开工"


def test_run_part_status_query_skill_maps_auth_error(monkeypatch: Any) -> None:
    def fake_query(self: ProcurementApiClient, **_kwargs: Any) -> dict[str, Any]:
        del self
        raise ProcurementApiError("GET", "/part-status/query", 403, "Forbidden")

    monkeypatch.setattr(ProcurementApiClient, "query_part_status", fake_query)

    result = run_part_status_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="查状态",
        mold_no="M250238-P4",
        part_no="UB-08",
    )

    assert result["status"] == "erp_auth_error"
    assert "缺少零件状态查询权限" in result["message"]


def test_agent_routes_llm_tool_call_to_part_status_query() -> None:
    decision = skill_tool_calls.decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "part_status_query",
                    "arguments": '{"moldNo":"M250238-P4","partNo":"UB-08"}',
                },
            }
        ],
        "查 M250238-P4 UB-08 零件状态",
    )

    assert decision.skill_name == "part_status_query"
    assert decision.payload == {"moldNo": "M250238-P4", "partNo": "UB-08", "projectNo": ""}


def test_agent_fallback_routes_part_status_with_mold_and_part() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("查 M250238-P4 UB-08 零件状态", reason="test")

    assert decision.skill_name == "part_status_query"
    assert decision.payload == {"moldNo": "M250238-P4", "partNo": "UB-08", "projectNo": ""}


def test_part_status_fallback_skill_route_builds_decision() -> None:
    decision = part_status_query_intent.fallback_skill_route(
        "查 M250238-P4 UB-08 零件状态",
        reason="test",
        decision_factory=_decision,
    )

    assert decision == {
        "skill_name": "part_status_query",
        "query": "M250238-P4 UB-08",
        "payload": {"moldNo": "M250238-P4", "partNo": "UB-08", "projectNo": ""},
        "source": "fallback",
        "error": "test",
    }


def test_agent_fallback_routes_part_status_with_letter_digit_part_no() -> None:
    service = object.__new__(AgentService)

    samples = {
        "查 M250238-P4 U2-13零件的状态": "U2-13",
        "M250238-P4，零件U2-13的状态": "U2-13",
        "M250238-P4，零件号U2-13的状态": "U2-13",
        "查 M250238-P4 A1-02 零件状态": "A1-02",
        "查 M250238-P4 U2_13 零件状态": "U2_13",
    }

    for content, part_no in samples.items():
        decision = service._fallback_skill_route(content, reason="test")
        assert decision.skill_name == "part_status_query"
        assert decision.payload == {"moldNo": "M250238-P4", "partNo": part_no, "projectNo": ""}


def test_part_status_part_extraction_masks_mold_no_and_business_docs() -> None:
    assert part_status_query_intent.extract_part_no("M250238-P4") == ""
    assert part_status_query_intent.extract_part_no("查 M250238-P4 零件状态") == ""
    assert part_status_query_intent.extract_part_no("WO202606120003") == ""
    assert part_status_query_intent.extract_part_no("PO20260606001") == ""


def test_missing_part_no_asks_followup_and_does_not_call_erp(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot()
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

    def fail_query(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("ERP query should not run without partNo")

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fail_query)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查 M250238-P4 零件状态",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert response.decision == "part_status.query.missing_partNo"
    assert "零件号" in response.assistant_message


def test_key_internal_roles_can_execute_part_status_query(monkeypatch: Any) -> None:
    role_cases = (
        ("design_manager", "设计主管"),
        ("purchase_user", "采购人员"),
        ("purchase_manager", "采购主管"),
        ("warehouse_user", "仓库人员"),
    )
    calls: list[tuple[str, str]] = []

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        calls.append((str(kwargs["mold_no"]), str(kwargs["part_no"])))
        return {
            "status": "ok",
            "query": {"moldNo": kwargs["mold_no"], "partNo": kwargs["part_no"], "projectNo": ""},
            "part": {"partName": "上垫板"},
            "currentStatus": {"label": "待开工", "description": "WO202606120003：待开工 / 待排产"},
            "quantitySummary": {"totalQty": 1, "unit": "件"},
            "sourceRows": [{"docNo": "WO202606120003"}],
        }

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fake_run)

    for role_key, label in role_cases:
        snapshot = _role_snapshot(role_key, label)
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

        response = _run(
            service.handle_message(
                session_id=str(snapshot.id),
                content="查 M250238-P4 UB-08 零件状态",
                bearer_token="erp-token",
                actor_role=role_key,
            )
        )

        assert response.decision == "part_status.query.ok"
        assert response.decision != "permission.denied.role_skill"
        assert "当前状态：待开工" in response.assistant_message

    assert calls == [("M250238-P4", "UB-08")] * len(role_cases)


def test_pending_context_merges_followup_part_no(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot(
        {
            "part_status_query_context": {
                "pendingQuery": {
                    "type": "part_status_query",
                    "moldNo": "M250238-P4",
                    "partNo": "",
                    "projectNo": "",
                    "missing": ["partNo"],
                }
            }
        }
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

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": {"moldNo": kwargs["mold_no"], "partNo": kwargs["part_no"], "projectNo": ""},
            "part": {"partName": "上垫板", "drawingNo": "-", "drawingVersion": ""},
            "currentStatus": {"label": "待开工", "description": "WO202606120003：待开工 / 待排产"},
            "quantitySummary": {"totalQty": 1, "unit": "件"},
            "summary": {"sourceCount": 8},
            "sourceRows": [{"docNo": "WO202606120003"}],
        }

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fake_run)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="UB-08",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert captured["mold_no"] == "M250238-P4"
    assert captured["part_no"] == "UB-08"
    assert response.decision == "part_status.query.ok"
    assert "当前状态：待开工" in response.assistant_message
    assert "来源记录" not in response.assistant_message
    assert "图号/版本" not in response.assistant_message
    assert "总数量：1件" in response.assistant_message


def test_pending_context_merges_followup_letter_digit_part_no(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot(
        {
            "part_status_query_context": {
                "pendingQuery": {
                    "type": "part_status_query",
                    "moldNo": "M250238-P4",
                    "partNo": "",
                    "projectNo": "",
                    "missing": ["partNo"],
                }
            }
        }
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

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "query": {"moldNo": kwargs["mold_no"], "partNo": kwargs["part_no"], "projectNo": ""},
            "part": {"partName": "上垫板"},
            "currentStatus": {"label": "待开工", "description": "WO202606120003：待开工 / 待排产"},
            "quantitySummary": {"totalQty": 1, "unit": "件"},
            "sourceRows": [{"docNo": "WO202606120003"}],
        }

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fake_run)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="U2-13",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert captured["mold_no"] == "M250238-P4"
    assert captured["part_no"] == "U2-13"
    assert response.decision == "part_status.query.ok"


def test_ambiguous_part_status_part_no_asks_confirmation(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot()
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

    def fail_query(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("ERP query should not run for ambiguous partNo")

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fail_query)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查 M250238-P4 U2-13 和 A1-02 零件状态",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert response.decision == "part_status.query.ambiguous_partNo"
    assert "U2-13" in response.assistant_message
    assert "A1-02" in response.assistant_message


def test_incomplete_part_status_code_asks_for_full_code(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot()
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

    def fail_query(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("ERP query should not run for incomplete codes")

    monkeypatch.setattr("backend.app.agent.service.run_part_status_query_skill", fail_query)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查 M250238 U2- 零件状态",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert response.decision == "part_status.query.incomplete_code"
    assert "模具号" in response.assistant_message
    assert "零件号" in response.assistant_message


def test_production_planner_part_status_does_not_route_to_scheduling() -> None:
    service = object.__new__(AgentService)

    decision = service._role_scoped_preflight_route(
        "查 M250238-P4 U2-13 零件状态",
        active_role_key="production_planner",
        reason="test",
    )

    assert decision.skill_name == "part_status_query"
    assert decision.payload == {"moldNo": "M250238-P4", "partNo": "U2-13", "projectNo": ""}


def test_part_status_message_handles_empty_result() -> None:
    message = part_status_query_presentation.query_message(
        {
            "status": "ok",
            "query": {"moldNo": "M250238-P4", "partNo": "UB-08"},
            "part": None,
            "sourceRows": [],
            "currentStatus": {
                "label": "未查询到状态来源",
                "description": "当前模具号和零件号未匹配到已接入的数据源",
            },
        }
    )

    assert "未查询到状态来源" in message
    assert "M250238-P4 / UB-08" in message
