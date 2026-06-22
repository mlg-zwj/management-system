from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from backend.app.agent import role_runtime
from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.service import AgentService
from backend.app.agent.skills.warehouse_query import (
    build_warehouse_query_request,
    run_warehouse_query_skill,
    warehouse_list_result,
)
from backend.app.llm import LLMResponse, MockLLM
from backend.app.modules.warehouse.adapters import (
    query_presentation as warehouse_query_presentation,
)
from backend.app.services.session_state import SessionSnapshot
from backend.app.workflow.procurement.client import ProcurementApiClient
from module_admin.service.warehouse_ai_query_service import WarehouseAiQueryService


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


def _assistant_events(bus: _FakeEventBus) -> list[Any]:
    return [event for event in bus.events if getattr(event, "type", "") == "message.assistant.created"]


def _assistant_payloads(bus: _FakeEventBus) -> list[dict[str, Any]]:
    payloads: list[dict[str, Any]] = []
    for event in _assistant_events(bus):
        payload = getattr(event, "payload", None)
        if isinstance(payload, dict):
            payloads.append(payload)
    return payloads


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


def _warehouse_snapshot_with_context(context: dict[str, Any]) -> SessionSnapshot:
    snapshot = _warehouse_snapshot()
    return SessionSnapshot(
        id=snapshot.id,
        user_id=snapshot.user_id,
        title=snapshot.title,
        state={**snapshot.state, "warehouse_query_context": context},
    )


def _purchase_snapshot() -> SessionSnapshot:
    return SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={
            "status": "created",
            "roleResidentKey": "purchase_user",
            "roleResidentLabel": "采购人员",
            "messages": [],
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


def test_warehouse_list_result_is_fixed_and_read_only() -> None:
    result = warehouse_list_result("都有哪些仓库")

    assert result["intent"] == "list_warehouses"
    assert result["warehouses"] == ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"]
    assert result["total"] == 5
    assert result["request"]["readOnly"] is True


def test_agent_fallback_routes_view_warehouse_to_warehouse_list() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("查看仓库", reason="test")

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_warehouses", "warehouseName": "", "moldNo": ""}


def test_build_warehouse_part_request_for_scrap_without_mold() -> None:
    payload = build_warehouse_query_request(
        question="闲置库有什么",
        intent="list_parts",
        warehouse_name="闲置库",
    )

    assert payload == {
        "intent": "list_parts",
        "warehouseName": "闲置库",
        "moldNo": "",
        "question": "闲置库有什么",
        "readOnly": True,
    }


def test_build_find_mold_warehouses_request_is_read_only() -> None:
    payload = build_warehouse_query_request(
        question="M250238-P4 在哪些仓库",
        intent="find_mold_warehouses",
        mold_no="M250238-P4",
    )

    assert payload == {
        "intent": "find_mold_warehouses",
        "warehouseName": "",
        "moldNo": "M250238-P4",
        "question": "M250238-P4 在哪些仓库",
        "readOnly": True,
    }


def test_agent_routes_llm_tool_call_to_warehouse_mold_list() -> None:
    decision = skill_tool_calls.decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "warehouse_query",
                    "arguments": '{"intent":"list_molds","warehouseName":"\u7269\u6599\u5e93"}',
                },
            }
        ],
        "物料库有哪些模具号",
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_molds", "warehouseName": "物料库", "moldNo": ""}


