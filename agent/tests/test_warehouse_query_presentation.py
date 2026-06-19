from __future__ import annotations

from backend.app.modules.warehouse.adapters.query_presentation import (
    warehouse_matched_warehouses_interaction,
    warehouse_query_message,
    warehouse_query_ui_actions,
    warehouse_query_widgets,
    warehouse_result_matches,
)


def test_warehouse_query_message_lists_default_warehouses() -> None:
    message = warehouse_query_message(
        {"status": "ok", "intent": "list_warehouses"},
        warehouse_names=("物料库", "成品库"),
    )

    assert message == "当前可查询仓库：物料库、成品库。"


def test_warehouse_result_matches_deduplicates_rows_and_warehouse_aliases() -> None:
    result = {
        "rows": [
            {"warehouse_name": "物料库", "count": 3},
            {"warehouseName": "物料库", "count": 1},
            {"warehouseName": "成品库", "total": 2},
        ]
    }

    assert warehouse_result_matches(result) == [
        {"warehouseName": "物料库", "total": 3},
        {"warehouseName": "成品库", "total": 2},
    ]


def test_warehouse_query_widgets_keep_all_rows() -> None:
    widgets = warehouse_query_widgets(
        {
            "status": "ok",
            "intent": "list_parts",
            "warehouseName": "成品库",
            "moldNo": "M250238-P4",
            "columns": [{"key": "partNo", "label": "零件编号"}],
            "rows": [{"partNo": "A"}, {"partNo": "B"}],
            "total": 2,
        }
    )

    assert widgets[0]["title"] == "成品库 M250238-P4"
    assert widgets[0]["sections"][0]["rows"] == [{"partNo": "A"}, {"partNo": "B"}]
    assert widgets[0]["sections"][0]["truncated"] is False


def test_warehouse_query_ui_actions_describe_scope() -> None:
    actions = warehouse_query_ui_actions(
        {
            "status": "ok",
            "intent": "list_molds",
            "warehouseName": "物料库",
            "total": 4,
        }
    )

    assert actions == [
        {
            "id": "warehouse-query-list_molds",
            "title": "读取仓库库存数据",
            "description": "查询范围：物料库；结果 4 条。",
            "actionType": "warehouse.query.list_molds",
            "riskLevel": "low",
        }
    ]


def test_warehouse_matched_warehouses_interaction_contains_options() -> None:
    interaction = warehouse_matched_warehouses_interaction(
        {
            "status": "ok",
            "intent": "find_mold_warehouses",
            "moldNo": "M250238-P4",
            "rows": [
                {"warehouseName": "物料库", "count": 3},
                {"warehouseName": "成品库", "count": 2},
            ],
        }
    )

    assert interaction is not None
    assert interaction["type"] == "select"
    assert interaction["actionType"] == "warehouse.query.select_warehouse"
    assert interaction["values"] == {"moldNo": "M250238-P4"}
    assert [item["value"] for item in interaction["options"]] == ["物料库", "成品库"]
