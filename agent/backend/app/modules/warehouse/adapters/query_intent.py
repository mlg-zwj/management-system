"""仓库查询意图、仓库名和上下文选择解析。"""

from __future__ import annotations

import re
from typing import Any

WAREHOUSE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
COMPLETE_MOLD_CODE_RE = re.compile(
    r"^M[A-Za-z0-9]+(?:[-_.][A-Za-z]+\d+)+$",
    re.I,
)
INCOMPLETE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{4,}(?:[-_.][A-Za-z]*)?(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_NAMES = ("物料库", "半成品库", "成品库", "闲置库", "车间临时库")
WAREHOUSE_ALIASES = {
    "材料库": "物料库",
    "原料库": "物料库",
    "物料库存": "物料库",
    "半成品库存": "半成品库",
    "成品库存": "成品库",
    "闲置库存": "闲置库",
    "临时库": "车间临时库",
    "车间临时库存": "车间临时库",
    "车间库": "车间临时库",
}
WAREHOUSE_LIST_KEYWORDS = (
    "有哪些仓库",
    "哪些仓库",
    "仓库列表",
    "都有哪些库",
    "有什么仓库",
    "都有什么仓库",
    "当前仓库",
    "当前都有什么库",
    "查看仓库",
    "看仓库",
    "查仓库",
)
WAREHOUSE_MOLD_LIST_KEYWORDS = ("模具号", "模号", "哪些模具", "哪些模号", "有哪些模具")
WAREHOUSE_GENERIC_MOLD_LIST_KEYWORDS = ("有什么", "有哪些", "库存", "查库", "查询", "查看", "查一下", "看看")
WAREHOUSE_STRICT_PART_DETAIL_KEYWORDS = ("零件", "明细")
WAREHOUSE_PART_DETAIL_KEYWORDS = ("零件", "明细", "有什么", "有哪些", "库存", "查库")
WAREHOUSE_CONTEXT_MOLD_REFERENCES = ("这个模具", "该模具", "刚才那个模具", "上一个模具", "它")
WAREHOUSE_ITEM_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?=[A-Za-z0-9_.-]*\d)[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_ITEM_CODE_EXCLUSIONS = {"ERP", "PO", "PR", "WO"}


def is_warehouse_list_question(content: str) -> bool:
    normalized = content.strip().lower()
    return any(keyword in normalized for keyword in WAREHOUSE_LIST_KEYWORDS)


def extract_warehouse_name(content: str) -> str:
    for name in sorted(WAREHOUSE_NAMES, key=len, reverse=True):
        if name in content:
            return name
    for alias, name in WAREHOUSE_ALIASES.items():
        if alias in content:
            return name
    return ""


def normalize_warehouse_name(value: Any) -> str:
    text = str(value or "").strip()
    if text in WAREHOUSE_NAMES:
        return text
    return WAREHOUSE_ALIASES.get(text, "")


def warehouse_list_result(question: str) -> dict[str, Any]:
    rows = [{"warehouseName": name} for name in WAREHOUSE_NAMES]
    return {
        "status": "ok",
        "intent": "list_warehouses",
        "request": {
            "intent": "list_warehouses",
            "warehouseName": "",
            "moldNo": "",
            "question": question.strip(),
            "readOnly": True,
        },
        "warehouseName": "",
        "moldNo": "",
        "partNo": "",
        "warehouses": list(WAREHOUSE_NAMES),
        "moldNos": [],
        "columns": [{"key": "warehouseName", "label": "仓库"}],
        "rows": rows,
        "total": len(rows),
        "errors": [],
    }


def extract_warehouse_mold_no(content: str) -> str:
    match = WAREHOUSE_MOLD_CODE_RE.search(content)
    return match.group(0) if match else ""


def warehouse_incomplete_code_parts(content: str, mold_no: str) -> list[str]:
    if (mold_no and not is_complete_mold_no(mold_no)) or (
        not mold_no and extract_incomplete_mold_no(content)
    ):
        return ["模具号"]
    return []


def is_complete_mold_no(value: str) -> bool:
    code = str(value or "").strip()
    return bool(COMPLETE_MOLD_CODE_RE.fullmatch(code))


def extract_incomplete_mold_no(content: str) -> str:
    masked = WAREHOUSE_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)
    match = INCOMPLETE_MOLD_CODE_RE.search(masked)
    return match.group(0).strip() if match else ""


def is_bare_warehouse_mold_no(content: str, mold_no: str) -> bool:
    normalized = content.strip().strip("。.!！?？")
    return bool(mold_no) and normalized.upper() == mold_no.upper()


