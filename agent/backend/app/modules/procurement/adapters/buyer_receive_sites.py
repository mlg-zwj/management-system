"""采购员收货点 payload 适配。"""

from __future__ import annotations

import json
from typing import Any

DEFAULT_BUYER_RECEIVE_SITES = [
    {
        "receiveSiteId": 1,
        "receiveSiteName": "青岛",
        "receiveSiteType": "factory", "receiveAddressSnapshot": "青岛", "siteTypeLabel": "本厂",
    },
    {
        "receiveSiteId": 2,
        "receiveSiteName": "江苏",
        "receiveSiteType": "factory", "receiveAddressSnapshot": "江苏", "siteTypeLabel": "本厂",
    },
]


def fallback_receive_sites(value: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(value) if value.strip() else []
    except json.JSONDecodeError:
        parsed = []
    return normalize_receive_sites(parsed) or DEFAULT_BUYER_RECEIVE_SITES


def normalize_receive_sites(payload: Any) -> list[dict[str, Any]]:
    sites: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _receive_site_rows(payload):
        if not isinstance(item, dict):
            continue
        site = _normalize_receive_site(item)
        if site is None:
            continue
        key = str(site.get("receiveSiteId") or site.get("receiveSiteName"))
        if key in seen:
            continue
        seen.add(key)
        sites.append(site)
    return sites


def _receive_site_rows(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("rows", "records", "items", "list"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    data = payload.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("rows", "records", "items", "list"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def _normalize_receive_site(item: dict[str, Any]) -> dict[str, Any] | None:
    receive_site_id = _int_or_raw(
        _first_non_empty(item, "receiveSiteId", "siteId", "id", "receive_site_id", "site_id")
    )
    receive_site_name = _str_or_none(
        _first_non_empty(item, "receiveSiteName", "siteName", "name", "receive_site_name", "site_name")
    )
    if receive_site_id is None or not receive_site_name:
        return None
    receive_site_type = _str_or_none(
        _first_non_empty(item, "receiveSiteType", "siteType", "receive_site_type", "site_type")
    )
    address = _str_or_none(
        _first_non_empty(
            item,
            "receiveAddressSnapshot",
            "addressSnapshot",
            "address",
            "receive_address_snapshot",
            "address_snapshot",
        )
    )
    site = {
        "receiveSiteId": receive_site_id,
        "receiveSiteName": receive_site_name,
        "receiveSiteType": receive_site_type,
        "receiveAddressSnapshot": address or receive_site_name,
        "siteCode": _str_or_none(_first_non_empty(item, "siteCode", "site_code")),
        "siteTypeLabel": receive_site_type_label(receive_site_type),
    }
    return {key: value for key, value in site.items() if value not in (None, "")}


def receive_site_type_label(site_type: str | None) -> str | None:
    if site_type == "factory":
        return "本厂"
    if site_type == "outsource":
        return "委外点"
    return site_type


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None


def _int_or_raw(value: Any) -> int | str | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return str(value).strip() or None
