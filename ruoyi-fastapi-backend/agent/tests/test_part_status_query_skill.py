from __future__ import annotations

from typing import Any

from backend.app.agent.service import AgentService
from backend.app.agent.skills.part_status_query import (
    build_part_status_query_request,
    run_part_status_query_skill,
)
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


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


def test_agent_routes_part_status_tool_call() -> None:
    service = object.__new__(AgentService)

    decision = service._decision_from_tool_calls(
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

    decision = service._fallback_skill_route("查 M250238-P4 U2-13 零件状态", reason="test")

    assert decision.skill_name == "part_status_query"
    assert decision.payload == {"moldNo": "M250238-P4", "partNo": "U2-13", "projectNo": ""}


def test_agent_preempts_part_status_without_warehouse_inventory_code() -> None:
    service = object.__new__(AgentService)

    decision = service._preemptive_part_status_skill_route("查 M250238-P4 U2-13 零件状态")

    assert decision.skill_name == "part_status_query"
    assert decision.payload == {"moldNo": "M250238-P4", "partNo": "U2-13", "projectNo": ""}


def test_agent_does_not_preempt_inventory_material_status_as_part_status() -> None:
    service = object.__new__(AgentService)

    decision = service._preemptive_part_status_skill_route("M250250-P4 WJ000011零件状态")

    assert decision.skill_name is None
