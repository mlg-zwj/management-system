"""采购员待拆单任务 intake payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _identity_key,
    _int_or_none,
    _list_dicts,
    _list_values,
    _str_or_none,
)


def _default_split_groups(payload: dict[str, Any]) -> list[dict[str, Any]]:
    details = _list_dicts(payload.get("details"))
    groups = _list_dicts(payload.get("splitGroups")) or _list_dicts(payload.get("groups"))
    if groups:
        detail_index_by_id = _detail_index_by_id(details)
        normalized_groups: list[dict[str, Any]] = []
        for index, group in enumerate(groups, start=1):
            detail_indexes = _normalize_detail_indexes(group.get("detailIndexes"), len(details))
            if not detail_indexes:
                detail_indexes = _detail_indexes_from_group_ids(group, detail_index_by_id)
            group_details = _list_dicts(group.get("details"))
            if not group_details and detail_indexes:
                group_details = [
                    details[item] for item in detail_indexes if 0 <= item < len(details)
                ]
            detail_ids = _group_detail_ids(group)
            normalized_groups.append(
                {
                    **group,
                    "groupKey": str(
                        _first_non_empty(
                            group,
                            "groupKey",
                            "group_key",
                            "erpGroupKey",
                            "erpSplitGroupId",
                            "erpGroupId",
                            "groupNo",
                            "id",
                        )
                        or f"group-{index}"
                    ),
                    "groupName": str(
                        _first_non_empty(
                            group,
                            "groupName",
                            "name",
                            "categoryName",
                            "category_name",
                            "bizType",
                            "biz_type",
                        )
                        or f"拆单分组 {index}"
                    ),
                    "detailIds": detail_ids,
                    "detailIndexes": detail_indexes,
                    "details": group_details,
                    "detailCount": _int_or_none(
                        _first_non_empty(group, "detailCount", "detail_count")
                    )
                    or len(group_details)
                    or len(detail_indexes)
                    or len(detail_ids),
                    "receiveSiteId": _first_non_empty(group, "receiveSiteId", "receive_site_id"),
                    "receiveSiteName": _first_non_empty(
                        group,
                        "receiveSiteName",
                        "receive_site_name",
                    ),
                    "receiveSiteType": _first_non_empty(
                        group,
                        "receiveSiteType",
                        "receive_site_type",
                    ),
                    "receiveAddressSnapshot": _first_non_empty(
                        group,
                        "receiveAddressSnapshot",
                        "receive_address_snapshot",
                    ),
                }
            )
        return normalized_groups
    return [
        {
            "groupKey": "group-1",
            "groupName": "默认拆单分组",
            "detailIndexes": list(range(len(details))),
            "details": details,
        }
    ]


def _normalize_intake_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Map ERP/lzm approval envelopes into the buyer task contract."""

    nested_sources = [
        _dict(payload.get("payload")),
        _dict(payload.get("approvalResult")),
        _dict(payload.get("approval")),
        _dict(payload.get("purchaseApproval")),
        _dict(payload.get("purchaseRequest")),
        _dict(payload.get("request")),
        _dict(payload.get("order")),
        _dict(payload.get("splitDetail")),
        _dict(payload.get("designImport")),
        _dict(payload.get("designUpload")),
    ]
    normalized = dict(payload)
    for source in nested_sources:
        for key, value in source.items():
            if normalized.get(key) in (None, "", [], {}):
                normalized[key] = value

    request_key = _first_non_empty(
        normalized,
        "requestKey",
        "taskKey",
        "approvalKey",
        "businessKey",
        "idempotencyKey",
        "requestId",
        "externalRequestId",
        "externalOrderId",
        "orderNo",
        "requestNo",
    )
    if request_key in (None, ""):
        raise ValueError("requestKey 不能为空。")
    normalized["requestKey"] = str(request_key)

    normalized["source"] = (
        _str_or_none(normalized.get("source")) or "erp_purchase_manager_approved"
    )
    normalized["externalRequestId"] = _str_or_none(
        _first_non_empty(
            normalized,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
        )
    )
    normalized["externalOrderId"] = _str_or_none(
        _first_non_empty(normalized, "externalOrderId", "orderId", "purchaseOrderId")
    )
    normalized["orderNo"] = _str_or_none(
        _first_non_empty(
            normalized,
            "orderNo",
            "externalOrderNo",
            "purchaseOrderNo",
            "businessNo",
            "requestNo",
        )
    )
    normalized["requestNo"] = _str_or_none(
        _first_non_empty(normalized, "requestNo", "purchaseRequestNo", "businessNo")
    )
    normalized["details"] = _first_list_dicts(
        normalized,
        "details",
        "items",
        "materials",
        "rows",
        "previewRows",
        "detailList",
        "pendingDetails",
    )
    normalized["suppliers"] = (
        _first_list_dicts(normalized, "suppliers", "candidateSuppliers", "supplierList")
        or _suppliers_from_split_groups(normalized)
    )
    raw_groups = _first_list_dicts(
        normalized,
        "splitGroups",
        "groups",
        "split_groups",
        "dispatchGroups",
    )
    normalized["splitGroups"] = _normalize_split_groups(raw_groups)
    return normalized


def _normalize_split_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **group,
            "groupKey": str(
                _first_non_empty(
                    group,
                    "groupKey",
                    "group_key",
                    "erpGroupKey",
                    "erpSplitGroupId",
                    "erpGroupId",
                    "groupNo",
                    "id",
                )
                or f"group-{index}"
            ),
            "groupName": str(
                _first_non_empty(
                    group,
                    "groupName",
                    "name",
                    "categoryName",
                    "category_name",
                    "bizType",
                    "biz_type",
                )
                or f"拆单分组 {index}"
            ),
        }
        for index, group in enumerate(groups, start=1)
    ]


def _detail_index_by_id(details: list[dict[str, Any]]) -> dict[str, int]:
    result: dict[str, int] = {}
    for index, detail in enumerate(details):
        for key in ("requestDetailId", "request_detail_id", "detailId", "detail_id", "id"):
            value = detail.get(key)
            if value not in (None, ""):
                result[_identity_key(value)] = index
    return result


def _detail_indexes_from_group_ids(
    group: dict[str, Any],
    detail_index_by_id: dict[str, int],
) -> list[int]:
    indexes: list[int] = []
    for detail_id in _group_detail_ids(group):
        index = detail_index_by_id.get(_identity_key(detail_id))
        if index is not None and index not in indexes:
            indexes.append(index)
    return indexes


def _group_detail_ids(group: dict[str, Any]) -> list[Any]:
    for key in ("detailIds", "requestDetailIds", "detail_ids", "request_detail_ids"):
        values = _list_values(group.get(key))
        if values:
            return values
    return []


def _normalize_detail_indexes(value: Any, detail_count: int) -> list[int]:
    indexes: list[int] = []
    for item in _list_values(value):
        try:
            index = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= index < detail_count and index not in indexes:
            indexes.append(index)
    return indexes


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
