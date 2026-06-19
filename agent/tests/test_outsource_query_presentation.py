from __future__ import annotations

from backend.app.modules.outsource.adapters import query_presentation


def test_outsource_query_message_structured_counts_visible_records() -> None:
    message = query_presentation.outsource_query_message(
        {
            "status": "ok",
            "query": "M250238 委外",
            "projects": [{"projectNo": "OP-1"}],
            "orders": [{"orderNo": "OO-1"}],
            "batches": [{"batchNo": "B-1"}],
            "suppliers": [{"supplierName": "外协A"}],
            "quotations": [
                {"supplierName": "外协A", "status": "quoted"},
                {"supplierName": "外协B", "status": "pending"},
            ],
        },
        structured=True,
    )

    assert message == (
        "已查到“M250238 委外”相关委外数据："
        "项目 1 个；工单 1 张；批次 1 个；候选加工商 1 家；报价 1/2 家。"
        "详情已整理到下方委外卡片。"
    )


def test_outsource_query_ui_actions_recommend_award_for_single_quote() -> None:
    actions = query_presentation.outsource_query_ui_actions(
        {
            "status": "ok",
            "projects": [{"projectNo": "OP-1", "flowStatus": "pending_quote"}],
            "quotations": [
                {
                    "projectNo": "OP-1",
                    "quotationId": 100,
                    "supplierName": "外协A",
                    "status": "quoted",
                }
            ],
        }
    )

    assert [action["id"] for action in actions] == [
        "suggest-check-quotes-OP-1",
        "suggest-award-OP-1",
    ]
    assert actions[1]["prompt"] == "OP-1 外协A 帮我下单"


def test_outsource_query_widgets_include_quotations_and_exceptions() -> None:
    widgets = query_presentation.outsource_query_widgets(
        {
            "status": "ok",
            "intent": "project_progress",
            "query": "OP-1",
            "projects": [{"projectNo": "OP-1", "statusLabel": "待报价"}],
            "quotations": [{"supplierName": "外协A", "unitPrice": "10.5", "status": "quoted"}],
            "exceptions": [{"orderNo": "OO-1", "title": "交期风险", "statusLabel": "处理中"}],
        }
    )

    assert widgets[0]["type"] == "outsource.management.query"
    assert [section["title"] for section in widgets[0]["sections"]] == [
        "委外项目",
        "报价结果",
        "委外异常",
    ]
    assert widgets[0]["stats"][-1] == {"label": "已报价", "value": "1/1"}
