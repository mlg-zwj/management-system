"""采购员待拆单任务的默认拆单分组归一化。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_non_empty,
    _identity_key,
    _int_or_none,
    _list_dicts,
    _list_values,
)
from backend.app.modules.procurement.adapters.split_group_categories import (
    consistent_detail_rule_category,
    first_rule_category,
    normalize_split_group_category,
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
            category_name = first_rule_category(group) or consistent_detail_rule_category(group_details)
            normalized_groups.append(
                normalize_split_group_category(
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
                            )
                            or category_name
                            or _first_non_empty(group, "bizType", "biz_type")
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
                    },
                    fallback_details=group_details,
                )
            )
        return normalized_groups
    category_name = consistent_detail_rule_category(details)
    return [
        normalize_split_group_category(
            {
                "groupKey": "group-1",
                "groupName": category_name or "默认拆单分组",
                "detailIndexes": list(range(len(details))),
                "details": details,
            },
            fallback_details=details,
        )
    ]


def _normalize_split_groups(
    groups: list[dict[str, Any]],
    details: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    all_details = _list_dicts(details)
    detail_index_by_id = _detail_index_by_id(all_details)
    normalized_groups: list[dict[str, Any]] = []
    for index, group in enumerate(groups, start=1):
        group_details = _list_dicts(group.get("details"))
        detail_indexes = _normalize_detail_indexes(group.get("detailIndexes"), len(all_details))
        if not detail_indexes:
            detail_indexes = _detail_indexes_from_group_ids(group, detail_index_by_id)
        if not group_details and detail_indexes:
            group_details = [
                all_details[item] for item in detail_indexes if 0 <= item < len(all_details)
            ]
        category_name = first_rule_category(group) or consistent_detail_rule_category(group_details)
        normalized_groups.append(
            normalize_split_group_category(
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
                        _first_non_empty(group, "groupName", "name")
                        or category_name
                        or _first_non_empty(group, "bizType", "biz_type")
                        or f"拆单分组 {index}"
                    ),
                    "detailIndexes": detail_indexes or group.get("detailIndexes"),
                    "details": group_details or group.get("details"),
                },
                fallback_details=group_details,
            )
        )
    return normalized_groups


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
