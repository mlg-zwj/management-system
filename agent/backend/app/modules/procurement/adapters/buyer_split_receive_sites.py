"""采购员 ERP 拆单收货地区绑定。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.buyer_payload_utils import (
    _first_non_empty,
    _int_or_none,
    _list_values,
    _str_or_none,
)
from backend.app.modules.procurement.adapters.buyer_split_erp_details import (
    _receive_site_from_group,
)


def _receive_sites_by_erp_group_key(
    erp_groups: list[dict[str, Any]],
    requested_groups: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    requested_by_key: dict[str, dict[str, Any]] = {}
    requested_sites: list[dict[str, Any]] = []
    for group in requested_groups:
        site = _receive_site_from_group(group)
        if site is None:
            continue
        requested_sites.append(site)
        for key in _group_identity_keys(group):
            requested_by_key.setdefault(key, site)

    single_requested_site = _single_requested_site(requested_sites)
    site_by_group_key: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for index, erp_group in enumerate(erp_groups):
        erp_group_key = _str_or_none(erp_group.get("groupKey"))
        if not erp_group_key:
            continue
        site = _receive_site_from_group(erp_group)
        if site is None:
            site = _matched_requested_site(erp_group, requested_by_key)
        if site is None and index < len(requested_groups):
            site = _receive_site_from_group(requested_groups[index])
        if site is None:
            site = single_requested_site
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


def _matched_requested_site(
    erp_group: dict[str, Any],
    requested_by_key: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    for key in _group_identity_keys(erp_group):
        site = requested_by_key.get(key)
        if site is not None:
            return site
    return None


def _group_identity_keys(group: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    for raw in (
        _first_non_empty(group, "groupKey", "group_key", "erpGroupKey", "erp_group_key"),
        _first_non_empty(group, "groupNo", "group_no", "erpSplitGroupNo", "erp_split_group_no"),
        _first_non_empty(group, "groupId", "group_id", "erpSplitGroupId", "erp_split_group_id"),
        _first_non_empty(group, "moldNo", "mold_no"),
        _first_non_empty(group, "categoryName", "category_name", "ruleCategory", "rule_category"),
        _first_non_empty(group, "bizType", "biz_type", "materialCategory", "material_category"),
    ):
        normalized = _identity_key(raw)
        if normalized:
            keys.add(normalized)
    for value in (
        _list_values(group.get("detailIds"))
        or _list_values(group.get("requestDetailIds"))
        or _list_values(group.get("detail_ids"))
        or _list_values(group.get("request_detail_ids"))
    ):
        normalized = _identity_key(value)
        if normalized:
            keys.add(normalized)
    for detail in group.get("details") if isinstance(group.get("details"), list) else []:
        if not isinstance(detail, dict):
            continue
        for raw in (
            _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id"),
            _first_non_empty(detail, "moldNo", "mold_no"),
            _first_non_empty(detail, "categoryName", "category_name"),
            _first_non_empty(detail, "bizType", "biz_type", "materialCategory", "material_category"),
        ):
            normalized = _identity_key(raw)
            if normalized:
                keys.add(normalized)
    return keys


def _identity_key(value: Any) -> str:
    text = _str_or_none(value)
    if text is None:
        return ""
    number = _int_or_none(text)
    return str(number) if number is not None else text.strip().lower()


def _single_requested_site(sites: list[dict[str, Any]]) -> dict[str, Any] | None:
    unique = {
        (
            _str_or_none(site.get("receiveSiteId")),
            _str_or_none(site.get("receiveSiteName")),
            _str_or_none(site.get("receiveSiteType")),
            _str_or_none(site.get("receiveAddressSnapshot")),
        )
        for site in sites
    }
    if len(unique) != 1:
        return None
    return sites[0] if sites else None
