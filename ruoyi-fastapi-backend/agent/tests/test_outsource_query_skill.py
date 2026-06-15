from __future__ import annotations

from backend.app.agent.skills.outsource_query import build_outsource_query_request


def test_build_outsource_query_request_extracts_project_match_intent() -> None:
    request = build_outsource_query_request(
        question="查一下 E26-0001 有哪些匹配加工商",
        query="",
    )

    assert request["intent"] == "list_match_suppliers"
    assert request["filters"]["projectNo"] == "E26-0001"


def test_build_outsource_query_request_uses_batch_intent_from_question() -> None:
    request = build_outsource_query_request(
        question="看一下委外批次状态",
        query="",
    )

    assert request["intent"] == "list_batches"


def test_build_outsource_query_request_project_progress_uses_followup_intent() -> None:
    request = build_outsource_query_request(
        question="E26-0003查看进度",
        query="",
    )

    assert request["intent"] == "followup_progress"
    assert request["filters"]["projectNo"] == "E26-0003"


def test_build_outsource_query_request_always_sets_project_no_filter() -> None:
    request = build_outsource_query_request(
        question="E26-0003 已经到哪一步了",
        query="",
    )

    assert request["filters"]["projectNo"] == "E26-0003"
