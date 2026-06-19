"""排产查询意图判断。"""

from __future__ import annotations

import re
from re import Pattern

SCHEDULING_WRITE_KEYWORDS = (
    "正式排产",
    "批量排产",
    "下达",
    "落库",
    "formal schedule",
)

SCHEDULING_TEXT_CONFIRM_KEYWORDS = (
    "确认",
    "确定",
    "同意",
    "执行",
    "提交",
    "confirm",
    "approved",
)

SCHEDULING_ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:WO[A-Za-z0-9_.-]{4,}|\d{4,}-[A-Za-z]\d+)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_PREPLAN_SESSION_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PP[A-Za-z0-9_.-]{4,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_FULL_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+-[A-Za-z0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_PART_TOKEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+){0,4}$")

SCHEDULING_QUERY_KEYWORDS = (
    "排产",
    "预排产",
    "待排产",
    "正式排产",
    "排程",
    "工序",
    "工时",
    "机台",
    "设备",
    "甘特",
    "风险",
    "延期",
    "负载",
    "异常",
    "插单",
    "急单",
    "项目进度",
    "模具进度",
    "工艺调整",
    "路线调整",
    "委外建议",
    "委外供应商",
    "产能",
    "生产计划",
    "APS",
    "schedule",
    "scheduling",
)

PRODUCTION_PLANNER_SMALLTALK = {
    "hi",
    "hello",
    "你好",
    "您好",
    "谢谢",
    "好的",
    "收到",
    "测试",
}


def fallback_has_scheduling_query_intent(
    content: str,
    *,
    has_procurement_query_intent: bool,
    scheduling_order_code_re: Pattern[str] = SCHEDULING_ORDER_CODE_RE,
    scheduling_full_part_code_re: Pattern[str] = SCHEDULING_FULL_PART_CODE_RE,
) -> bool:
    if has_procurement_query_intent:
        return False
    normalized = content.lower()
    if any(keyword.lower() in normalized for keyword in SCHEDULING_QUERY_KEYWORDS):
        return True
    if scheduling_order_code_re.search(content) or scheduling_full_part_code_re.search(content):
        return True
    if any(keyword in normalized for keyword in ("零件", "物料", "钢料", "工单", "清单")):
        return True
    return False


def production_planner_should_query_scheduling(content: str) -> bool:
    normalized = content.strip().lower()
    if not normalized:
        return False
    if normalized in PRODUCTION_PLANNER_SMALLTALK:
        return False
    if production_planner_should_write_scheduling(content):
        return False
    return any(marker.lower() in normalized for marker in SCHEDULING_QUERY_KEYWORDS)


def production_planner_should_continue_scheduling(
    content: str,
    *,
    context: dict[str, object] | None,
) -> bool:
    context = context if isinstance(context, dict) else {}
    return (
        str(context.get("pendingIntent") or "") == "part_operations"
        and bool(context.get("lastMold"))
        and bool(extract_scheduling_part_no(content, context=context))
    )


def scheduling_filters_from_text(
    content: str,
    *,
    context: dict[str, object] | None = None,
) -> dict[str, object]:
    filters: dict[str, object] = {}
    order_match = SCHEDULING_ORDER_CODE_RE.search(content)
    if order_match:
        filters["order"] = order_match.group(0).upper()
    preplan_match = SCHEDULING_PREPLAN_SESSION_RE.search(content)
    if preplan_match:
        filters["preplanSessionId"] = preplan_match.group(0).upper()

    full_part_match = SCHEDULING_FULL_PART_CODE_RE.search(content)
    if full_part_match:
        full_part = full_part_match.group(1).upper()
        filters["part"] = full_part
        mold_match = SCHEDULING_MOLD_CODE_RE.search(full_part)
        if mold_match:
            filters["mold"] = mold_match.group(1).upper()
        return filters

    mold_match = SCHEDULING_MOLD_CODE_RE.search(content)
    mold = mold_match.group(1).upper() if mold_match else ""
    part = extract_scheduling_part_no(content, context=context)
    if not mold and part and context:
        mold = str(context.get("lastMold") or "").strip().upper()
    if mold:
        filters["mold"] = mold
    if part:
        filters["part"] = scheduling_part_item(mold, part)
    return filters


def extract_scheduling_part_no(
    content: str,
    *,
    context: dict[str, object] | None = None,
) -> str:
    full_part_match = SCHEDULING_FULL_PART_CODE_RE.search(content)
    if full_part_match:
        return full_part_match.group(1).upper()

    for label in ("零件号", "零件", "钢料号", "钢料", "part"):
        match = re.search(
            rf"{label}\s*[:：=是为]?\s*([A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+){{0,4}})",
            content,
            re.I,
        )
        if match:
            return match.group(1).upper()

    if context and str(context.get("pendingIntent") or "") == "part_operations":
        token = content.strip().upper()
        if (
            SCHEDULING_PART_TOKEN_RE.fullmatch(token)
            and not SCHEDULING_ORDER_CODE_RE.fullmatch(token)
            and not SCHEDULING_MOLD_CODE_RE.fullmatch(token)
        ):
            return token
    return ""


def scheduling_part_item(mold: str, part: str) -> str:
    normalized_part = str(part or "").strip().upper()
    normalized_mold = str(mold or "").strip().upper()
    if not normalized_part:
        return ""
    if normalized_mold and not normalized_part.startswith(f"{normalized_mold}-"):
        return f"{normalized_mold}-{normalized_part}"
    return normalized_part


def production_planner_should_write_scheduling(content: str) -> bool:
    normalized = content.strip().lower()
    if not normalized:
        return False
    if scheduling_text_mentions_exception_action(content):
        return True
    if re.search(r"(正式|APS|批量).{0,8}排[产程]|排[产程].{0,8}(正式|APS|批量)", content, re.I):
        return True
    if re.search(r"(重排|重新排产|取消排产|退回排产|落库)", content, re.I):
        return True
    if re.search(
        r"(下达|确认|执行|提交|接受|选择|同意).{0,8}(委外|外协|outsource)"
        r"|"
        r"(委外|外协|outsource).{0,8}(下达|确认|执行|提交|接受|选择|同意)",
        content,
        re.I,
    ):
        return True
    return any(keyword.lower() in normalized for keyword in SCHEDULING_WRITE_KEYWORDS)


def is_scheduling_text_confirmation(content: str) -> bool:
    normalized = content.strip().lower()
    if not normalized:
        return False
    return any(keyword.lower() in normalized for keyword in SCHEDULING_TEXT_CONFIRM_KEYWORDS)


def scheduling_text_mentions_outsource(content: str) -> bool:
    normalized = content.lower()
    return any(keyword in normalized for keyword in ("委外", "外协", "outsource"))


def scheduling_text_mentions_exception_action(content: str) -> bool:
    normalized = content.strip().lower()
    if not normalized:
        return False
    if any(keyword in normalized for keyword in ("查看", "查询", "列表", "详情", "有哪些", "多少", "list", "query")):
        return False
    return any(
        keyword in normalized
        for keyword in (
            "异常处理",
            "处理异常",
            "异常上报",
            "上报异常",
            "报异常",
            "登记异常",
            "提交异常",
            "新增异常",
            "create exception",
            "report exception",
        )
    )


def looks_like_scheduling_preplan_request(
    content: str,
    *,
    scheduling_order_code_re: Pattern[str] = SCHEDULING_ORDER_CODE_RE,
) -> bool:
    if any(keyword in content for keyword in ("正式排产", "批量排产", "重排", "退回", "取消排产")):
        return False
    if any(
        keyword in content
        for keyword in (
            "待排产",
            "已排产",
            "排产工单",
            "排产列表",
            "查询排产",
            "查看排产",
            "排产状态",
        )
    ):
        return False
    if any(keyword in content for keyword in ("进行排产", "开始排产", "安排排产", "做排产", "排一下", "排产一下")):
        return True
    return bool(
        scheduling_order_code_re.search(content)
        and "排产" in content
        and any(keyword in content for keyword in ("给", "帮", "这个工单", "该工单", "此工单", "这个订单", "该订单"))
    )


def infer_scheduling_query_intent(
    content: str,
    *,
    scheduling_order_code_re: Pattern[str] = SCHEDULING_ORDER_CODE_RE,
) -> str:
    normalized = content.lower()
    if any(keyword in content for keyword in ("风险", "延期", "负载最高", "运营情况", "优先处理")):
        return "risk_summary"
    if any(keyword in content for keyword in ("插单影响", "评估插单", "插单后", "紧急插单影响")):
        return "urgent_impact"
    if any(keyword in content for keyword in ("生产异常", "异常列表", "异常详情", "当前有哪些异常")):
        return "exception_list"
    if any(keyword in content for keyword in ("项目进度", "模具进度", "卡在哪里", "没加工完", "进度怎么样")):
        return "project_progress"
    if any(keyword in content for keyword in ("现在在加工", "当前任务", "设备状态", "空闲", "故障", "停机")):
        return "machine_status"
    if any(keyword in content for keyword in ("工艺调整预览", "预览工艺调整", "工艺调整", "路线调整预览", "路线调整")):
        return "route_adjustment_preview"
    if "route adjustment" in normalized:
        return "route_adjustment_preview"
    if any(keyword in content for keyword in ("候选供应商", "可选供应商", "委外供应商", "供应商候选")):
        return "outsource_suppliers"
    if any(keyword in content for keyword in ("委外建议", "建议委外", "哪些工序建议委外", "委外判断")):
        return "outsource_suggestions"
    if any(keyword in content for keyword in ("预排产结果", "预排产会话", "刚才预排产", "预排结果", "预案结果", "查看预案")):
        return "preplan_result"
    if "preplan result" in normalized:
        return "preplan_result"
    if any(keyword in content for keyword in ("预排产", "预排", "排产方案", "预案", "试排")) or "preplan" in normalized:
        return "preplan_preview"
    if looks_like_scheduling_preplan_request(
        content,
        scheduling_order_code_re=scheduling_order_code_re,
    ):
        return "preplan_preview"
    if any(keyword in content for keyword in ("机台", "设备", "资源", "甘特", "排程")) or "machine" in normalized:
        return "machine_schedule"
    if any(keyword in content for keyword in ("工序", "工时", "工艺")):
        return "part_operations"
    if any(keyword in content for keyword in ("零件", "钢料", "物料", "清单")):
        return "order_parts"
    return "list_orders"
