"""ERP 拆单结果转采购询价分组。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _dict,
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _positive_int,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _erp_detail_payload,
    _erp_group_detail_ids,
    _erp_pending_details,
    _receive_site_from_group,
    _split_result_groups,
)
from backend.app.modules.procurement.adapters.buyer_split_receive_sites import (
    _receive_sites_by_erp_group_key,
)
from backend.app.modules.procurement.adapters.buyer_split_supplier_refs import (
    _suppliers_for_inquiry_group,
)
from backend.app.modules.procurement.adapters.split_group_categories import (
    consistent_detail_rule_category,
    first_rule_category,
)

DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES = 30


def _auto_route_results_from_split(erp_split: dict[str, Any]) -> list[dict[str, Any]]:
    split_result = _dict(erp_split.get("result"))
    return _list_dicts(_first_non_empty(split_result, "autoRouteResults", "auto_route_results"))


def _requested_group_for_erp_group(
    erp_group: dict[str, Any],
    requested_groups: list[dict[str, Any]],
    index: int,
) -> dict[str, Any]:
    group_key = _str_or_none(_first_non_empty(erp_group, "groupKey", "group_key"))
    if group_key:
        for group in requested_groups:
            if _str_or_none(_first_non_empty(group, "groupKey", "group_key")) == group_key:
                return group
    return requested_groups[index - 1] if index - 1 < len(requested_groups) else {}


def _inquiry_groups_from_erp_split(
    *,
    task: dict[str, Any],
    requested_groups: list[dict[str, Any]],
    erp_split: dict[str, Any],
    default_reply_timeout_minutes: int = DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES,
) -> list[dict[str, Any]]:
    split_detail = _dict(erp_split.get("detail"))
    split_result = _dict(erp_split.get("result"))
    pending_details = _erp_pending_details(split_detail)
    erp_groups = _list_dicts(split_detail.get("groups"))
    result_groups = _split_result_groups(split_result)
    assignments = _list_dicts(_dict(erp_split.get("payload")).get("assignments"))
    assignment_by_detail_id = {
        _int_or_none(item.get("requestDetailId")): item
        for item in assignments
        if _int_or_none(item.get("requestDetailId")) is not None
    }
    details_by_id = {
        _int_or_none(
            _first_non_empty(item, "requestDetailId", "detailId", "request_detail_id", "id")
        ): item
        for item in pending_details
        if _int_or_none(
            _first_non_empty(item, "requestDetailId", "detailId", "request_detail_id", "id")
        )
        is not None
    }
    site_by_group_key = _receive_sites_by_erp_group_key(erp_groups, requested_groups)

    groups: list[dict[str, Any]] = []
    used_detail_ids: set[int] = set()
    for index, erp_group in enumerate(erp_groups, start=1):
        group_key = _str_or_none(erp_group.get("groupKey"))
        if not group_key:
            continue
        detail_ids = [_int_or_none(value) for value in _erp_group_detail_ids(erp_group)]
        normalized_ids = [item for item in detail_ids if item is not None]
        if not normalized_ids and index == 1:
            normalized_ids = list(details_by_id)
        group_details: list[dict[str, Any]] = []
        for detail_id in normalized_ids:
            detail = details_by_id.get(detail_id)
            if detail is None:
                continue
            assignment = assignment_by_detail_id.get(detail_id) or {}
            group_details.append(_erp_detail_payload(detail, assignment))
            used_detail_ids.add(detail_id)
        if not group_details:
            continue
        requested_group = _requested_group_for_erp_group(erp_group, requested_groups, index)
        group_suppliers = _suppliers_for_inquiry_group(
            task=task,
            erp_group=erp_group,
            requested_group=requested_group,
            allow_task_fallback=len(erp_groups) <= 1,
        )
        result_group = result_groups[index - 1] if index - 1 < len(result_groups) else {}
        site = (
            _receive_site_from_group(group_details[0])
            or _receive_site_from_group(erp_group)
            or site_by_group_key.get(group_key)
        )
        group_no = _str_or_none(_first_non_empty(result_group, "groupNo", "group_no"))
        category_name = first_rule_category(erp_group) or consistent_detail_rule_category(group_details)
        biz_type = _str_or_none(
            _first_non_empty(
                erp_group, "bizType", "biz_type", "materialCategory", "material_category"
            )
        )
        groups.append(
            {
                "groupKey": group_key,
                "groupName": group_no
                or category_name
                or _str_or_none(_first_non_empty(erp_group, "moldNo"))
                or f"ERP拆单分组 {index}",
                "categoryName": category_name,
                "bizType": biz_type,
                "details": group_details,
                "suppliers": group_suppliers,
                "receiveSiteId": site.get("receiveSiteId") if site else None,
                "receiveSiteName": site.get("receiveSiteName") if site else None,
                "receiveSiteType": site.get("receiveSiteType") if site else None,
                "receiveAddressSnapshot": site.get("receiveAddressSnapshot") if site else None,
                "groupStatus": _str_or_none(
                    _first_non_empty(erp_group, "groupStatus", "group_status")
                ),
                "splitStatus": _str_or_none(
                    _first_non_empty(erp_group, "splitStatus", "split_status")
                ),
                "orderId": _first_non_empty(erp_group, "orderId", "order_id"),
                "orderNo": _str_or_none(_first_non_empty(erp_group, "orderNo", "order_no")),
                "quoteTtlHours": _positive_int(requested_groups[0].get("quoteTtlHours"), 24)
                if requested_groups
                else _positive_int(task.get("quoteTtlHours"), 24),
                "replyTimeoutMinutes": _positive_int(
                    requested_groups[0].get("replyTimeoutMinutes"),
                    _positive_int(task.get("replyTimeoutMinutes"), default_reply_timeout_minutes),
                )
                if requested_groups
                else _positive_int(
                    task.get("replyTimeoutMinutes"),
                    default_reply_timeout_minutes,
                ),
                "erpSplitGroupId": _first_non_empty(result_group, "groupId", "group_id"),
                "erpSplitGroupNo": group_no,
            }
        )

    remaining_details = [
        detail
        for detail_id, detail in details_by_id.items()
        if detail_id is not None and detail_id not in used_detail_ids
    ]
    if remaining_details and groups:
        groups[0]["details"].extend(
            _erp_detail_payload(
                detail,
                assignment_by_detail_id.get(
                    _int_or_none(
                        _first_non_empty(
                            detail, "requestDetailId", "detailId", "request_detail_id", "id"
                        )
                    )
                )
                or {},
            )
            for detail in remaining_details
        )
    return groups
