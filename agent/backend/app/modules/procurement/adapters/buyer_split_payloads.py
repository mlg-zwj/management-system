"""采购员 ERP 拆单、收货点和已拆单恢复 payload 适配。"""

from __future__ import annotations

import re
from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _clean_none,
    _dict,
    _first_list_dicts,
    _first_non_empty,
    _first_non_empty_from_sources,
    _int_or_none,
    _list_dicts,
    _list_values,
    _positive_int,
    _str_or_none,
)

DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES = 30


def _auto_route_results_from_split(erp_split: dict[str, Any]) -> list[dict[str, Any]]:
    split_result = _dict(erp_split.get("result"))
    return _list_dicts(_first_non_empty(split_result, "autoRouteResults", "auto_route_results"))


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


def _erp_split_assignments(
    split_detail: dict[str, Any],
    requested_groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    pending_details = _erp_pending_details(split_detail)
    erp_groups = _list_dicts(split_detail.get("groups"))
    if not pending_details:
        raise ValueError("ERP 未返回可拆单明细。")
    if not erp_groups:
        raise ValueError("ERP 未返回拆单分组。")

    first_group_key = _str_or_none(erp_groups[0].get("groupKey"))
    detail_group_key = _erp_detail_group_key_map(erp_groups)
    site_by_group_key = _receive_sites_by_erp_group_key(erp_groups, requested_groups)

    assignments: list[dict[str, Any]] = []
    for detail in pending_details:
        request_detail_id = _int_or_none(
            _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
        )
        if request_detail_id is None:
            continue
        target_group_key = detail_group_key.get(request_detail_id) or first_group_key
        if not target_group_key:
            raise ValueError("ERP 拆单分组缺少 groupKey。")
        site = site_by_group_key.get(target_group_key)
        if site is None:
            raise ValueError("请为每个拆单分组选择收货地区。")
        assignments.append(
            {
                "requestDetailId": request_detail_id,
                "targetGroupKey": target_group_key,
                "receiveSiteId": site.get("receiveSiteId"),
                "receiveSiteName": site.get("receiveSiteName"),
                "receiveSiteType": site.get("receiveSiteType"),
                "receiveAddressSnapshot": site.get("receiveAddressSnapshot"),
            }
        )
    if not assignments:
        raise ValueError("ERP 拆单明细缺少 requestDetailId。")
    return assignments


def _receive_sites_by_erp_group_key(
    erp_groups: list[dict[str, Any]],
    requested_groups: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    requested_by_key = {
        str(group.get("groupKey")): site
        for group in requested_groups
        if group.get("groupKey") and (site := _receive_site_from_group(group))
    }
    site_by_group_key: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for index, erp_group in enumerate(erp_groups):
        erp_group_key = _str_or_none(erp_group.get("groupKey"))
        if not erp_group_key:
            continue
        site = requested_by_key.get(erp_group_key)
        if site is None and index < len(requested_groups):
            site = _receive_site_from_group(requested_groups[index])
        if site is None:
            missing.append(
                _str_or_none(
                    _first_non_empty(erp_group, "groupName", "categoryName", "moldNo", "groupKey")
                )
                or f"分组 {index + 1}"
            )
            continue
        site_by_group_key[erp_group_key] = site
    if missing:
        raise ValueError(f"请为每个拆单分组选择收货地区：{', '.join(missing)}。")
    if not site_by_group_key:
        raise ValueError("请为每个拆单分组选择收货地区。")
    return site_by_group_key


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


def _suppliers_for_inquiry_group(
    *,
    task: dict[str, Any],
    erp_group: dict[str, Any],
    requested_group: dict[str, Any],
    allow_task_fallback: bool,
) -> list[dict[str, Any]]:
    _ = (task, requested_group, allow_task_fallback)
    return _supplier_refs_from_group(erp_group)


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
        category_name = _str_or_none(
            _first_non_empty(
                erp_group, "categoryName", "category_name", "ruleCategory", "rule_category"
            )
        )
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


def _decision_rows_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    source = _dict(payload)
    return _first_list_dicts(source, "rows", "items", "list", "groups", "data")


def _decision_row_request_id(row: dict[str, Any]) -> int | None:
    return _int_or_none(
        _first_non_empty(
            row,
            "requestId",
            "request_id",
            "purchaseRequestId",
            "purchase_request_id",
            "approvalRequestId",
            "approval_request_id",
        )
    )


def _task_request_id(task: dict[str, Any]) -> int | None:
    sources = [
        task,
        _dict(task.get("approvalResult")),
        _dict(task.get("purchaseApproval")),
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
    ]
    for source in sources:
        value = _first_non_empty(
            source,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
            "id",
        )
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    request_key = _str_or_none(task.get("requestKey"))
    if request_key:
        match = re.search(r"(?:purchase-approval|approval|request)[:\-](\d+)", request_key)
        if match:
            return _int_or_none(match.group(1))
    return None


def _fallback_requested_split_groups(
    task: dict[str, Any],
    requested_groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    source_groups = requested_groups or _list_dicts(task.get("splitGroups"))
    fallback_groups: list[dict[str, Any]] = []
    for group in source_groups:
        fallback_groups.append(
            {
                **group,
                "details": _group_details(group, task),
            }
        )
    return fallback_groups


def _matching_fallback_group(
    row: dict[str, Any],
    fallback_groups: list[dict[str, Any]],
    index: int,
) -> dict[str, Any]:
    row_group_key = _str_or_none(_first_non_empty(row, "groupKey", "group_key"))
    row_category = _str_or_none(_first_non_empty(row, "categoryName", "category_name"))
    row_biz_type = _str_or_none(_first_non_empty(row, "bizType", "biz_type"))
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    for group in fallback_groups:
        group_key = _str_or_none(_first_non_empty(group, "groupKey", "group_key"))
        if row_group_key and group_key == row_group_key:
            return group
    for group in fallback_groups:
        group_category = _str_or_none(_first_non_empty(group, "categoryName", "category_name"))
        group_biz_type = _str_or_none(_first_non_empty(group, "bizType", "biz_type"))
        group_mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no"))
        if row_category and group_category == row_category:
            return group
        if row_biz_type and group_biz_type == row_biz_type:
            return group
        if row_mold_no and group_mold_no == row_mold_no:
            return group
    return fallback_groups[index - 1] if index - 1 < len(fallback_groups) else {}


def _matching_decision_rows_for_task(
    decision_rows: list[dict[str, Any]],
    task: dict[str, Any],
) -> list[dict[str, Any]]:
    request_no = _str_or_none(_first_non_empty(task, "requestNo", "orderNo"))
    mold_nos = _task_mold_nos(task)
    matched = [
        row
        for row in decision_rows
        if _decision_row_matches_task(row, request_no=request_no, mold_nos=mold_nos)
    ]
    matched.sort(
        key=lambda row: (
            _decision_row_request_id(row) or 0,
            _int_or_none(_first_non_empty(row, "groupId", "group_id", "id")) or 0,
        )
    )
    return matched


def _decision_row_matches_task(
    row: dict[str, Any],
    *,
    request_no: str | None,
    mold_nos: set[str],
) -> bool:
    row_request_no = _str_or_none(_first_non_empty(row, "requestNo", "request_no"))
    if request_no and row_request_no == request_no:
        return True
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    return bool(row_mold_no and row_mold_no in mold_nos)


def _task_mold_nos(task: dict[str, Any]) -> set[str]:
    mold_nos: set[str] = set()
    for source in [
        task,
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
        _dict(task.get("approvalResult")),
    ]:
        mold_no = _str_or_none(_first_non_empty(source, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for detail in _list_dicts(task.get("details")):
        mold_no = _str_or_none(_first_non_empty(detail, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for group in _list_dicts(task.get("splitGroups")):
        mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
        for detail in _list_dicts(group.get("details")):
            detail_mold_no = _str_or_none(_first_non_empty(detail, "moldNo", "mold_no", "moldCode"))
            if detail_mold_no:
                mold_nos.add(detail_mold_no)
    return mold_nos


def _existing_erp_group_from_decision(
    *,
    row: dict[str, Any],
    detail_payload: dict[str, Any],
    requested_group: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    sources = [detail_payload, row, requested_group]
    group_id = _int_or_none(_first_non_empty_from_sources(sources, "groupId", "group_id", "id"))
    group_no = _str_or_none(_first_non_empty_from_sources(sources, "groupNo", "group_no"))
    group_key = (
        _str_or_none(
            _first_non_empty_from_sources(
                sources,
                "groupKey",
                "group_key",
                "erpGroupKey",
                "erp_group_key",
            )
        )
        or _str_or_none(requested_group.get("groupKey"))
        or f"erp-existing:{group_id or group_no or index}"
    )
    details = (
        _first_list_dicts(detail_payload, "details", "detailRows", "detail_rows", "rows", "items")
        or _first_list_dicts(row, "details", "detailRows", "detail_rows", "rows", "items")
        or _list_dicts(requested_group.get("details"))
    )
    detail_ids = [
        detail_id
        for detail in details
        if (
            detail_id := _int_or_none(
                _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
            )
        )
        is not None
    ]
    return _clean_none(
        {
            "groupKey": group_key,
            "groupId": group_id,
            "groupNo": group_no,
            "categoryName": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "categoryName",
                    "category_name",
                    "ruleCategory",
                    "rule_category",
                )
            ),
            "bizType": _str_or_none(
                _first_non_empty_from_sources(sources, "bizType", "biz_type", "materialCategory")
            ),
            "moldNo": _str_or_none(_first_non_empty_from_sources(sources, "moldNo", "mold_no")),
            "receiveSiteId": _int_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteId", "receive_site_id")
            ),
            "receiveSiteName": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteName", "receive_site_name")
            ),
            "receiveSiteType": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteType", "receive_site_type")
            ),
            "receiveAddressSnapshot": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "receiveAddressSnapshot",
                    "receive_address_snapshot",
                )
            ),
            "groupStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "groupStatus", "group_status")
            ),
            "splitStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "splitStatus", "split_status")
            ),
            "orderId": _first_non_empty_from_sources(sources, "orderId", "order_id"),
            "orderNo": _str_or_none(_first_non_empty_from_sources(sources, "orderNo", "order_no")),
            "detailIds": detail_ids,
            "details": details,
        }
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
