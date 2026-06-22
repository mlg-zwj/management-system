"""Helpers for combining generic workflow approval detail with ERP business detail."""

from __future__ import annotations

from typing import Any


DETAIL_ROW_KEYS = (
    "details",
    "items",
    "rows",
    "materialRows",
    "previewRows",
    "pendingDetails",
)


def enrich_workflow_detail_with_business_detail(
    workflow_detail: dict[str, Any],
    business_detail: dict[str, Any] | None,
) -> dict[str, Any]:
    """Keep workflow task/node context while filling in ERP material rows."""

    if not isinstance(business_detail, dict) or not business_detail:
        return workflow_detail
    rows = first_detail_rows(business_detail)
    merged = {
        **business_detail,
        **workflow_detail,
        "businessDetail": business_detail,
        "erpDetail": business_detail,
    }
    if rows:
        merged["details"] = rows
        merged.setdefault("items", rows)
    return merged


def first_detail_rows(detail: dict[str, Any]) -> list[dict[str, Any]]:
    for key in DETAIL_ROW_KEYS:
        rows = list_dicts(detail.get(key))
        if rows:
            return rows
    data = detail.get("data")
    return first_detail_rows(data) if isinstance(data, dict) else []


def list_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
