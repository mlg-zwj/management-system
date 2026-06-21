"""采购查询 widget 行和状态工具。"""

from __future__ import annotations

from typing import Any


def detail_widget_row(detail: dict[str, Any]) -> dict[str, Any]:
    quantity = first_non_empty(detail, "quantity", "qty")
    unit = first_non_empty(detail, "unit")
    return {
        "name": first_non_empty(detail, "materialName", "itemName", "partName", "name") or "-",
        "specification": first_non_empty(detail, "specification", "spec", "model") or "-",
        "quantity": f"{quantity}{unit or ''}" if quantity not in (None, "") else "-",
        "materialNo": first_non_empty(detail, "materialNo", "itemCode", "code") or "-",
    }


def status_widget_row(
    row: dict[str, Any],
    *,
    no_keys: tuple[str, ...],
    status_keys: tuple[str, ...],
) -> dict[str, Any]:
    quantity = first_non_empty(row, "quantity", "qty", "plannedQuantity", "inboundQuantity")
    return {
        "no": first_non_empty(row, *no_keys) or "-",
        "status": first_non_empty(row, *status_keys) or "-",
        "quantity": quantity if quantity not in (None, "") else "-",
    }


def compact_status_rows(rows: list[dict[str, Any]]) -> str:
    fragments = []
    for row in rows[:3]:
        identifier = first_non_empty(
            row,
            "deliveryNo",
            "inboundNo",
            "orderNo",
            "purchaseOrderNo",
            "id",
        )
        status = first_non_empty(row, "status", "arrivalStatus", "planStatus", "inboundStatus")
        fragments.append(
            " / ".join(str(value) for value in (identifier, status) if value not in (None, ""))
        )
    return "；".join(item for item in fragments if item) or "未返回"


def purchase_order_status_text(status: Any) -> str:
    status_map = {
        0: "待确认",
        1: "已确认",
        2: "交付中",
        3: "已完成",
        4: "已取消",
        "0": "待确认",
        "1": "已确认",
        "2": "交付中",
        "3": "已完成",
        "4": "已取消",
    }
    return status_map.get(status, str(status or "未返回状态"))


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
