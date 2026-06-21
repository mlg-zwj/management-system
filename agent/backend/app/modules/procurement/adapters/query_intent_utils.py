"""采购查询 intent 通用数据工具。"""

from __future__ import annotations

from typing import Any


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def snapshot_state(snapshot: Any) -> dict[str, Any]:
    state = getattr(snapshot, "state", None)
    return state if isinstance(state, dict) else {}


def attachment_value(attachment: Any, key: str) -> Any:
    if isinstance(attachment, dict):
        return attachment.get(key)
    return getattr(attachment, key, None)
