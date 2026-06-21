"""仓库查询结果展示 payload 适配。"""

from __future__ import annotations

from typing import Any


def warehouse_result_matches(result: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _list_dicts(result.get("rows"))
    warehouses = result.get("warehouses") if isinstance(result.get("warehouses"), list) else []
    candidates: list[dict[str, Any]] = []
    for item in warehouses:
        if isinstance(item, dict):
            candidates.append(item)
        elif item not in (None, ""):
            candidates.append({"warehouseName": str(item), "total": None})
    if not candidates:
        candidates = rows

    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in candidates:
        warehouse_name = str(
            item.get("warehouseName") or item.get("warehouse_name") or ""
        ).strip()
        if not warehouse_name or warehouse_name in seen:
            continue
        seen.add(warehouse_name)
        normalized.append(
            {
                "warehouseName": warehouse_name,
                "total": item.get("total")
                if isinstance(item.get("total"), int)
                else item.get("count"),
            }
        )
    return normalized


def incomplete_code_message(fields: list[str], *, query_type: str | None = None) -> str:
    del query_type
    unique_fields: list[str] = []
    for field in fields:
        if field not in unique_fields:
            unique_fields.append(field)
    field_text = "和".join(unique_fields) or "编号"
    examples: list[str] = []
    if "模具号" in unique_fields:
        examples.append("模具号 M250238-P4")
    example_text = "，例如：" + "，".join(examples) if examples else ""
    return f"识别到{field_text}可能不完整，请补全后再查库{example_text}。"


def warehouse_selection_invalid_message(context: dict[str, Any]) -> str:
    pending_selection = (
        context.get("pendingSelection")
        if isinstance(context.get("pendingSelection"), dict)
        else {}
    )
    mold_no = str(
        pending_selection.get("moldNo") or context.get("lastMoldNo") or ""
    ).strip()
    matches = _list_dicts(context.get("matchedWarehouses"))
    names = "、".join(
        f"{index + 1}. {str(item.get('warehouseName') or '').strip()}"
        for index, item in enumerate(matches)
        if item.get("warehouseName")
    )
    if names:
        return (
            f"没有匹配到你选择的仓库。{mold_no or '该模具'} 可选仓库是：{names}。"
            "请回复仓库名或序号继续查看零件明细。"
        )
    return "没有匹配到你选择的仓库。请重新查询模具号所在仓库后再选择。"


def warehouse_query_message(
    result: dict[str, Any],
    *,
    warehouse_names: tuple[str, ...],
) -> str:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return str(result.get("message") or "仓库库存查询失败。")
    intent = str(result.get("intent") or "")
    warehouse_name = str(result.get("warehouseName") or "").strip()
    mold_no = str(result.get("moldNo") or "").strip()
    total = result.get("total")
    total_count = total if isinstance(total, int) else len(_list_dicts(result.get("rows")))
    if intent == "list_warehouses":
        warehouses = (
            result.get("warehouses")
            if isinstance(result.get("warehouses"), list)
            else warehouse_names
        )
        return "当前可查询仓库：" + "、".join(str(item) for item in warehouses if item) + "。"
    if intent == "list_molds":
        if total_count <= 0:
            return f"{warehouse_name}中暂未查到模具号。"
        return f"{warehouse_name}中共查到 {total_count} 个模具号，已放到下方表格。"
    if intent == "find_mold_warehouses":
        matches = warehouse_result_matches(result)
        if not matches:
            return f"当前所有可查仓库都没有模具号 {mold_no} 的有效库存记录。"
        return f"已查到 {mold_no} 分布在 {len(matches)} 个仓库，请在下方选择仓库查看零件明细。"
    if total_count <= 0:
        if warehouse_name == "闲置库":
            return "闲置库暂未查到零件记录。"
        return f"{warehouse_name}{mold_no or ''} 暂未查到零件记录。"
    if warehouse_name == "闲置库":
        return f"闲置库共查到 {total_count} 条零件记录，已放到下方表格。"
    return f"{warehouse_name} {mold_no} 下共查到 {total_count} 条零件记录，已放到下方表格。"


def warehouse_query_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    if str(result.get("status") or "ok") not in {"ok", "partial"}:
        return []
    intent = str(result.get("intent") or "")
    warehouse_name = str(result.get("warehouseName") or "").strip()
    total = result.get("total") if isinstance(result.get("total"), int) else 0
    return [
        {
            "id": f"warehouse-query-{intent or 'inventory'}",
            "title": "读取仓库库存数据",
            "description": f"查询范围：{warehouse_name or '仓库列表'}；结果 {total} 条。",
            "actionType": f"warehouse.query.{intent or 'inventory'}",
            "riskLevel": "low",
        }
    ]


def warehouse_query_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return []
    rows = _list_dicts(result.get("rows"))
    columns = _list_dicts(result.get("columns"))
    if not columns:
        return []
    intent = str(result.get("intent") or "")
    warehouse_name = str(result.get("warehouseName") or "").strip()
    mold_no = str(result.get("moldNo") or "").strip()
    total = result.get("total")
    total_count = total if isinstance(total, int) else len(rows)
    section_title = {
        "list_warehouses": "仓库列表",
        "find_mold_warehouses": "命中仓库",
        "list_molds": "模具号列表",
        "list_parts": "零件明细",
    }.get(intent, "查询结果")
    title = warehouse_name or "仓库库存查询"
    if intent == "find_mold_warehouses" and mold_no:
        title = f"{mold_no} 所在仓库"
    if intent == "list_parts" and mold_no:
        title = f"{warehouse_name} {mold_no}"
    return [
        {
            "id": f"warehouse-{intent or 'query'}-{warehouse_name or 'all'}-{mold_no or 'none'}",
            "type": "warehouse.inventory.query",
            "title": title,
            "subtitle": "ERP 实时只读查询",
            "badges": ["只读", warehouse_name] if warehouse_name else ["只读"],
            "stats": [{"label": "记录", "value": total_count}],
            "sections": [
                {
                    "title": section_title,
                    "columns": columns,
                    "rows": rows,
                    "total": total_count,
                    "unit": "条",
                    "truncated": False,
                    "emptyText": "暂无数据",
                }
            ],
        }
    ]


def warehouse_matched_warehouses_interaction(
    result: dict[str, Any],
) -> dict[str, Any] | None:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return None
    if str(result.get("intent") or "") != "find_mold_warehouses":
        return None
    mold_no = str(result.get("moldNo") or "").strip()
    matches = warehouse_result_matches(result)
    if not matches:
        return None
    options: list[dict[str, Any]] = []
    for index, item in enumerate(matches):
        warehouse_name = str(item.get("warehouseName") or "").strip()
        if not warehouse_name:
            continue
        total = item.get("total")
        description_parts = []
        if total not in (None, ""):
            description_parts.append(f"有效库存 {total} 条")
        options.append(
            {
                "label": f"{index + 1}. {warehouse_name}",
                "value": warehouse_name,
                "description": "；".join(description_parts) or "查看该仓库下的零件明细",
            }
        )
    if not options:
        return None
    return {
        "id": f"warehouse-select-{mold_no or 'mold'}",
        "type": "select",
        "title": "选择仓库",
        "message": f"请选择要细查的仓库，随后查询 {mold_no or '该模具'} 的全部零件明细。",
        "actionType": "warehouse.query.select_warehouse",
        "riskLevel": "low",
        "options": options,
        "defaultValue": options[0]["value"],
        "submitLabel": "查看零件明细",
        "values": {"moldNo": mold_no},
    }


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
