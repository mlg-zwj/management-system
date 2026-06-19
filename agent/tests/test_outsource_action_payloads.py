from __future__ import annotations

from backend.app.modules.outsource.adapters import action_payloads


def test_infer_outsource_actions_keeps_decision_and_inquiry_sequence() -> None:
    assert action_payloads.infer_outsource_actions("E26-0001 确认委外并询价加工商") == [
        "submit_decision",
        "batch_inquiry",
    ]


def test_build_batch_inquiry_payload_extracts_project_and_supplier_ids() -> None:
    payload = action_payloads.build_outsource_action_payload(
        action="batch_inquiry",
        question="E26-0001 给加工方#1 供应商#3 发询价",
        payload={"maxSuppliers": 3, "title": "热处理询价"},
    )

    assert payload["action"] == "batch_inquiry"
    assert payload["projectNo"] == "E26-0001"
    assert payload["supplierIds"] == [1, 3]
    assert payload["maxSuppliers"] == 3
    assert payload["title"] == "热处理询价"
    assert "deadline" in payload


def test_build_award_payload_extracts_supplier_name_hint() -> None:
    payload = action_payloads.build_outsource_action_payload(
        action="award_order",
        question="E26-0002 定标给华东热处理",
    )

    assert payload["projectNo"] == "E26-0002"
    assert payload["supplierName"] == "华东热处理"


def test_build_material_ship_payload_extracts_order_and_logistics() -> None:
    payload = action_payloads.build_outsource_action_payload(
        action="material_ship",
        question="EO-20260619-001 发料",
        payload={"logistics_company": "顺丰", "tracking_no": "SF123", "remark": "今日发出"},
    )

    assert payload["orderNo"] == "EO-20260619-001"
    assert payload["logisticsCompany"] == "顺丰"
    assert payload["trackingNo"] == "SF123"
    assert payload["remark"] == "今日发出"


def test_build_exception_payload_extracts_mold_and_description() -> None:
    payload = action_payloads.build_outsource_action_payload(
        action="report_exception",
        question="模具号 M250238-P4 委外延期，上报异常",
        payload={"description": "供应商延期", "exception_type": "delay", "severity": "high"},
    )

    assert payload["moldNo"] == "M250238-P4"
    assert payload["description"] == "供应商延期"
    assert payload["exceptionType"] == "delay"
    assert payload["severity"] == "high"


def test_tool_action_request_normalizes_llm_arguments() -> None:
    request = action_payloads.tool_action_request(
        {
            "skill_name": "batch_inquiry",
            "payload": {"projectNo": "E26-0001"},
        }
    )

    assert request == {
        "skillName": "batch_inquiry",
        "payload": {"projectNo": "E26-0001"},
    }
    assert action_payloads.tool_action_request({"skillName": "award_order", "payload": []}) == {
        "skillName": "award_order",
        "payload": {},
    }


def test_sequence_actions_normalizes_action_list() -> None:
    assert action_payloads.sequence_actions({"actions": ["submit_decision", 2]}) == [
        "submit_decision",
        "2",
    ]
    assert action_payloads.sequence_actions({"actions": "submit_decision"}) == []
