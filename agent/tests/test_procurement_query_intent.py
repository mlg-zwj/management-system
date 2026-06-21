from __future__ import annotations

from backend.app.modules.procurement.adapters.query_intent import (
    detail_query_missing_explicit_order_no,
    query_context_patch,
    query_detail_content_allowed,
    resolve_procurement_followup_query,
    user_supplied_order_code,
)


def test_followup_query_reuses_previous_order_context() -> None:
    query = resolve_procurement_followup_query(
        {"procurement_query_context": {"orderNo": "PO20260618001"}},
        "这个发货进度怎么样",
        "发货进度",
    )

    assert query == "PO20260618001"


def test_followup_query_does_not_reuse_context_for_list_or_explicit_order() -> None:
    state = {"procurement_query_context": {"orderNo": "PO20260618001"}}

    assert resolve_procurement_followup_query(state, "最近采购订单", "") == ""
    assert (
        resolve_procurement_followup_query(state, "看 PO20260618002 的发货", "PO20260618002")
        == "PO20260618002"
    )


def test_detail_query_requires_explicit_order_no() -> None:
    assert detail_query_missing_explicit_order_no("看看采购订单明细", "明细") is True
    assert detail_query_missing_explicit_order_no("看看 PO20260618002 明细", "PO20260618002") is False
    assert detail_query_missing_explicit_order_no("看看明细", "PO20260618002") is True


def test_user_supplied_order_code_requires_code_in_user_content() -> None:
    assert user_supplied_order_code("看看 PO20260618002 明细", "PO20260618002") is True
    assert user_supplied_order_code("看看明细", "PO20260618002") is False


def test_query_context_patch_and_detail_allowed_use_order_filters() -> None:
    patch = query_context_patch(
        {
            "intent": "order_detail",
            "query": "PO20260618002",
            "orders": [{"purchaseOrderNo": "PO20260618002"}],
        }
    )

    assert patch["procurement_query_context"]["orderNo"] == "PO20260618002"
    assert "updatedAt" in patch["procurement_query_context"]
    assert query_detail_content_allowed(
        {
            "query": "PO20260618002",
            "request": {
                "question": "PO20260618002 订单明细",
                "filters": {"orderNo": "PO20260618002"},
            },
        }
    )
