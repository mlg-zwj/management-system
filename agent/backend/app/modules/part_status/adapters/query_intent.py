"""零件状态查询意图、编号抽取和上下文补全。"""

from __future__ import annotations

import re
from typing import Any

PART_STATUS_CONTEXT_STATE_KEY = "part_status_query_context"

COMPLETE_MOLD_CODE_RE = re.compile(
    r"^M[A-Za-z0-9]+(?:[-_.][A-Za-z]+\d+)+$",
    re.I,
)
INCOMPLETE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{4,}(?:[-_.][A-Za-z]*)?(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_EXPLICIT_PART_RE = re.compile(
    r"(?:零件号|零件编号|零件|part\s*no|partNo)\s*[:：]?\s*([A-Za-z0-9_.-]{2,})",
    re.I,
)
PART_STATUS_TRAILING_PART_RE = re.compile(
    r"([A-Za-z0-9_.-]{2,})\s*(?:零件号|零件编号|零件)",
    re.I,
)
PART_STATUS_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:[A-Z][A-Z0-9]{0,7}[-_][A-Z0-9]{1,16}|[A-Z]{1,8}\d{1,16})(?![A-Za-z0-9_.-])",
    re.I,
)
INCOMPLETE_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:[A-Z]{1,8}\d*[-_]?|[A-Z][A-Z0-9]{0,7}[-_][A-Z]*)(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_PROJECT_RE = re.compile(
    r"(?:项目号|项目编号|项目|project\s*no|projectNo)\s*[:：]?\s*([A-Za-z0-9_.-]{2,})",
    re.I,
)
PART_STATUS_QUERY_KEYWORDS = (
    "零件状态",
    "零件进度",
    "状态查询",
    "当前状态",
    "到哪了",
    "到哪一步",
    "进行到哪",
    "流转到哪",
    "是否入库",
    "有没有入库",
    "是否发货",
    "有没有发货",
    "待开工",
    "待排产",
)
PART_STATUS_PART_CODE_EXCLUSIONS = {
    "ERP",
    "API",
    "AI",
    "APS",
    "PO",
    "PR",
    "WO",
}


def fallback_route(
    content: str,
    *,
    snapshot: Any | None = None,
    error: str,
) -> dict[str, Any] | None:
    if not query_requested(content, snapshot):
        return None
    payload = payload_from_context(snapshot, content, {})
    mold_no = str(payload.get("moldNo") or "").strip()
    part_no = str(payload.get("partNo") or "").strip()
    return {
        "skillName": "part_status_query",
        "query": " ".join(part for part in (mold_no, part_no) if part),
        "payload": payload,
        "source": "context" if has_pending(snapshot) else "fallback",
        "error": error,
    }


def fallback_skill_route(
    content: str,
    *,
    reason: str,
    decision_factory: Any,
    snapshot: Any | None = None,
) -> Any:
    route = fallback_route(
        content,
        snapshot=snapshot,
        error=reason,
    )
    if not route:
        return decision_factory(source="fallback", error=reason)
    return decision_factory(
        skill_name=str(route.get("skillName") or ""),
        query=str(route.get("query") or ""),
        payload=route.get("payload") if isinstance(route.get("payload"), dict) else {},
        source=str(route.get("source") or "fallback"),
        error=str(route.get("error") or reason),
    )


def query_requested(content: str, snapshot: Any | None = None) -> bool:
    if has_pending(snapshot):
        return True
    if any(keyword in content for keyword in ("零件状态", "零件进度")):
        return True
    has_part_code = bool(extract_part_no(content))
    has_mold_no = bool(extract_mold_no(content))
    has_part_context = "零件" in content or has_part_code or has_mold_no
    if any(keyword in content for keyword in PART_STATUS_QUERY_KEYWORDS) and has_part_context:
        return True
    return ("状态" in content or "进度" in content) and has_part_context


def payload_from_context(
    snapshot: Any | None,
    content: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    previous = context(snapshot)
    pending = previous.get("pendingQuery") if isinstance(previous.get("pendingQuery"), dict) else {}
    mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
    part_no = str(payload.get("partNo") or payload.get("part_no") or "").strip()
    project_no = str(payload.get("projectNo") or payload.get("project_no") or "").strip()
    mold_no = mold_no or extract_mold_no(content) or str(pending.get("moldNo") or "").strip()
    part_no = part_no or extract_part_no(content) or str(pending.get("partNo") or "").strip()
    project_no = (
        project_no
        or extract_project_no(content)
        or str(pending.get("projectNo") or "").strip()
    )
    return {
        "moldNo": mold_no,
        "partNo": part_no,
        "projectNo": project_no,
    }


def context(snapshot: Any | None) -> dict[str, Any]:
    if snapshot is None:
        return {}
    value = snapshot.state.get(PART_STATUS_CONTEXT_STATE_KEY)
    return value if isinstance(value, dict) else {}


def has_pending(snapshot: Any | None) -> bool:
    previous = context(snapshot)
    pending = previous.get("pendingQuery")
    return isinstance(pending, dict) and pending.get("type") == "part_status_query"


def extract_mold_no(content: str) -> str:
    match = PART_STATUS_MOLD_CODE_RE.search(content)
    return match.group(0) if match else ""


def extract_part_no(content: str) -> str:
    candidates = extract_part_candidates(content)
    return candidates[0] if len(candidates) == 1 else ""


def extract_part_candidates(content: str) -> list[str]:
    masked = mask_mold_no(content)
    candidates: list[str] = []
    for pattern, group_index in (
        (PART_STATUS_EXPLICIT_PART_RE, 1),
        (PART_STATUS_TRAILING_PART_RE, 1),
        (PART_STATUS_PART_CODE_RE, 0),
    ):
        for match in pattern.finditer(masked):
            candidate = match.group(group_index).strip()
            if is_part_candidate(candidate):
                normalized = normalize_part_candidate(candidate)
                if normalized and normalized not in candidates:
                    candidates.append(normalized)
    return candidates


def mask_mold_no(content: str) -> str:
    return PART_STATUS_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)


def extract_project_no(content: str) -> str:
    match = PART_STATUS_PROJECT_RE.search(content)
    return match.group(1).strip() if match else ""


def incomplete_code_parts(content: str, mold_no: str, part_no: str) -> list[str]:
    missing: list[str] = []
    if (mold_no and not is_complete_mold_no(mold_no)) or (
        not mold_no and extract_incomplete_mold_no(content)
    ):
        missing.append("模具号")
    if (part_no and not is_complete_part_no(part_no)) or (
        not part_no and extract_incomplete_part_no(content)
    ):
        missing.append("零件号")
    return missing


def is_complete_mold_no(value: str) -> bool:
    code = str(value or "").strip()
    return bool(COMPLETE_MOLD_CODE_RE.fullmatch(code))


def is_complete_part_no(value: str) -> bool:
    code = normalize_part_candidate(value)
    if not code:
        return False
    if PART_STATUS_MOLD_CODE_RE.fullmatch(code):
        return False
    if "-" in code or "_" in code:
        prefix, suffix = re.split(r"[-_]", code, maxsplit=1)
        return bool(prefix and re.search(r"\d", suffix or ""))
    return bool(len(code) >= 4 and re.search(r"[A-Z]", code.upper()) and re.search(r"\d", code))


def extract_incomplete_mold_no(content: str) -> str:
    masked = PART_STATUS_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)
    match = INCOMPLETE_MOLD_CODE_RE.search(masked)
    return match.group(0).strip() if match else ""


def extract_incomplete_part_no(content: str) -> str:
    masked = mask_mold_no(content)
    for match in INCOMPLETE_PART_CODE_RE.finditer(masked):
        candidate = normalize_part_candidate(match.group(0))
        upper = candidate.upper()
        if not candidate or upper in PART_STATUS_PART_CODE_EXCLUSIONS:
            continue
        if len(candidate) < 2:
            continue
        if is_complete_part_no(candidate):
            continue
        if re.fullmatch(r"[A-Z]{1,3}", upper) and not any(keyword in content for keyword in ("零件", "零件号", "part")):
            continue
        return candidate
    return ""


def is_part_candidate(value: str) -> bool:
    candidate = normalize_part_candidate(value)
    upper = candidate.upper()
    if not candidate or upper in PART_STATUS_PART_CODE_EXCLUSIONS:
        return False
    if PART_STATUS_MOLD_CODE_RE.fullmatch(candidate):
        return False
    if upper.startswith(("WO", "PO", "PR")):
        return False
    return bool(re.search(r"[A-Z]", upper) and re.search(r"\d", upper))


def normalize_part_candidate(value: str) -> str:
    return value.strip().strip("，,。；;：:()（）[]【】")
