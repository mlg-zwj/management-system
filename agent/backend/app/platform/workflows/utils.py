from __future__ import annotations

from typing import Any


def normalize_role_key(value: str | None) -> str:
    return str(value or "").strip().lower()


def normalize_role_key_or_none(value: str | None) -> str | None:
    normalized = normalize_role_key(value)
    return normalized or None


def str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def coerce_payload(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def first_non_empty(*values: Any) -> Any:
    for value in values:
        if value not in (None, ""):
            return value
    return ""
