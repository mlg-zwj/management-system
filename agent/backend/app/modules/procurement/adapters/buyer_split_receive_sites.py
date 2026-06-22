"""采购员 ERP 拆单收货地区绑定。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_non_empty,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _receive_site_from_group,
)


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