def test_agent_routes_llm_tool_call_to_find_mold_warehouses() -> None:
    decision = skill_tool_calls.decision_from_tool_calls(
        [
            {
                "type": "function",
                "function": {
                    "name": "warehouse_query",
                    "arguments": '{"intent":"find_mold_warehouses","moldNo":"M250238-P4"}',
                },
            }
        ],
        "M250238-P4 在哪些仓库",
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload["intent"] == "find_mold_warehouses"
    assert decision.payload == {"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": "M250238-P4"}


def test_agent_fallback_routes_warehouse_mold_list() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("半成品库有哪些模具号", reason="test")
    material_decision = service._fallback_skill_route("物料库有什么", reason="test")
    bare_material_decision = service._fallback_skill_route("物料库", reason="test")

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_molds", "warehouseName": "半成品库", "moldNo": ""}
    assert material_decision.skill_name == "warehouse_query"
    assert material_decision.payload == {"intent": "list_molds", "warehouseName": "物料库", "moldNo": ""}
    assert bare_material_decision.skill_name == "warehouse_query"
    assert bare_material_decision.payload == {"intent": "list_molds", "warehouseName": "物料库", "moldNo": ""}


def test_agent_fallback_routes_find_mold_warehouses_without_warehouse() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("M250238-P4 在哪个仓库", reason="test")
    plural_decision = service._fallback_skill_route("M250238-P4 在哪些仓库", reason="test")

    assert decision.skill_name == "warehouse_query"
    assert decision.payload["intent"] == "find_mold_warehouses"
    assert decision.payload == {"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": "M250238-P4"}
    assert plural_decision.skill_name == "warehouse_query"
    assert plural_decision.payload["intent"] == "find_mold_warehouses"
    assert plural_decision.payload == {"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": "M250238-P4"}


def test_agent_fallback_routes_part_query_with_mold() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("成品库 M250238-P4 有哪些零件", reason="test")

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_parts", "warehouseName": "成品库", "moldNo": "M250238-P4"}


def test_agent_fallback_routes_scrap_query_without_mold() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("闲置库有什么", reason="test")

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_parts", "warehouseName": "闲置库", "moldNo": ""}


def test_agent_context_routes_multi_warehouse_selection_to_part_query() -> None:
    service = object.__new__(AgentService)
    snapshot = _warehouse_snapshot_with_context(
        {
            "lastIntent": "find_mold_warehouses",
            "lastMoldNo": "M250238-P4",
            "matchedWarehouses": [
                {"warehouseName": "物料库", "total": 3},
                {"warehouseName": "成品库", "total": 2},
            ],
            "pendingSelection": {"type": "warehouse_for_mold", "moldNo": "M250238-P4"},
        }
    )

    decision = service._fallback_skill_route(
        "查第二个仓库的零件明细",
        reason="test",
        snapshot=snapshot,
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_parts", "warehouseName": "成品库", "moldNo": "M250238-P4"}
    assert decision.source == "context"


def test_agent_context_routes_mold_after_warehouse_mold_list_to_part_query() -> None:
    service = object.__new__(AgentService)
    snapshot = _warehouse_snapshot_with_context(
        {
            "lastIntent": "list_molds",
            "lastWarehouseName": "物料库",
            "matchedWarehouses": [{"warehouseName": "物料库", "total": 1}],
        }
    )

    decision = service._fallback_skill_route(
        "M250238-P4",
        reason="test",
        snapshot=snapshot,
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_parts", "warehouseName": "物料库", "moldNo": "M250238-P4"}
    assert decision.source == "context"


def test_agent_fallback_does_not_guess_warehouse_for_bare_mold_without_context() -> None:
    service = object.__new__(AgentService)

    decision = service._fallback_skill_route("M250238-P4", reason="test")

    assert decision.skill_name is None


def test_agent_context_routes_previous_mold_and_warehouse_followups() -> None:
    service = object.__new__(AgentService)
    snapshot = _warehouse_snapshot_with_context(
        {
            "lastIntent": "list_parts",
            "lastWarehouseName": "半成品库",
            "lastMoldNo": "M250238-P4",
            "matchedWarehouses": [{"warehouseName": "半成品库", "total": 2}],
        }
    )

    part_decision = service._fallback_skill_route(
        "这个模具的零件明细",
        reason="test",
        snapshot=snapshot,
    )
    mold_decision = service._fallback_skill_route(
        "这个仓库有哪些模具号",
        reason="test",
        snapshot=snapshot,
    )

    assert part_decision.skill_name == "warehouse_query"
    assert part_decision.payload == {"intent": "list_parts", "warehouseName": "半成品库", "moldNo": "M250238-P4"}
    assert mold_decision.skill_name == "warehouse_query"
    assert mold_decision.payload == {"intent": "list_molds", "warehouseName": "半成品库", "moldNo": ""}


def test_material_warehouse_generic_query_lists_molds(monkeypatch: Any) -> None:
    snapshot = _warehouse_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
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
            "intent": "list_molds",
            "warehouseName": kwargs["warehouse_name"],
            "moldNos": ["M250238-P4"],
            "columns": [{"key": "moldNo", "label": "模具号"}],
            "rows": [{"moldNo": "M250238-P4", "count": 54}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="物料库有什么",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert captured["intent"] == "list_molds"
    assert captured["warehouse_name"] == "物料库"
    assert captured["mold_no"] == ""
    assert response.decision == "warehouse.query.list_molds"
    assistant_payload = _assistant_payloads(event_bus)[-1]
    assert assistant_payload["widgets"][0]["sections"][0]["rows"][0]["moldNo"] == "M250238-P4"


def test_disallowed_llm_scheduling_tool_falls_back_to_warehouse_query(monkeypatch: Any) -> None:
    snapshot = _warehouse_snapshot()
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
                            "name": "scheduling_query",
                            "arguments": '{"intent":"list_orders","query":"物料库","filters":{}}',
                        },
                    }
                ],
                finish_reason="tool_calls",
            )
        ),
    )
    captured: dict[str, Any] = {}

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {
            "status": "ok",
            "intent": "list_molds",
            "warehouseName": kwargs["warehouse_name"],
            "moldNos": ["M250238-P4"],
            "columns": [{"key": "moldNo", "label": "模具号"}],
            "rows": [{"moldNo": "M250238-P4", "count": 54}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="物料库",
            bearer_token="erp-token",
            actor_role="warehouse_user",
        )
    )

    assert captured["intent"] == "list_molds"
    assert captured["warehouse_name"] == "物料库"
    assert response.decision == "warehouse.query.list_molds"
    assert response.decision != "permission.denied.scheduling_query"


