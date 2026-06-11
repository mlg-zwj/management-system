from __future__ import annotations

from backend.app.agent.skills.outsource_query import build_outsource_query_request


def test_build_outsource_query_request_extracts_project_match_intent() -> None:
    request = build_outsource_query_request(
        question="查一下 E26-0001 有哪些匹配加工商",
        query="",
    )

    assert request["intent"] == "list_match_suppliers"
    assert request["filters"]["projectNo"] == "E26-0001"


def test_build_outsource_query_request_uses_batch_intent_and_filters() -> None:
    request = build_outsource_query_request(
        question="看一下委外批次状态",
        query="",
        intent="list_batches",
        filters={"moldNo": "M250238-P4", "statusText": "已发外"},
    )

    assert request["intent"] == "list_batches"
    assert request["filters"] == {"moldNo": "M250238-P4", "statusText": "已发外"}
