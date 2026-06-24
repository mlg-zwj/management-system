"""拆单分组类别字段的兼容归一化。"""

from __future__ import annotations

from typing import Any


CATEGORY_KEYS = (
    "categoryName",
    "category_name",
    "ruleCategory",
    "rule_category",
    "splitRuleCategory",
    "split_rule_category",
    "legacyCategoryName",
    "legacy_category_name",
)

DETAIL_CATEGORY_KEYS = (
    *CATEGORY_KEYS,
    "materialCategory",
    "material_category",
)

GROUP_LIST_KEYS = ("splitGroups", "groups", "split_groups", "dispatchGroups")

INTERNAL_CATEGORY_VALUES = {
    "unmatched",
    "matched",
    "missing_rule_category",
    "missingrulecategory",
    "unknown",
    "null",
    "none",
    "未匹配规则",
    "未匹配规则类型",
    "未同步规则类别",
    "未同步规则类型",
}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    return [dict(item) for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _list_values(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _identity_key(value: Any) -> str:
    try:
        return str(int(str(value).strip()))
    except (TypeError, ValueError):
        return str(value).strip()


def _detail_index_by_id(details: list[dict[str, Any]]) -> dict[str, int]:
    result: dict[str, int] = {}
    for index, detail in enumerate(details):
        for key in ("requestDetailId", "request_detail_id", "detailId", "detail_id", "id"):
            value = detail.get(key)
            if value not in (None, ""):
                result[_identity_key(value)] = index
    return result


def _group_detail_ids(group: dict[str, Any]) -> list[Any]:
    for key in ("detailIds", "requestDetailIds", "detail_ids", "request_detail_ids"):
        values = _list_values(group.get(key))
        if values:
            return values
    return []


def _normalize_detail_indexes(value: Any, detail_count: int) -> list[int]:
    indexes: list[int] = []
    for item in _list_values(value):
        try:
            index = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= index < detail_count and index not in indexes:
            indexes.append(index)
    return indexes


def _details_for_group(group: dict[str, Any], details: list[dict[str, Any]]) -> list[dict[str, Any]]:
    group_details = _list_dicts(group.get("details"))
    if group_details:
        return group_details
    detail_indexes = _normalize_detail_indexes(group.get("detailIndexes"), len(details))
    detail_index_by_id = _detail_index_by_id(details)
    if not detail_indexes:
        for detail_id in _group_detail_ids(group):
            index = detail_index_by_id.get(_identity_key(detail_id))
            if index is not None and index not in detail_indexes:
                detail_indexes.append(index)
    return [details[index] for index in detail_indexes if 0 <= index < len(details)]


def clean_rule_category(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    if not text:
        return None
    normalized = text.lower().replace(" ", "_").replace("-", "_")
    if normalized in INTERNAL_CATEGORY_VALUES or text in INTERNAL_CATEGORY_VALUES:
        return None
    return text


def first_rule_category(source: dict[str, Any] | None, keys: tuple[str, ...] = CATEGORY_KEYS) -> str | None:
    if not isinstance(source, dict):
        return None
    for key in keys:
        category = clean_rule_category(source.get(key))
        if category:
            return category
    return None


def consistent_detail_rule_category(details: list[dict[str, Any]]) -> str | None:
    categories: list[str] = []
    for detail in details:
        category = first_rule_category(detail, DETAIL_CATEGORY_KEYS)
        if category and category not in categories:
            categories.append(category)
    return categories[0] if len(categories) == 1 else None


def normalize_split_group_category(
    group: dict[str, Any],
    *,
    fallback_details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    details = _list_dicts(group.get("details")) or list(fallback_details or [])
    category = first_rule_category(group) or consistent_detail_rule_category(details)
    normalized = dict(group)
    if category:
        normalized["categoryName"] = category
        normalized["category_name"] = category
        normalized.setdefault("ruleCategory", category)
        normalized.setdefault("splitRuleCategory", category)
        normalized.pop("missingRuleCategory", None)
    else:
        for key in CATEGORY_KEYS:
            normalized.pop(key, None)
        normalized["missingRuleCategory"] = True
    return normalized


def normalize_split_groups_categories(
    groups: list[dict[str, Any]],
    *,
    details: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    all_details = list(details or [])
    normalized: list[dict[str, Any]] = []
    for group in groups:
        group_details = _details_for_group(group, all_details)
        if not group_details and len(groups) == 1:
            group_details = all_details
        normalized.append(normalize_split_group_category(group, fallback_details=group_details))
    return normalized


def split_groups_from_payload(
    payload: dict[str, Any],
    *,
    fallback_details: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    for key in GROUP_LIST_KEYS:
        groups = _list_dicts(payload.get(key))
        if groups:
            return normalize_split_groups_categories(groups, details=fallback_details)
    return []
