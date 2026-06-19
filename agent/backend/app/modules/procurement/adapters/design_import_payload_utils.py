"""设计上传 payload 通用工具。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any
from uuid import UUID


def list_any(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def int_or_none(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def json_snapshot(value: Any) -> Any:
    seen: set[int] = set()

    def normalize(item: Any) -> Any:
        if item is None or isinstance(item, (str, int, float, bool)):
            return item
        if isinstance(item, datetime):
            return item.isoformat()
        if isinstance(item, UUID):
            return str(item)
        if isinstance(item, dict):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return {str(key): normalize(child) for key, child in item.items()}
            finally:
                seen.remove(object_id)
        if isinstance(item, (list, tuple, set)):
            object_id = id(item)
            if object_id in seen:
                return "[Circular]"
            seen.add(object_id)
            try:
                return [normalize(child) for child in item]
            finally:
                seen.remove(object_id)
        return str(item)

    return normalize(value)
