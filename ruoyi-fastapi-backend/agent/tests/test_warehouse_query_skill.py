from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from backend.app.agent.service import AgentService
from backend.app.agent.skills.warehouse_query import (
    build_warehouse_query_request,
    run_warehouse_query_skill,
    warehouse_list_result,
)
from backend.app.llm import LLMResponse, MockLLM
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient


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


def _warehouse_snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="仓库人员常驻会话",
        state={
            "status": "created",
            "roleResidentKey": "warehouse_user",
            "roleResidentLabel": "仓库人员",
            "messages": [],
        },
    )


def test_warehouse_list_result_is_fixed_and_read_only() -> None:
    result = warehouse_list_result("都有哪些仓库")

    assert result["intent"] == "list_warehouses"
    assert result["warehouses"] == ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"]
    assert result["total"] == 5
    assert result["request"]["readOnly"] is True


def test_build_warehouse_part_request_for_scrap_without_mold() -> None:
    payload = build_warehouse_query_request(
        question="闲置库有什么",
        skill_name="warehouse_part_query",
        warehouse_name="闲置库",
    )

    assert payload == {
        "intent": "list_parts",
        "warehouseName": "闲置库",
        "moldNo": "",
        "question": "闲置库有什么",
        "readOnly": True,
    }


def test_agent_routes_llm_tool_call_to_warehouse_mold_query() -> None:
    service = object.__new__(AgentService)

    decision = service._decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "warehouse_mold_query",
                    "arguments": '{"warehouseName":"物料库"}',
                },
            }
        ],
        "物料库有哪些模具号",
    )

    assert decision.skill_name == "warehouse_mold_query"
    assert decision.payload == {"warehouseName": "物料库", "moldNo": ""}


def test_agent_fallback_routes_warehouse_mold_query() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("半成品库有哪些模具号", reason="test")

    assert decision.skill_name == "warehouse_mold_query"
    assert decision.payload == {"warehouseName": "半成品库", "moldNo": ""}


def test_agent_fallback_routes_part_query_with_mold() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("成品库 M250238-P4 有哪些零件", reason="test")

    assert decision.skill_name == "warehouse_part_query"
    assert decision.payload == {"warehouseName": "成品库", "moldNo": "M250238-P4"}


def test_agent_fallback_routes_scrap_query_without_mold() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("闲置库有什么", reason="test")

    assert decision.skill_name == "warehouse_part_query"
    assert decision.payload == {"warehouseName": "闲置库", "moldNo": ""}


def test_non_scrap_part_query_requires_mold_no(monkeypatch: Any) -> None:
    snapshot = _warehouse_snapshot()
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
        raise AssertionError("ERP query should not run without moldNo")

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fail_query)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="物料库有什么",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert response.decision == "warehouse.query.missing_mold_no"
    assert "模具号" in response.assistant_message


def test_entrust_warehouse_actor_can_use_warehouse_query() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="ERP 嵌入会话",
        state={
            "status": "created",
            "roleResidentKey": "",
            "roleResidentLabel": "",
            "messages": [],
        },
    )
    service = object.__new__(AgentService)

    assert service._can_use_warehouse_query(snapshot, "entrust_warehouse_user") is True


def test_run_warehouse_query_skill_calls_erp_endpoint(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def fake_query(self: ProcurementApiClient, payload: dict[str, Any]) -> dict[str, Any]:
        del self
        captured.update(payload)
        return {
            "status": "ok",
            "intent": "list_parts",
            "warehouseName": "闲置库",
            "rows": [{"materialName": "P20", "quantity": 2}],
            "columns": [{"key": "materialName", "label": "物料名称"}],
            "total": 1,
        }

    monkeypatch.setattr(ProcurementApiClient, "query_warehouse_inventory", fake_query)

    result = run_warehouse_query_skill(
        base_url="http://erp.local",
        token="erp-token",
        question="闲置库有什么",
        skill_name="warehouse_part_query",
        warehouse_name="闲置库",
    )

    assert captured["intent"] == "list_parts"
    assert captured["warehouseName"] == "闲置库"
    assert captured["readOnly"] is True
    assert result["status"] == "ok"
    assert result["rows"] == [{"materialName": "P20", "quantity": 2}]


def test_warehouse_query_widget_contains_all_rows() -> None:
    service = object.__new__(AgentService)
    result = {
        "status": "ok",
        "intent": "list_parts",
        "warehouseName": "成品库",
        "moldNo": "M250238-P4",
        "columns": [{"key": "partNo", "label": "零件编号"}],
        "rows": [{"partNo": "A"}, {"partNo": "B"}],
        "total": 2,
    }

    widgets = service._warehouse_query_widgets(result)

    assert widgets[0]["sections"][0]["rows"] == [{"partNo": "A"}, {"partNo": "B"}]
    assert widgets[0]["sections"][0]["truncated"] is False
