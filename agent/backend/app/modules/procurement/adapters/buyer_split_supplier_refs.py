"""采购员拆单分组的供应商引用归一化。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _positive_int,
    _str_or_none,
)


def _supplier_refs_from_group(group: dict[str, Any]) -> list[dict[str, Any]]:
    source_suppliers = (
        _list_dicts(group.get("suppliers"))
        or _list_dicts(group.get("candidateSuppliers"))
        or _list_dicts(group.get("selectedSuppliers"))
    )
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, supplier in enumerate(source_suppliers, start=1):
        # ERP 候选供应商可能只有 supplierCode，没有数字 ID，Agent 不能因此中断询价。
        supplier_id = _int_or_none(
            _first_non_empty(supplier, "supplierId", "externalSupplierId", "partnerId", "id")
        )
        supplier_code = _str_or_none(
            _first_non_empty(supplier, "supplierCode", "supplier_code", "code")
        )
        supplier_name = _str_or_none(
            _first_non_empty(supplier, "supplierName", "supplier_name", "name")
        )
        ref = {
            **supplier,
            "supplierId": supplier_id,
            "externalSupplierId": _int_or_none(
                _first_non_empty(supplier, "externalSupplierId", "supplierId", "partnerId", "id")
            ),
            "partnerId": _int_or_none(
                _first_non_empty(supplier, "partnerId", "externalSupplierId", "supplierId", "id")
            ),
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "priorityIndex": _positive_int(
                supplier.get("priorityIndex")
                or supplier.get("supplierPriorityIndex")
                or supplier.get("rank"),
                index,
            ),
        }
        key = _supplier_ref_key(ref)
        if key in seen:
            continue
        seen.add(key)
        result.append(ref)
    return result


def _supplier_ref_key(supplier: dict[str, Any]) -> str:
    return str(
        _first_non_empty(
            supplier,
            "supplierId",
            "externalSupplierId",
            "partnerId",
            "supplierCode",
            "supplierName",
            "priorityIndex",
        )
        or "supplier"
    )


def _suppliers_for_inquiry_group(
    *,
    task: dict[str, Any],
    erp_group: dict[str, Any],
    requested_group: dict[str, Any],
    allow_task_fallback: bool,
) -> list[dict[str, Any]]:
    _ = (task, requested_group, allow_task_fallback)
    return _supplier_refs_from_group(erp_group)