def test_warehouse_role_preflight_routes_bare_warehouse_before_llm() -> None:
    service = object.__new__(AgentService)
    snapshot = _warehouse_snapshot()

    decision = service._role_scoped_preflight_route(
        "半成品库",
        active_role_key="warehouse_user",
        reason="test",
        snapshot=snapshot,
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {"intent": "list_molds", "warehouseName": "半成品库", "moldNo": ""}


def test_warehouse_role_preflight_routes_bare_mold_before_llm() -> None:
    service = object.__new__(AgentService)
    snapshot = _warehouse_snapshot()

    decision = service._role_scoped_preflight_route(
        "M250250-P4",
        active_role_key="warehouse_user",
        reason="test",
        snapshot=snapshot,
    )

    assert decision.skill_name == "warehouse_query"
    assert decision.payload == {
        "intent": "find_mold_warehouses",
        "warehouseName": "",
        "moldNo": "M250250-P4",
    }


def test_non_scrap_part_detail_query_requires_mold_no(monkeypatch: Any) -> None:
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
            content="物料库零件明细",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert response.decision == "warehouse.query.missing_mold_no"
    assert "模具号" in response.assistant_message


def test_purchase_user_can_route_warehouse_query_without_permission_denied(monkeypatch: Any) -> None:
    snapshot = _purchase_snapshot()
    event_bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        event_bus,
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
            "intent": "list_molds",
            "warehouseName": kwargs["warehouse_name"],
            "moldNos": ["M250238-P4", "M250238-P7"],
            "columns": [{"key": "moldNo", "label": "模具号"}],
            "rows": [
                {"moldNo": "M250238-P4", "count": 54},
                {"moldNo": "M250238-P7", "count": 66},
            ],
            "total": 2,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查物料库库存",
            bearer_token="erp-token",
            actor_role="buyer",
        )
    )

    assert captured["intent"] == "list_molds"
    assert captured["warehouse_name"] == "物料库"
    assert captured["mold_no"] == ""
    assert response.decision == "warehouse.query.list_molds"
    assert response.decision != "permission.denied.warehouse_query"
    assistant_payload = _assistant_payloads(event_bus)[-1]
    assert [row["moldNo"] for row in assistant_payload["widgets"][0]["sections"][0]["rows"]] == [
        "M250238-P4",
        "M250238-P7",
    ]


def test_purchase_user_can_use_warehouse_query_gate() -> None:
    snapshot = _purchase_snapshot()

    assert role_runtime.can_use_warehouse_query(snapshot, "buyer") is True


def test_key_internal_roles_can_execute_warehouse_query(monkeypatch: Any) -> None:
    role_cases = (
        ("design_manager", "设计主管"),
        ("purchase_user", "采购人员"),
        ("purchase_manager", "采购主管"),
        ("warehouse_user", "仓库人员"),
    )
    calls: list[tuple[str, str]] = []

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        calls.append((str(kwargs["intent"]), str(kwargs["mold_no"])))
        return {
            "status": "ok",
            "intent": "find_mold_warehouses",
            "moldNo": kwargs["mold_no"],
            "columns": [{"key": "warehouseName", "label": "仓库"}],
            "rows": [{"warehouseName": "物料库", "count": 3}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)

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
                content="M250238-P4 查库",
                bearer_token="erp-token",
                actor_role=role_key,
            )
        )

        assert response.decision == "warehouse.query.find_mold_warehouses"
        assert response.decision != "permission.denied.warehouse_query"

    assert calls == [("find_mold_warehouses", "M250238-P4")] * len(role_cases)


