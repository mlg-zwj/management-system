"""采购员 route 供应商引用 payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_list_dicts,
    _first_non_empty,
    _int_or_none,
    _positive_int,
    _str_or_none,
)


def _supplier_ids_from_refs(suppliers: list[dict[str, Any]]) -> list[int]:
    supplier_ids: list[int] = []
    seen: set[int] = set()
    for supplier in suppliers:
        supplier_id = _int_or_none(
            _first_non_empty(supplier, "supplierId", "externalSupplierId", "partnerId", "id")
        )
        if supplier_id is None or supplier_id in seen:
            continue
        seen.add(supplier_id)
        supplier_ids.append(supplier_id)
    return supplier_ids


def _supplier_refs_from_route_preview(preview: dict[str, Any]) -> list[dict[str, Any]]:
    source_suppliers = _first_list_dicts(
        preview,
        "candidateSuppliers",
        "candidate_suppliers",
        "supplierRoutes",
        "supplier_routes",
        "suppliers",
    )
    return _normalize_supplier_refs(source_suppliers)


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


def _normalize_supplier_refs(source_suppliers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, supplier in enumerate(source_suppliers, start=1):
        supplier_id = _int_or_none(
            _first_non_empty(
                supplier,
                "supplierId",
                "supplier_id",
                "externalSupplierId",
                "external_supplier_id",
                "partnerId",
                "partner_id",
                "id",
            )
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
                _first_non_empty(
                    supplier,
                    "externalSupplierId",
                    "external_supplier_id",
                    "supplierId",
                    "supplier_id",
                    "partnerId",
                    "partner_id",
                    "id",
                )
            ),
            "partnerId": _int_or_none(
                _first_non_empty(
                    supplier,
                    "partnerId",
                    "partner_id",
                    "externalSupplierId",
                    "external_supplier_id",
                    "supplierId",
                    "supplier_id",
                    "id",
                )
            ),
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "priorityIndex": _positive_int(
                supplier.get("priorityIndex")
                or supplier.get("supplierPriorityIndex")
                or supplier.get("rankNo")
                or supplier.get("rank_no")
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


def _supplier_ref_from_source(source: dict[str, Any]) -> dict[str, Any] | None:
    supplier_id = _int_or_none(
        _first_non_empty(
            source,
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "externalSupplierId",
            "external_supplier_id",
            "recommendedSupplierId",
            "recommended_supplier_id",
        )
    )
    supplier_code = _str_or_none(
        _first_non_empty(source, "supplierCode", "supplier_code", "partnerCode", "partner_code")
    )
    supplier_name = _str_or_none(
        _first_non_empty(
            source,
            "partnerName",
            "partner_name",
            "supplierName",
            "supplier_name",
            "recommendedSupplierName",
            "recommended_supplier_name",
        )
    )
    if supplier_id is None and not supplier_code and not supplier_name:
        return None
    return {
        "supplierId": supplier_id,
        "externalSupplierId": supplier_id,
        "partnerId": supplier_id,
        "supplierCode": supplier_code,
        "supplierName": supplier_name or supplier_code or f"ERP供应商{supplier_id}",
        "priorityIndex": 1,
    }


def _supplier_matches_actual_projection(
    supplier: dict[str, Any],
    actual_supplier: dict[str, Any],
) -> bool:
    actual_id = _int_or_none(
        _first_non_empty(actual_supplier, "partnerId", "externalSupplierId", "supplierId", "id")
    )
    if actual_id is not None:
        supplier_id = _int_or_none(
            _first_non_empty(supplier, "partnerId", "externalSupplierId", "supplierId", "id")
        )
        if supplier_id == actual_id:
            return True
    actual_code = _str_or_none(_first_non_empty(actual_supplier, "supplierCode", "partnerCode"))
    supplier_code = _str_or_none(_first_non_empty(supplier, "supplierCode", "partnerCode", "code"))
    return bool(actual_code and supplier_code == actual_code)
