from __future__ import annotations

import re

from backend.app.modules.scheduling.adapters.query_intent import (
    fallback_has_scheduling_query_intent,
    infer_scheduling_query_intent,
    looks_like_scheduling_preplan_request,
)

ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:WO[A-Za-z0-9_.-]{4,}|\d{4,}-[A-Za-z]\d+)(?![A-Za-z0-9_.-])",
    re.I,
)
FULL_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+-[A-Za-z0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)


def test_fallback_scheduling_query_intent_ignores_procurement_query() -> None:
    assert (
        fallback_has_scheduling_query_intent(
            "查询我的采购订单",
            has_procurement_query_intent=True,
            scheduling_order_code_re=ORDER_CODE_RE,
            scheduling_full_part_code_re=FULL_PART_CODE_RE,
        )
        is False
    )


def test_fallback_scheduling_query_intent_accepts_order_code_and_keywords() -> None:
    assert (
        fallback_has_scheduling_query_intent(
            "WO202606120004 排产状态",
            has_procurement_query_intent=False,
            scheduling_order_code_re=ORDER_CODE_RE,
            scheduling_full_part_code_re=FULL_PART_CODE_RE,
        )
        is True
    )


def test_fallback_scheduling_query_intent_uses_default_regex() -> None:
    assert (
        fallback_has_scheduling_query_intent(
            "WO202606120004 排产状态",
            has_procurement_query_intent=False,
        )
        is True
    )


def test_looks_like_preplan_request_filters_formal_actions() -> None:
    assert (
        looks_like_scheduling_preplan_request(
            "WO202606120004 正式排产",
            scheduling_order_code_re=ORDER_CODE_RE,
        )
        is False
    )
    assert (
        looks_like_scheduling_preplan_request(
            "帮这个工单 WO202606120004 排产",
            scheduling_order_code_re=ORDER_CODE_RE,
        )
        is True
    )


def test_looks_like_preplan_request_uses_default_regex() -> None:
    assert looks_like_scheduling_preplan_request("帮这个工单 WO202606120004 排产") is True


def test_infer_scheduling_query_intent_routes_specific_queries() -> None:
    assert (
        infer_scheduling_query_intent(
            "查看预排产结果",
            scheduling_order_code_re=ORDER_CODE_RE,
        )
        == "preplan_result"
    )
    assert (
        infer_scheduling_query_intent(
            "评估插单影响",
            scheduling_order_code_re=ORDER_CODE_RE,
        )
        == "urgent_impact"
    )
    assert (
        infer_scheduling_query_intent(
            "route adjustment preview",
            scheduling_order_code_re=ORDER_CODE_RE,
        )
        == "route_adjustment_preview"
    )


def test_infer_scheduling_query_intent_uses_default_regex() -> None:
    assert infer_scheduling_query_intent("帮这个工单 WO202606120004 排产") == "preplan_preview"
