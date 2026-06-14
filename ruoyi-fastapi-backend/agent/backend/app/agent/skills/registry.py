"""Skill registry used by the LLM tool router."""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.app.agent.role_profiles import (
    filtered_skill_tools,
    role_profile_for_key,
    role_profile_payload,
)

SKILLS_DIR = Path(__file__).resolve().parent

BASE_SKILL_ROUTER_SYSTEM_PROMPT = (
    "你是管理系统 AI 对话的 skill 调度器。"
    "你只能判断是否需要调用提供的工具，不要闲聊。"
    "严格根据下面的 skill 说明文档决定是否生成 tool call。"
    "当说明文档要求不调用时，不要调用任何工具。"
)

PROCUREMENT_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "procurement_query",
        "description": (
            "只读查询当前 ERP 登录用户可见的采购订单、订单明细、"
            "供应商待交付订单和物料发货状态。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "兼容字段：具体订单号、供应商、项目或模号；没有明确条件时传空字符串。"
                    ),
                },
                "intent": {
                    "type": "string",
                    "enum": ["list_orders", "order_detail", "list_dispatches", "dispatch_detail"],
                    "description": (
                        "采购查询意图。泛查当前用户订单用 list_orders，查订单明细用 order_detail，"
                        "查供应商询价/接单任务用 list_dispatches，查单个协同任务用 dispatch_detail。"
                    ),
                },
                "filters": {
                    "type": "object",
                    "description": "结构化查询条件；泛查询必须传空对象。",
                    "properties": {
                        "orderNo": {"type": "string", "description": "采购订单号，例如 PO20260606002。"},
                        "sourceNo": {"type": "string", "description": "采购申请号、模号或来源单号。"},
                        "keyword": {"type": "string", "description": "供应商名称、项目号、模号等明确关键词。"},
                        "statusText": {"type": "string", "description": "状态文字，例如待报价、已接单、未完成。"},
                    },
                    "additionalProperties": False,
                },
            },
            "required": ["query"],
        },
    },
}

OUTSOURCE_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "outsource_query",
        "description": (
            "只读查询当前 ERP 登录用户可见的委外工单、委外批次、委外项目及加工商匹配结果。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "具体委外单号、批次号、模具号、项目号或加工商名称；"
                        "泛查委外工单/批次时传空字符串。"
                    ),
                },
            },
            "required": ["query"],
        },
    },
}

OUTSOURCE_ACTION_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "outsource_action",
        "description": (
            "执行委外项目决策、批量询价、定标下单、原料发料、成品收货确认等写操作。"
            "必须带项目号（如 E26-0001）和明确动作意图；下单/定标场景需要加工商名称。"
            "不需要工单号——工单号是定标后才生成的产物。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "skillName": {
                    "type": "string",
                    "enum": [
                        "submit_decision",
                        "batch_inquiry",
                        "award_order",
                        "material_ship",
                        "product_receipt",
                    ],
                    "description": "委外写动作名称。",
                },
                "payload": {
                    "type": "object",
                    "description": "业务参数，例如 projectNo、orderNo、supplierName、supplierIds。",
                },
            },
            "required": ["skillName", "payload"],
        },
    },
}

OUTSOURCE_FOLLOWUP_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "outsource_followup",
        "description": "查询委外工单进度，并在用户明确要求时向加工方发送催办提醒。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "项目号、工单号或模具号；泛查进度时可传空字符串。",
                },
            },
            "required": ["query"],
        },
    },
}

OUTSOURCE_EXCEPTION_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "outsource_exception",
        "description": "查询委外异常记录，或在用户明确要求时上报委外异常。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "项目号、工单号或模具号；泛查异常记录时可传空字符串。",
                },
            },
            "required": ["query"],
        },
    },
}

PROCUREMENT_ACTION_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "procurement_action",
        "description": (
            "执行采购协同写操作。只在用户明确要求发布询价、提交报价结果、"
            "发起正式接单、提交供应商回复、提交异常或处理跟单状态时调用；"
            "所有写操作必须由 ERP token 鉴权。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "skillName": {
                    "type": "string",
                    "enum": [
                        "dispatch_quote",
                        "submit_quote_results",
                        "award_supplier_acceptance",
                        "supplier_reply",
                        "supplier_exception",
                        "followup_status",
                    ],
                    "description": "要执行的采购 action skill。",
                },
                "payload": {
                    "type": "object",
                    "description": (
                        "ERP 业务参数，例如 requestKey、dispatchId、orderId、"
                        "supplierId、reply、exception、taskId 等。"
                    ),
                },
            },
            "required": ["skillName", "payload"],
        },
    },
}

