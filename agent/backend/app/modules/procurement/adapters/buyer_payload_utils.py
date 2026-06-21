"""采购员 payload 适配层共享小工具。"""

from __future__ import annotations

from typing import Any


def _clean_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _first_list_dicts(source: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    for key in keys:
        rows = _list_dicts(source.get(key))
        if rows:
            return rows
    return []


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _first_non_empty_from_sources(sources: list[dict[str, Any]], *keys: str) -> Any:
    for source in sources:
        value = _first_non_empty(source, *keys)
        if value not in (None, "", [], {}):
            return value
    return None


def _identity_key(value: Any) -> str:
    try:
        return str(int(str(value).strip()))
    except (TypeError, ValueError):
        return str(value).strip()


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _list_values(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)
