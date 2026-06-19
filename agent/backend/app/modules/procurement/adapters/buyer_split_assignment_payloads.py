"""采购员 ERP 拆单确认 assignment payload。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_non_empty,
    _int_or_none,
    _list_dicts,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _erp_detail_group_key_map,
    _erp_pending_details,
)
from backend.app.modules.procurement.adapters.buyer_split_receive_sites import (
    _receive_sites_by_erp_group_key,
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
