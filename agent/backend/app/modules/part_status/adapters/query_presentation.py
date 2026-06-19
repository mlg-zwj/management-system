"""零件状态查询结果展示文案。"""

from __future__ import annotations

from typing import Any


def incomplete_code_message(fields: list[str]) -> str:
    unique_fields = _unique_fields(fields)
    field_text = "和".join(unique_fields) or "编号"
    examples = []
    if "模具号" in unique_fields:
        examples.append("模具号 M250238-P4")
    if "零件号" in unique_fields:
        examples.append("零件号 U2-13")
    example_text = "，例如：" + "，".join(examples) if examples else ""
    return f"识别到{field_text}可能不完整，请补全后再查询零件状态{example_text}。"


def missing_message(mold_no: str, part_no: str, missing: list[str]) -> str:
    if "moldNo" in missing and "partNo" in missing:
        return "查询零件状态需要先提供模具号和零件号，请补充这两个信息。"
    if "moldNo" in missing:
        return f"查询零件 {part_no or ''} 的状态还需要模具号，请补充模具号。"
    return f"查询模具 {mold_no or ''} 的零件状态还需要零件号，请补充零件号。"


def query_message(result: dict[str, Any]) -> str:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return str(result.get("message") or "零件状态查询失败。")
    query = result.get("query") if isinstance(result.get("query"), dict) else {}
    part = result.get("part") if isinstance(result.get("part"), dict) else {}
    current_status = (
        result.get("currentStatus") if isinstance(result.get("currentStatus"), dict) else {}
    )
    quantity_summary = (
        result.get("quantitySummary") if isinstance(result.get("quantitySummary"), dict) else {}
    )
    source_rows = _list_dicts(result.get("sourceRows"))
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    mold_no = str(query.get("moldNo") or request.get("moldNo") or "-")
    part_no = str(query.get("partNo") or request.get("partNo") or "-")
    if not part and not source_rows:
        label = str(current_status.get("label") or "未查询到状态来源")
        description = str(current_status.get("description") or "当前模具号和零件号未匹配到已接入的数据源")
        return f"{mold_no} / {part_no}：{label}。{description}"

    label = str(current_status.get("label") or "-")
    description = str(current_status.get("description") or "-")
    part_name = str(part.get("partName") or "-")
    qty_text = quantity_text(
        quantity_summary.get("totalQty"),
        str(quantity_summary.get("unit") or "件"),
    )
    return (
        f"{mold_no} / {part_no} 当前状态：{label}；"
        f"说明：{description}；"
        f"零件名称：{part_name}；"
        f"总数量：{qty_text}。"
    )


def quantity_text(value: Any, unit: str) -> str:
    if value in (None, ""):
        return "-"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return f"{value}{unit or ''}"
    if number.is_integer():
        text = str(int(number))
    else:
        text = f"{number:.3f}".rstrip("0").rstrip(".")
    return f"{text}{unit or ''}"


def _unique_fields(fields: list[str]) -> list[str]:
    unique: list[str] = []
    for field in fields:
        if field not in unique:
            unique.append(field)
    return unique


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