WAREHOUSE_MOLD_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "warehouse_mold_query",
        "description": "查询指定业务仓库中存在的全部模具号。只读，必须使用 ERP 当前登录 token。",
        "parameters": {
            "type": "object",
            "properties": {
                "warehouseName": {
                    "type": "string",
                    "enum": ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"],
                    "description": "用户指定的仓库名称。",
                }
            },
            "required": ["warehouseName"],
        },
    },
}

WAREHOUSE_PART_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "warehouse_part_query",
        "description": (
            "查询指定仓库、指定模具号下的全部零件信息。闲置库查询不要求模具号，"
            "直接返回闲置库全部零件。只读，必须使用 ERP 当前登录 token。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "warehouseName": {
                    "type": "string",
                    "enum": ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"],
                    "description": "用户指定的仓库名称。",
                },
                "moldNo": {
                    "type": "string",
                    "description": "模具号；闲置库可以传空字符串。",
                },
            },
            "required": ["warehouseName", "moldNo"],
        },
    },
}

SCHEDULING_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "scheduling_query",
        "description": (
            "查询排产系统中的待排产工单、订单零件、工序工时、机台排程，并可生成或读取低风险预排产方案。"
            "仅用于排产人员 activeRole，不执行正式排产、委外下达或甘特写入。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户排产查询原文或关键词；没有明确条件时传空字符串。",
                },
                "intent": {
                    "type": "string",
                    "enum": [
                        "list_orders",
                        "order_parts",
                        "part_operations",
                        "preplan_preview",
                        "preplan_result",
                        "machine_schedule",
                        "machine_status",
                        "risk_summary",
                        "exception_list",
                        "urgent_impact",
                        "project_progress",
                        "outsource_suggestions",
                        "outsource_suppliers",
                        "route_adjustment_preview",
                    ],
                    "description": (
                        "排产查询意图。泛查待排产工单用 list_orders；查工单零件用 order_parts；"
                        "查工序/工时/工艺路线用 part_operations；查设备/机台排程用 machine_schedule；"
                        "查设备当前状态和当前任务用 machine_status；查运营风险、延期和负载用 risk_summary；"
                        "查异常用 exception_list；评估紧急插单影响用 urgent_impact；查项目/模具进度用 project_progress；"
                        "生成预排产方案用 preplan_preview；读取预排产结果用 preplan_result；"
                        "查看预排产委外建议用 outsource_suggestions；查询委外候选供应商用 outsource_suppliers；"
                        "工艺调整影响预览用 route_adjustment_preview。"
                    ),
                },
                "filters": {
                    "type": "object",
                    "description": "结构化查询条件；泛查时传空对象。",
                    "properties": {
                        "order": {"type": "string", "description": "工单号，例如 WO202606110001。"},
                        "part": {"type": "string", "description": "零件号或排产系统零件 name。"},
                        "preplanSessionId": {"type": "string", "description": "预排产会话 ID。"},
                        "machine": {"type": "string", "description": "设备、机台或资源名称。"},
                        "operation": {"type": "string", "description": "工序名称，用于查询委外候选供应商。"},
                        "targetResource": {"type": "string", "description": "工艺调整目标设备/资源。"},
                        "project": {"type": "string", "description": "项目号。"},
                        "date": {"type": "string", "description": "查询日期，YYYY-MM-DD。"},
                        "dateFrom": {"type": "string", "description": "查询开始日期，YYYY-MM-DD。"},
                        "dateTo": {"type": "string", "description": "查询结束日期，YYYY-MM-DD。"},
                        "level": {"type": "string", "description": "异常等级或风险等级。"},
                        "reason": {"type": "string", "description": "影响分析或确认动作的业务原因。"},
                        "keyword": {"type": "string", "description": "项目号、模具号、钢料或其他关键词。"},
                        "status": {"type": "string", "description": "排产状态，例如 pending、scheduled。"},
                    },
                    "additionalProperties": False,
                },
            },
            "required": ["query"],
        },
    },
}

SCHEDULING_ACTION_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "scheduling_action",
        "description": (
            "Execute confirmed high-risk scheduling writes. Only production_planner may use it. "
            "Every request must include confirmed=true, business scope, and idempotencyKey."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "formal_schedule_part",
                        "formal_schedule_batch",
                        "outsource_operation",
                        "apply_route_adjustment",
                        "move_gantt_item",
                        "create_exception",
                        "schedule_urgent_order",
                    ],
                    "description": "Scheduling write action to execute after user confirmation.",
                },
                "payload": {
                    "type": "object",
                    "description": (
                        "Scheduling API payload. Must include confirmed=true, idempotencyKey, "
                        "and business scope such as order, part, action/operation and preplanSessionId/reference."
                    ),
                },
            },
            "required": ["action", "payload"],
        },
    },
}

