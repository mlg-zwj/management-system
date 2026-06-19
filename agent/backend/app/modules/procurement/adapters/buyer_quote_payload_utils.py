"""采购报价 payload 适配通用解析工具。"""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any


def dict_payload(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in source and source[key] not in (None, ""):
            return source[key]
    return None


def str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def positive_int(value: Any, default: int) -> int:
    parsed = int_or_none(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed


def float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def date_or_none(value: Any) -> date | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    normalized = re.sub(r"[./]", "-", raw)
    normalized = normalized.replace("年", "-").replace("月", "-").replace("日", "")
    for candidate in (raw[:10], raw, normalized[:10], normalized):
        try:
            return date.fromisoformat(candidate)
        except ValueError:
            continue
    return None
