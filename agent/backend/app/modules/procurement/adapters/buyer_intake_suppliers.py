"""采购员待拆单任务候选供应商提取。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_list_dicts,
    _first_non_empty,
    _list_dicts,
)


def _suppliers_from_split_groups(source: dict[str, Any]) -> list[dict[str, Any]]:
    suppliers: list[dict[str, Any]] = []
    seen: set[str] = set()
    for group in _first_list_dicts(
        source,
        "splitGroups",
        "groups",
        "split_groups",
        "dispatchGroups",
    ):
        for supplier in _list_dicts(group.get("suppliers")):
            key = str(
                _first_non_empty(
                    supplier,
                    "supplierCode",
                    "externalSupplierId",
                    "supplierId",
                    "supplierName",
                )
            )
            if key and key not in seen:
                seen.add(key)
                suppliers.append(supplier)
    return suppliers