SKILL_DOC_PATHS = (
    SKILLS_DIR / "procurement_query.md",
    SKILLS_DIR / "outsource_query.md",
    SKILLS_DIR / "outsource_action.md",
    SKILLS_DIR / "outsource_followup.md",
    SKILLS_DIR / "outsource_exception.md",
    SKILLS_DIR / "procurement_action.md",
    SKILLS_DIR / "warehouse_query.md",
    SKILLS_DIR / "scheduling_query.md",
    SKILLS_DIR / "scheduling_action.md",
)
SKILL_DOC_PATH_BY_SKILL = {
    "procurement_query": SKILLS_DIR / "procurement_query.md",
    "outsource_query": SKILLS_DIR / "outsource_query.md",
    "outsource_action": SKILLS_DIR / "outsource_action.md",
    "outsource_followup": SKILLS_DIR / "outsource_followup.md",
    "outsource_exception": SKILLS_DIR / "outsource_exception.md",
    "procurement_action": SKILLS_DIR / "procurement_action.md",
    "warehouse_mold_query": SKILLS_DIR / "warehouse_query.md",
    "warehouse_part_query": SKILLS_DIR / "warehouse_query.md",
    "scheduling_query": SKILLS_DIR / "scheduling_query.md",
    "scheduling_action": SKILLS_DIR / "scheduling_action.md",
}
SKILL_TOOLS = (
    PROCUREMENT_QUERY_TOOL,
    OUTSOURCE_QUERY_TOOL,
    OUTSOURCE_ACTION_TOOL,
    OUTSOURCE_FOLLOWUP_TOOL,
    OUTSOURCE_EXCEPTION_TOOL,
    PROCUREMENT_ACTION_TOOL,
    WAREHOUSE_MOLD_QUERY_TOOL,
    WAREHOUSE_PART_QUERY_TOOL,
    SCHEDULING_QUERY_TOOL,
    SCHEDULING_ACTION_TOOL,
)


@lru_cache(maxsize=1)
def _base_skill_router_system_prompt() -> str:
    docs = "\n\n".join(doc for doc in (_read_skill_doc(path) for path in SKILL_DOC_PATHS) if doc)
    if not docs:
        return BASE_SKILL_ROUTER_SYSTEM_PROMPT
    return f"{BASE_SKILL_ROUTER_SYSTEM_PROMPT}\n\n可用 skills 说明文档：\n\n{docs}"


def _skill_router_system_prompt_for_profile(profile: Any) -> str:
    paths: list[Path] = []
    seen: set[Path] = set()
    allowed_skills = getattr(profile, "allowed_skills", frozenset())
    for skill_name in sorted(str(item) for item in allowed_skills):
        base_name = "procurement_action" if skill_name.startswith("procurement_action.") else skill_name
        base_name = "outsource_action" if skill_name.startswith("outsource_action.") else base_name
        base_name = "scheduling_action" if skill_name.startswith("scheduling_action.") else base_name
        path = SKILL_DOC_PATH_BY_SKILL.get(base_name)
        if path is None or path in seen:
            continue
        seen.add(path)
        paths.append(path)
    docs = "\n\n".join(doc for doc in (_read_skill_doc(path) for path in paths) if doc)
    if not docs:
        return BASE_SKILL_ROUTER_SYSTEM_PROMPT
    return f"{BASE_SKILL_ROUTER_SYSTEM_PROMPT}\n\n当前角色可用 skills 说明文档：\n\n{docs}"


def build_skill_router_system_prompt(active_role_key: str | None = None) -> str:
    profile = role_profile_for_key(active_role_key)
    prompt = (
        _skill_router_system_prompt_for_profile(profile)
        if profile is not None
        else _base_skill_router_system_prompt()
    )
    payload = role_profile_payload(profile)
    if payload is None:
        return prompt
    return (
        f"{prompt}\n\n"
        f"当前 activeRole：{payload['key']}（{payload['label']}）。\n"
        f"本轮只能在当前 activeRole 的 allowedSkills 内选择工具："
        f"{', '.join(payload['allowedSkills']) or '无'}。\n"
        "如果用户请求跨角色能力，不要选择工具。"
    )


def available_skill_tools(active_role_key: str | None = None) -> list[dict[str, Any]]:
    profile = role_profile_for_key(active_role_key)
    return filtered_skill_tools([deepcopy(tool) for tool in SKILL_TOOLS], profile)


def _read_skill_doc(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