def test_legacy_entrust_warehouse_actor_cannot_use_warehouse_query() -> None:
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
    assert role_runtime.can_use_warehouse_query(snapshot, "entrust_warehouse_user") is False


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
        intent="list_parts",
        warehouse_name="闲置库",
    )

    assert captured["intent"] == "list_parts"
    assert captured["warehouseName"] == "闲置库"
    assert captured["readOnly"] is True
    assert result["status"] == "ok"
    assert result["rows"] == [{"materialName": "P20", "quantity": 2}]


def test_warehouse_query_widget_contains_all_rows() -> None:
    result = {
        "status": "ok",
        "intent": "list_parts",
        "warehouseName": "成品库",
        "moldNo": "M250238-P4",
        "columns": [{"key": "partNo", "label": "零件编号"}],
        "rows": [{"partNo": "A"}, {"partNo": "B"}],
        "total": 2,
    }

    widgets = warehouse_query_presentation.warehouse_query_widgets(result)

    assert widgets[0]["sections"][0]["rows"] == [{"partNo": "A"}, {"partNo": "B"}]
    assert widgets[0]["sections"][0]["truncated"] is False


def test_material_warehouse_mold_count_uses_material_rows_only() -> None:
    sql = WarehouseAiQueryService._material_warehouse_mold_sources_sql()

    assert "FROM material" in sql
    assert "FROM material_requirement" not in sql
    assert "FROM material_batch" not in sql


def test_material_warehouse_detail_keeps_shared_follower_metadata() -> None:
    rows = WarehouseAiQueryService._normalize_material_rows(
        [
            {
                "material_id": 1,
                "mold_id": 10,
                "part_id": 100,
                "material_no": "GL000054",
                "material_name": "Cr12mov",
                "material_category": "steel_plate",
                "ownership_mode": "direct_assign",
                "specification": "706.52 * 705.78 * 70.46",
                "stock_quantity": 0,
                "unit": "PCS",
                "status": "active",
                "board_part_code": "DIE-01",
                "board_part_name": "下模板",
            },
            {
                "material_id": 2,
                "mold_id": 10,
                "part_id": 101,
                "material_no": "GL000055",
                "material_name": "Cr12mov",
                "material_category": "steel_plate",
                "ownership_mode": "direct_assign",
                "specification": "706.52 * 705.78 * 70.46",
                "stock_quantity": 0,
                "unit": "PCS",
                "status": "active",
                "board_part_code": "PS2-01",
                "board_part_name": "下脱板",
            },
        ],
        [
            {
                "requirement_id": 11,
                "material_id": 1,
                "part_id": 100,
                "scope_type": "shared_group",
                "shared_group_code": "DIE-01",
                "board_part_code": "DIE-01",
                "board_part_name": "下模板",
                "material_category": "steel_plate",
                "material_no": "GL000054",
                "requirement_part_no": "DIE-01",
                "requirement_part_name": "下模板",
            },
            {
                "requirement_id": 12,
                "material_id": 1,
                "part_id": 101,
                "scope_type": "shared_group",
                "shared_group_code": "DIE-01",
                "board_part_code": "DIE-01",
                "board_part_name": "下模板",
                "material_category": "steel_plate",
                "material_no": "GL000054",
                "requirement_part_no": "PS2-01",
                "requirement_part_name": "下脱板",
            },
        ],
        [],
    )

    parent = next(row for row in rows if row["materialNo"] == "GL000054")
    child = parent["children"][0]

    assert parent["demandTypeLabel"] == "共料主板"
    assert parent["ownershipModeLabel"] == "直接归属"
    assert parent["sharedGroupCode"] == "DIE-01"
    assert parent["sharedBoardPartCode"] == "DIE-01"
    assert child["demandTypeLabel"] == "拼料板"
    assert child["partNo"] == "PS2-01"
    assert child["parentMaterialNo"] == "GL000054"
    assert child["sourceMaterialNo"] == "GL000055"
    assert child["sharedGroupCode"] == "DIE-01"
    assert child["sharedBoardPartCode"] == "DIE-01"


