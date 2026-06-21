"""ERP 外部采购单供应商候选和实际供应商匹配。"""

from __future__ import annotations

from typing import Any

from backend.app.db.models import ProcurementSupplier
from backend.app.modules.procurement.adapters.external_order_payload_utils import (
    _first_present,
    _int_or_none,
    _positive_int,
    _str_or_none,
)


def external_candidate_suppliers_payload(
    *,
    suppliers: list[ProcurementSupplier],
    raw_suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    candidates = []
    for index, supplier in enumerate(suppliers, start=1):
        raw = raw_suppliers[index - 1] if index - 1 < len(raw_suppliers) else {}
        priority_index = _positive_int(
            raw.get("priorityIndex")
            or raw.get("rank")
            or raw.get("rankNo")
            or raw.get("rank_no")
            or raw.get("supplierPriorityNo")
            or raw.get("supplier_priority_no"),
            index,
        )
        candidates.append(
            {
                "supplierId": str(supplier.id),
                "externalSupplierId": supplier.external_supplier_id,
                "partnerId": supplier.external_supplier_id,
                "supplierCode": supplier.supplier_code,
                "supplierName": supplier.supplier_name,
                "priorityIndex": priority_index,
                "rank": priority_index,
                "source": "erp_candidate",
                "raw": raw,
            }
        )
    return candidates


def purchase_stage_selected_suppliers(
    payload: dict[str, Any],
    suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """采购单接单阶段必须以 ERP 实际下单供应商为准，不能继续使用候选轮转。"""

    actual_supplier_id = _int_or_none(
        _first_present(
            payload,
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "externalSupplierId",
            "external_supplier_id",
            "selectedSupplierId",
            "selected_supplier_id",
            "recommendedSupplierId",
            "recommended_supplier_id",
        )
    )
    actual_supplier_code = _str_or_none(
        _first_present(
            payload,
            "supplierCode",
            "supplier_code",
            "partnerCode",
            "partner_code",
        )
    )
    matched = [
        supplier
        for supplier in suppliers
        if supplier_payload_matches_actual(
            supplier,
            supplier_id=actual_supplier_id,
            supplier_code=actual_supplier_code,
        )
    ]
    if matched:
        return matched[:1]
    if actual_supplier_id is not None or actual_supplier_code:
        supplier_name = _str_or_none(
            _first_present(
                payload,
                "partnerName",
                "partner_name",
                "supplierName",
                "supplier_name",
                "selectedSupplierName",
                "recommendedSupplierName",
            )
        )
        return [
            {
                "externalSupplierId": actual_supplier_id,
                "partnerId": actual_supplier_id,
                "supplierId": actual_supplier_id,
                "supplierCode": actual_supplier_code,
                "supplierName": (
                    supplier_name or actual_supplier_code or f"ERP供应商{actual_supplier_id}"
                ),
                "priorityIndex": 1,
            }
        ]
    if len(suppliers) == 1:
        return suppliers
    raise ValueError("采购订单接单派发缺少 ERP 实际供应商，不能使用候选供应商轮转。")


def supplier_payload_matches_actual(
    supplier: dict[str, Any],
    *,
    supplier_id: int | None,
    supplier_code: str | None,
) -> bool:
    if supplier_id is not None:
        for key in (
            "partnerId",
            "partner_id",
            "externalSupplierId",
            "external_supplier_id",
            "supplierId",
            "supplier_id",
            "id",
        ):
            if _int_or_none(supplier.get(key)) == supplier_id:
                return True
    if supplier_code:
        normalized_code = supplier_code.strip()
        for key in ("supplierCode", "supplier_code", "partnerCode", "partner_code", "code"):
            if _str_or_none(supplier.get(key)) == normalized_code:
                return True
    return False
