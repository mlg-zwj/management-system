"""采购员 ERP 拆单明细、收货点和分组摘要 payload 适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_list_dicts,
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _list_values,
    _str_or_none,
)


def _erp_pending_details(split_detail: dict[str, Any]) -> list[dict[str, Any]]:
    direct_details = _list_dicts(split_detail.get("pendingDetails")) or _list_dicts(
        split_detail.get("details")
    )
    if direct_details:
        return direct_details
    grouped_details: list[dict[str, Any]] = []
    for group in _list_dicts(split_detail.get("groups")):
        grouped_details.extend(
            _first_list_dicts(group, "pendingDetails", "details", "detailList", "rows")
        )
    return grouped_details


def _erp_detail_group_key_map(erp_groups: list[dict[str, Any]]) -> dict[int, str]:
    detail_group_key: dict[int, str] = {}
    for group in erp_groups:
        group_key = _str_or_none(group.get("groupKey"))
        if not group_key:
            continue
        for value in _erp_group_detail_ids(group):
            detail_id = _int_or_none(value)
            if detail_id is not None:
                detail_group_key[detail_id] = group_key
    return detail_group_key


def _erp_group_detail_ids(group: dict[str, Any]) -> list[Any]:
    direct_ids = (
        _list_values(group.get("detailIds"))
        or _list_values(group.get("requestDetailIds"))
        or _list_values(group.get("detail_ids"))
        or _list_values(group.get("request_detail_ids"))
    )
    if direct_ids:
        return direct_ids
    ids: list[Any] = []
    for detail in _first_list_dicts(group, "pendingDetails", "details", "detailList", "rows"):
        detail_id = _first_non_empty(
            detail,
            "requestDetailId",
            "detailId",
            "request_detail_id",
            "id",
        )
        if detail_id not in (None, ""):
            ids.append(detail_id)
    return ids


def _erp_detail_payload(detail: dict[str, Any], assignment: dict[str, Any]) -> dict[str, Any]:
    return {
        **detail,
        "requestDetailId": _int_or_none(
            _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
        ),
        "materialNo": _first_non_empty(detail, "materialNo", "material_no"),
        "materialName": _first_non_empty(detail, "materialName", "material_name", "name"),
        "specification": _first_non_empty(detail, "specification", "spec"),
        "quantity": _first_non_empty(
            detail,
            "quantity",
            "remainingQuantity",
            "remaining_quantity",
            "groupQuantity",
            "group_quantity",
        ),
        "receiveSiteId": _int_or_none(assignment.get("receiveSiteId")),
        "receiveSiteName": _str_or_none(assignment.get("receiveSiteName")),
        "receiveSiteType": _str_or_none(assignment.get("receiveSiteType")),
        "receiveAddressSnapshot": _str_or_none(assignment.get("receiveAddressSnapshot")),
    }


def _erp_split_summary(
    *,
    request_id: int,
    assignments: list[dict[str, Any]],
    split_result: dict[str, Any],
) -> dict[str, Any]:
    result_groups = _split_result_groups(split_result)
    return {
        "requestId": request_id,
        "assignmentCount": len(assignments),
        "groupCount": _int_or_none(_first_non_empty(split_result, "groupCount", "group_count"))
        or len(result_groups),
        "groups": [
            {
                "groupId": _first_non_empty(group, "groupId", "group_id"),
                "groupNo": _first_non_empty(group, "groupNo", "group_no"),
            }
            for group in result_groups
        ],
    }


def _group_details(group: dict[str, Any], task: dict[str, Any]) -> list[dict[str, Any]]:
    details = _list_dicts(group.get("details"))
    if details:
        return details
    all_details = _list_dicts(task.get("details"))
    indexes = group.get("detailIndexes")
    if isinstance(indexes, list):
        selected = []
        for value in indexes:
            try:
                index = int(value)
            except (TypeError, ValueError):
                continue
            if 0 <= index < len(all_details):
                selected.append(all_details[index])
        if selected:
            return selected
    return all_details


def _receive_site_from_group(group: dict[str, Any]) -> dict[str, Any] | None:
    receive_site_id = _int_or_none(_first_non_empty(group, "receiveSiteId", "receive_site_id"))
    receive_site_name = _str_or_none(
        _first_non_empty(group, "receiveSiteName", "receive_site_name")
    )
    receive_site_type = _str_or_none(
        _first_non_empty(group, "receiveSiteType", "receive_site_type")
    )
    receive_address = (
        _str_or_none(_first_non_empty(group, "receiveAddressSnapshot", "receive_address_snapshot"))
        or receive_site_name
    )
    if receive_site_id is None and receive_site_name:
        fallback = _fixed_receive_site(receive_site_name)
        receive_site_id = fallback.get("receiveSiteId")
        receive_site_type = receive_site_type or fallback.get("receiveSiteType")
        receive_address = receive_address or fallback.get("receiveAddressSnapshot")
    if receive_site_id is None or not receive_site_name:
        return None
    return {
        "receiveSiteId": receive_site_id,
        "receiveSiteName": receive_site_name,
        "receiveSiteType": receive_site_type or "factory",
        "receiveAddressSnapshot": receive_address or receive_site_name,
    }


def _fixed_receive_site(receive_site_name: str) -> dict[str, Any]:
    normalized = receive_site_name.strip()
    if "江苏" in normalized:
        return {
            "receiveSiteId": 2,
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": normalized,
        }
    return {
        "receiveSiteId": 1,
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": normalized,
    }


def _split_result_groups(split_result: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_dicts(split_result.get("groups"))
