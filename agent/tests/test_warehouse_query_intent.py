from __future__ import annotations

from backend.app.modules.warehouse.adapters import query_intent


def test_warehouse_name_aliases_and_list_question() -> None:
    assert query_intent.is_warehouse_list_question("现在有哪些仓库可以查")
    assert query_intent.extract_warehouse_name("帮我查材料库库存") == "物料库"
    assert query_intent.normalize_warehouse_name("车间库") == "车间临时库"


def test_warehouse_mold_and_item_code_extraction() -> None:
    assert query_intent.extract_warehouse_mold_no("查 M250238-P4 在哪个仓库") == "M250238-P4"
    assert query_intent.extract_warehouse_item_code("查 M250238-P4 的 A12_03 零件") == "A12_03"
    assert query_intent.extract_warehouse_item_code("查 PO202406 和 M250238-P4") == ""


def test_warehouse_query_intent_keyword_rules() -> None:
    assert query_intent.warehouse_generic_mold_list_requested(
        "物料库有什么库存",
        warehouse_name="物料库",
    )
    assert not query_intent.warehouse_generic_mold_list_requested(
        "物料库零件明细",
        warehouse_name="物料库",
    )
    assert query_intent.warehouse_part_detail_requested("查零件明细")
    assert query_intent.warehouse_location_query_requested("这个模具在哪些仓库")
    assert query_intent.mentions_previous_mold("查这个模具")
    assert query_intent.mentions_previous_warehouse("查刚才那个仓库")


def test_warehouse_context_selection() -> None:
    context = {
        "pendingSelection": {"type": "warehouse_for_mold", "moldNo": "M250238-P4"},
        "matchedWarehouses": [
            {"warehouseName": "物料库", "total": 3},
            {"warehouseName": "成品库", "total": 2},
        ],
    }

    assert query_intent.warehouse_selection_index("第二个") == 1
    assert query_intent.warehouse_from_context_selection("查第二个", context) == "成品库"
    assert query_intent.looks_like_warehouse_selection_attempt("第二个", context)
    assert not query_intent.looks_like_warehouse_selection_attempt("随便聊聊", {})
