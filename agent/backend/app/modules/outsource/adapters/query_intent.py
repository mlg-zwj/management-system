"""委外查询意图、追问上下文和 query 抽取适配。"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Callable, Sequence

OUTSOURCE_QUERY_ACTION_KEYWORDS = {
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "当前",
    "最近",
    "状态",
    "进度",
    "待处理",
    "待决策",
    "待发单",
    "匹配",
}

OUTSOURCE_QUERY_OBJECT_KEYWORDS = {
    "委外",
    "外协",
    "委外工单",
    "委外单",
    "委外批次",
    "委外项目",
    "加工方",
    "加工商",
    "候选加工商",
    "模号",
    "项目号",
}

OUTSOURCE_QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "委外主管",
    "委外",
    "外协",
    "工单",
    "批次",
    "项目",
    "加工方",
    "加工商",
    "候选",
    "匹配",
    "状态",
    "进度",
    "待处理",
    "待决策",
    "待发单",
    "当前",
    "最近",
    "我的",
)

OUTSOURCE_CONTEXT_INTENTS = {
    "list_projects",
    "list_pending_projects",
    "list_active_orders",
    "list_orders",
    "list_mold_outsource",
    "list_project_quotations",
    "followup_progress",
}


def fallback_has_outsource_query_intent(content: str) -> bool:
    normalized = content.lower()
    has_action = any(keyword.lower() in normalized for keyword in OUTSOURCE_QUERY_ACTION_KEYWORDS)
    has_object = any(keyword.lower() in normalized for keyword in OUTSOURCE_QUERY_OBJECT_KEYWORDS)
    return has_action and has_object


def extract_outsource_query(content: str) -> str:
    query = content.strip()
    for keyword in OUTSOURCE_QUERY_STOPWORDS:
        query = query.replace(keyword, " ")
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    query = " ".join(query.split())
    return query[:80]


def outsource_query_context_patch(
    question: str,
    result: dict[str, Any],
    *,
    updated_at: str | None = None,
) -> dict[str, Any]:
    intent = str(result.get("intent") or "")
    if intent not in OUTSOURCE_CONTEXT_INTENTS:
        return {}
    context = {
        "question": question.strip(),
        "intent": intent,
        "query": str(result.get("query") or "").strip(),
        "updatedAt": updated_at or datetime.now(timezone.utc).isoformat(),
    }
    orders = _list_dicts(result.get("orders"))
    projects = _list_dicts(result.get("projects"))
    if orders:
        context["orderNo"] = _first_non_empty(orders[0], "orderNo", "order_no")
    if projects:
        context["projectNo"] = _first_non_empty(projects[0], "projectNo", "project_no")
    return {"outsource_query_context": context}


def should_rerun_outsource_query(
    state: dict[str, Any],
    history: Sequence[dict[str, Any]],
    content: str,
    *,
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> bool:
    if not is_repeat_request(content):
        return False
    if isinstance(state.get("outsource_query_context"), dict):
        return True
    return last_user_outsource_query(
        history,
        is_repeat_request=is_repeat_request,
        classify_query=classify_query,
    ) is not None


def should_rerun_outsource_query_for_snapshot(
    snapshot: Any,
    content: str,
    *,
    history_reader: Callable[[Any], Sequence[dict[str, Any]]],
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> bool:
    state = snapshot.state if isinstance(getattr(snapshot, "state", None), dict) else {}
    return should_rerun_outsource_query(
        state,
        history_reader(snapshot),
        content,
        is_repeat_request=is_repeat_request,
        classify_query=classify_query,
    )


def resolve_outsource_repeat_question(
    state: dict[str, Any],
    history: Sequence[dict[str, Any]],
    content: str,
    *,
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> str:
    context = state.get("outsource_query_context")
    if isinstance(context, dict):
        saved_question = str(context.get("question") or "").strip()
        if saved_question and not is_repeat_request(saved_question):
            return saved_question
    last_question = last_user_outsource_query(
        history,
        is_repeat_request=is_repeat_request,
        classify_query=classify_query,
    )
    if last_question:
        return last_question
    return "查全部委外项目"


def resolve_outsource_repeat_question_for_snapshot(
    snapshot: Any,
    content: str,
    *,
    history_reader: Callable[[Any], Sequence[dict[str, Any]]],
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> str:
    state = snapshot.state if isinstance(getattr(snapshot, "state", None), dict) else {}
    return resolve_outsource_repeat_question(
        state,
        history_reader(snapshot),
        content,
        is_repeat_request=is_repeat_request,
        classify_query=classify_query,
    )


def last_user_outsource_query(
    history: Sequence[dict[str, Any]],
    *,
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> str | None:
    for message in reversed(history):
        if message.get("role") != "user":
            continue
        text = str(message.get("content") or "").strip()
        if not text or is_repeat_request(text):
            continue
        if classify_query(text) == "query":
            return text
    return None


def last_user_outsource_query_for_snapshot(
    snapshot: Any,
    *,
    history_reader: Callable[[Any], Sequence[dict[str, Any]]],
    is_repeat_request: Callable[[str], bool],
    classify_query: Callable[[str], str],
) -> str | None:
    return last_user_outsource_query(
        history_reader(snapshot),
        is_repeat_request=is_repeat_request,
        classify_query=classify_query,
    )


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
