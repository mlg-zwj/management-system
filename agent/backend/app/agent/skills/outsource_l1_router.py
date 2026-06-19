"""L1 intent router for outsource_manager resident sessions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Literal

from backend.app.modules.outsource.adapters.action_payloads import (
    DECISION_KEYWORDS,
    INQUIRY_KEYWORDS,
    ORDER_NO_RE,
    PROJECT_NO_RE,
    infer_outsource_actions,
    looks_like_outsource_write_action,
)
from backend.app.agent.skills.outsource_query import (
    _extract_mold_no,
    BATCH_CODE_RE,
    PROJECT_LIST_KEYWORDS,
    is_outsource_broad_list_request,
)

REPEAT_QUERY_KEYWORDS = (
    "再查",
    "重新查",
    "重查",
    "再查询",
    "再查一次",
    "全部展示",
    "展示全部",
    "全部列出",
    "列出来",
    "展开列表",
    "再看看",
    "显示全部",
    "全部显示",
)

OutsourceL1Category = Literal["query", "action", "exception", "followup", "chat"]

EXCEPTION_KEYWORDS = (
    "异常",
    "出问题了",
    "有问题",
    "不对",
    "错了",
    "退回",
    "返工",
    "质量异常",
    "不合格",
    "延期交货",
    "延误",
    "投诉",
    "拒收",
    "损坏",
    "少发",
    "漏做",
)

FOLLOWUP_KEYWORDS = (
    "催",
    "催一下",
    "催单",
    "跟进",
    "跟一下",
    "什么时候",
    "几点交",
    "进度怎么样",
    "进度如何",
    "到哪了",
    "多久了",
    "还没回",
    "还没报",
    "还没交",
    "交了吗",
    "完成了吗",
)

CHAT_KEYWORDS = (
    "你好",
    "您好",
    "谢谢",
    "多谢",
    "怎么用",
    "如何使用",
    "能做什么",
    "你可以做什么",
    "你可以",
    "介绍一下",
    "帮助",
    "在吗",
    "嗨",
    "hello",
    "hi",
)

QUERY_HINT_KEYWORDS = (
    "查",
    "看",
    "哪些",
    "有没有",
    "多少",
    "列表",
    "还没",
    "没有",
    "未",
    "草稿",
    "明细",
    "详情",
    "进度",
    "状态",
)

EXCEPTION_LIST_RE = re.compile(
    r"(?:异常|问题).*(?:有哪些|多少|几条|列表|记录|历史)"
    r"|(?:有哪些|查|看|列表|记录|历史).*(?:异常|问题)",
    re.I,
)

EXCEPTION_REPORT_RE = re.compile(
    r"(?:上报|登记|反馈|报告|提交).*(?:异常|问题)"
    r"|(?:异常|问题).*(?:上报|登记|反馈|报告)",
    re.I,
)


@dataclass(frozen=True, slots=True)
class OutsourceL1Route:
    category: OutsourceL1Category
    skill_name: str | None = None
    query: str | None = None
    payload: dict | None = None
    source: str = "outsource_l1"


def is_outsource_query_repeat_request(question: str) -> bool:
    """Short follow-ups like「再查一次」「全部展示」that should reuse the last outsource query."""

    normalized = question.strip()
    if not normalized:
        return False
    return any(keyword in normalized for keyword in REPEAT_QUERY_KEYWORDS)


def classify_outsource_l1(question: str) -> OutsourceL1Category:
    """Classify a user turn into outsource L1 categories."""

    normalized = question.strip()
    if not normalized:
        return "chat"

    lower = normalized.lower()
    if _looks_like_exception(normalized):
        return "exception"
    if _looks_like_action(normalized):
        return "action"
    if _looks_like_followup(normalized):
        return "followup"
    if _looks_like_query(normalized, lower):
        return "query"
    if _looks_like_chat(normalized, lower):
        return "chat"
    if "委外" in lower:
        return "query"
    return "chat"


def route_outsource_manager_message(
    question: str,
    *,
    extract_query: Callable[[], str],
    extract_project_no: Callable[[], str | None],
) -> OutsourceL1Route:
    """Map outsource_manager input to L1 category and downstream skill routing."""

    category = classify_outsource_l1(question)
    if category == "action":
        actions = infer_outsource_actions(question)
        project_no = extract_project_no()
        payload = {"projectNo": project_no} if project_no else None
        if len(actions) == 1:
            return OutsourceL1Route(
                category=category,
                skill_name=f"outsource_action.{actions[0]}",
                payload=payload,
                source="outsource_l1.action",
            )
        if actions:
            return OutsourceL1Route(
                category=category,
                skill_name="outsource_action.sequence",
                payload={"actions": actions, **(payload or {})},
                source="outsource_l1.action",
            )
        return OutsourceL1Route(category=category, source="outsource_l1.action")

    if category in {"query", "followup"}:
        if category == "followup":
            return OutsourceL1Route(
                category=category,
                skill_name="outsource_followup",
                query=extract_query(),
                source=f"outsource_l1.{category}",
            )
        return OutsourceL1Route(
            category=category,
            skill_name="outsource_query",
            query=extract_query(),
            source=f"outsource_l1.{category}",
        )

    if category == "exception":
        return OutsourceL1Route(
            category=category,
            skill_name="outsource_exception",
            query=extract_query(),
            source="outsource_l1.exception",
        )

    return OutsourceL1Route(category=category, source=f"outsource_l1.{category}")


def outsource_l1_exception_message(question: str) -> str:
    project_no = _extract_project_no(question)
    if project_no:
        return (
            f"已识别为委外异常类问题（项目 {project_no}）。"
            "当前版本可先查进度或工单状态，例如："
            f"「{project_no} 进度怎么样」或「查 {project_no} 委外工单」。"
            "完整异常登记与处置流程将在后续版本开放，也可到 ERP「委外管理」处理。"
        )
    return (
        "已识别为委外异常类问题。请补充项目号（如 E26-0001）或模具号（如 M250238），"
        "我可以先帮你查进度/状态；完整异常处置流程将在后续版本开放。"
    )


def _looks_like_action(text: str) -> bool:
    if _looks_like_supplier_lookup_query(text):
        return False
    if looks_like_outsource_write_action(text):
        return True
    if not PROJECT_NO_RE.search(text) and not ORDER_NO_RE.search(text) and not _extract_mold_no(text):
        return False
    return any(keyword in text for keyword in (*DECISION_KEYWORDS, *INQUIRY_KEYWORDS))


def _looks_like_exception(text: str) -> bool:
    if EXCEPTION_LIST_RE.search(text) or EXCEPTION_REPORT_RE.search(text):
        return True
    if not any(keyword in text for keyword in EXCEPTION_KEYWORDS):
        return False
    # 「查进度/看工单」等普通查询含「查/看/哪些」但无异常语义，不走 exception
    if any(keyword in text for keyword in ("查", "看", "哪些", "列表")):
        return False
    return True


def _looks_like_exception_list_query(text: str) -> bool:
    return bool(EXCEPTION_LIST_RE.search(text))


def _looks_like_followup(text: str) -> bool:
    if PROJECT_NO_RE.search(text) and any(hint in text for hint in ("进度", "状态", "哪一步", "到哪", "环节", "阶段")):
        return True
    if re.search(r"查看进度|查进度|项目进度", text):
        return True
    if any(keyword in text for keyword in FOLLOWUP_KEYWORDS):
        return True
    return bool(re.search(r"(进度|状态).*(怎么样|如何|哪)", text))


def _looks_like_query(text: str, lower: str) -> bool:
    if _looks_like_exception_list_query(text):
        return False
    if _looks_like_supplier_lookup_query(text):
        return True
    if is_outsource_query_repeat_request(text):
        return True
    if any(keyword in text for keyword in PROJECT_LIST_KEYWORDS):
        return True
    if _extract_mold_no(text):
        return True
    if is_outsource_broad_list_request(text):
        return True
    if BATCH_CODE_RE.search(text) or PROJECT_NO_RE.search(text):
        if any(keyword in lower for keyword in QUERY_HINT_KEYWORDS):
            return True
    if _extract_mold_no(text):
        return True
    if "委外" in lower and any(keyword in lower for keyword in QUERY_HINT_KEYWORDS):
        return True
    return False


def _looks_like_supplier_lookup_query(text: str) -> bool:
    if any(keyword in text for keyword in INQUIRY_KEYWORDS):
        return False
    has_lookup = any(keyword in text for keyword in ("有哪些", "哪些", "查看", "查询", "列表", "多少", "几个"))
    has_supplier = any(keyword in text for keyword in ("加工商", "加工方", "供应商"))
    return has_lookup and has_supplier


def _looks_like_chat(text: str, lower: str) -> bool:
    if any(keyword in lower for keyword in CHAT_KEYWORDS):
        return True
    if text.endswith("是什么") or text.endswith("什么意思") or text.endswith("是啥"):
        return True
    if len(text) <= 12 and not any(token in lower for token in ("委外", "工单", "批次", "e26", "ww", "m2")):
        return any(keyword in lower for keyword in CHAT_KEYWORDS)
    return False


def _extract_project_no(text: str) -> str | None:
    match = PROJECT_NO_RE.search(text)
    return match.group(0).upper() if match else None


def _extract_mold_no(text: str) -> str | None:
    from backend.app.agent.skills.outsource_query import _extract_mold_no

    return _extract_mold_no(text)