def test_warehouse_matched_warehouses_interaction_contains_options() -> None:
    result = {
        "status": "ok",
        "intent": "find_mold_warehouses",
        "moldNo": "M250238-P4",
        "columns": [{"key": "warehouseName", "label": "仓库"}],
        "rows": [
            {"warehouseName": "物料库", "count": 3},
            {"warehouseName": "成品库", "count": 2},
        ],
        "total": 2,
    }

    interaction = warehouse_query_presentation.warehouse_matched_warehouses_interaction(result)

    assert interaction is not None
    assert interaction["type"] == "select"
    assert interaction["actionType"] == "warehouse.query.select_warehouse"
    assert interaction["values"] == {"moldNo": "M250238-P4"}
    assert [item["value"] for item in interaction["options"]] == ["物料库", "成品库"]


def test_warehouse_find_mold_response_uses_widgets_and_select_interaction(monkeypatch: Any) -> None:
    snapshot = _warehouse_snapshot()
    bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"普通回复"}',
                parsed_text="普通回复",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        assert kwargs["intent"] == "find_mold_warehouses"
        return {
            "status": "ok",
            "intent": "find_mold_warehouses",
            "moldNo": kwargs["mold_no"],
            "columns": [
                {"key": "warehouseName", "label": "仓库"},
                {"key": "count", "label": "有效库存数"},
            ],
            "rows": [
                {"warehouseName": "物料库", "count": 3},
                {"warehouseName": "成品库", "count": 2},
            ],
            "total": 2,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="M250238-P4 查库",
            bearer_token="erp-token",
            actor_role="warehouse_user",
        )
    )

    assert response.decision == "warehouse.query.find_mold_warehouses"
    assert "请在下方选择仓库" in response.assistant_message
    assert "|" not in response.assistant_message
    assistant_payload = _assistant_events(bus)[-1].payload
    assert assistant_payload["widgets"][0]["sections"][0]["rows"][0]["warehouseName"] == "物料库"
    assert assistant_payload["interaction"]["type"] == "select"
    assert assistant_payload["interaction"]["options"][0]["value"] == "物料库"


def test_warehouse_find_mold_single_match_does_not_auto_drill(monkeypatch: Any) -> None:
    snapshot = _warehouse_snapshot()
    bus = _FakeEventBus()
    service = AgentService(
        _FakeSessionState(snapshot),
        bus,
        llm=MockLLM(
            response=LLMResponse(
                raw_output='{"message":"普通回复"}',
                parsed_text="普通回复",
                tool_calls=[],
                finish_reason="stop",
            )
        ),
    )
    calls: list[str] = []

    def fake_run(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs["intent"])
        if kwargs["intent"] != "find_mold_warehouses":
            raise AssertionError("single match should not auto-drill into list_parts")
        return {
            "status": "ok",
            "intent": "find_mold_warehouses",
            "moldNo": kwargs["mold_no"],
            "columns": [{"key": "warehouseName", "label": "仓库"}],
            "rows": [{"warehouseName": "物料库", "count": 3}],
            "total": 1,
        }

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fake_run)

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="M250238-P4 查库",
            bearer_token="erp-token",
            actor_role="warehouse_user",
        )
    )

    assert calls == ["find_mold_warehouses"]
    assert response.decision == "warehouse.query.find_mold_warehouses"
    assistant_payload = _assistant_events(bus)[-1].payload
    assert assistant_payload["interaction"]["type"] == "select"
    assert assistant_payload["interaction"]["options"][0]["value"] == "物料库"


def test_incomplete_warehouse_mold_no_asks_for_full_code(monkeypatch: Any) -> None:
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
        raise AssertionError("ERP query should not run for incomplete moldNo")

    monkeypatch.setattr("backend.app.agent.service.run_warehouse_query_skill", fail_query)
    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="M250238 查库",
            bearer_token="erp-token",
            actor_role="warehouse_user",
        )
    )

    assert response.decision == "warehouse.query.incomplete_code"
    assert "模具号" in response.assistant_message


def test_agent_context_invalid_warehouse_selection_prompts_again() -> None:
    snapshot = _warehouse_snapshot_with_context(
        {
            "lastIntent": "find_mold_warehouses",
            "lastMoldNo": "M250238-P4",
            "matchedWarehouses": [
                {"warehouseName": "物料库", "total": 3},
                {"warehouseName": "成品库", "total": 2},
            ],
            "pendingSelection": {"type": "warehouse_for_mold", "moldNo": "M250238-P4"},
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

    response = _run(
        service.handle_message(
            session_id=str(snapshot.id),
            content="查第九个仓库",
            bearer_token="erp-token",
            actor_role="warehouse_user",
        )
    )

    assert response.decision == "warehouse.selection.invalid"
    assert "M250238-P4" in response.assistant_message