def is_bare_warehouse_name(content: str, warehouse_name: str) -> bool:
    normalized = content.strip().strip("。.!！?？")
    return bool(warehouse_name) and normalized == warehouse_name


def warehouse_mold_list_requested(content: str) -> bool:
    return any(keyword in content for keyword in WAREHOUSE_MOLD_LIST_KEYWORDS)


def warehouse_generic_mold_list_requested(content: str, *, warehouse_name: str, mold_no: str = "") -> bool:
    if not warehouse_name or warehouse_name == "闲置库" or mold_no:
        return False
    if warehouse_mold_list_requested(content):
        return True
    if warehouse_strict_part_detail_requested(content):
        return False
    return any(keyword in content for keyword in WAREHOUSE_GENERIC_MOLD_LIST_KEYWORDS)


def warehouse_strict_part_detail_requested(content: str) -> bool:
    return any(keyword in content for keyword in WAREHOUSE_STRICT_PART_DETAIL_KEYWORDS)


def warehouse_part_detail_requested(content: str) -> bool:
    return any(keyword in content for keyword in WAREHOUSE_PART_DETAIL_KEYWORDS)


def extract_warehouse_item_code(content: str) -> str:
    mold_no = extract_warehouse_mold_no(content).upper()
    candidates: list[str] = []
    for match in WAREHOUSE_ITEM_CODE_RE.finditer(content):
        candidate = match.group(0).strip().strip("，,。；;：:()（）[]【】").upper()
        if not candidate or candidate == mold_no:
            continue
        if candidate in WAREHOUSE_ITEM_CODE_EXCLUSIONS or candidate.startswith(("PO", "PR", "WO")):
            continue
        if WAREHOUSE_MOLD_CODE_RE.fullmatch(candidate):
            continue
        if candidate not in candidates:
            candidates.append(candidate)
    return candidates[0] if len(candidates) == 1 else ""


def warehouse_location_query_requested(content: str) -> bool:
    return any(
        keyword in content
        for keyword in ("哪个仓库", "哪些仓库", "在哪个库", "在哪些库", "在哪个仓库", "在哪些仓库", "在哪里")
    )


def mentions_previous_mold(content: str) -> bool:
    return any(keyword in content for keyword in WAREHOUSE_CONTEXT_MOLD_REFERENCES)


def mentions_previous_warehouse(content: str) -> bool:
    return any(keyword in content for keyword in ("这个仓库", "该仓库", "刚才那个仓库", "上一个仓库"))


def warehouse_from_context_selection(content: str, context: dict[str, Any]) -> str:
    explicit = extract_warehouse_name(content)
    if explicit:
        return explicit
    matches = _list_dicts(context.get("matchedWarehouses"))
    if not matches:
        return ""
    index = warehouse_selection_index(content)
    if index is not None and 0 <= index < len(matches):
        return normalize_warehouse_name(matches[index].get("warehouseName")) or str(
            matches[index].get("warehouseName") or ""
        ).strip()
    if any(keyword in content for keyword in ("这个", "这个仓库", "就查这个", "查这个")) and len(matches) == 1:
        return str(matches[0].get("warehouseName") or "").strip()
    return ""


def warehouse_selection_index(content: str) -> int | None:
    normalized = content.strip()
    digit_match = re.search(
        r"(?<![A-Za-z0-9_.-])(?:第\s*)?([1-9]\d*)\s*(?:个|项|条)?(?![A-Za-z0-9_.-])",
        normalized,
    )
    if digit_match:
        return int(digit_match.group(1)) - 1
    ordinal_map = {
        "第一个": 0,
        "第一": 0,
        "一个": 0,
        "第二个": 1,
        "第二": 1,
        "二": 1,
        "第三个": 2,
        "第三": 2,
        "三": 2,
        "第四个": 3,
        "第四": 3,
        "四": 3,
        "第五个": 4,
        "第五": 4,
        "五": 4,
    }
    for keyword, index in ordinal_map.items():
        if keyword in normalized:
            return index
    return None


def looks_like_warehouse_selection_attempt(
    content: str,
    context: dict[str, Any],
) -> bool:
    pending = context.get("pendingSelection") if isinstance(context.get("pendingSelection"), dict) else {}
    if pending.get("type") != "warehouse_for_mold":
        return False
    normalized = content.strip()
    if not normalized:
        return False
    if warehouse_selection_index(normalized) is not None:
        return True
    if any(keyword in normalized for keyword in ("仓库", "库", "第", "选", "查这个", "就这个")):
        return True
    return bool(re.fullmatch(r"[1-9]\d*", normalized))


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
