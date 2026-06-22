"""Skill registry used by the LLM tool router."""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.app.agent.role_profiles import (
    ALWAYS_AVAILABLE_QUERY_SKILLS,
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
            "供应商待交付订单、物料发货状态，以及 Agent 采购流程追踪。"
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

WAREHOUSE_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "warehouse_query",
        "description": (
            "\u53ea\u8bfb\u67e5\u8be2 ERP \u4ed3\u5e93\u5e93\u5b58\u3002\u7528 intent \u7edf\u4e00\u8868\u8fbe\uff1a\u67e5\u4ed3\u5e93\u5217\u8868\u3001\u67e5\u67d0\u4ed3\u5e93\u6a21\u5177\u53f7\u3001"
            "\u67e5\u67d0\u4ed3\u5e93\u67d0\u6a21\u5177\u96f6\u4ef6\u660e\u7ec6\uff0c\u6216\u6309\u6a21\u5177\u53f7\u53cd\u67e5\u5b58\u5728\u7684\u4ed3\u5e93\u3002"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["list_warehouses", "list_molds", "list_parts", "find_mold_warehouses"],
                    "description": "\u67e5\u8be2\u610f\u56fe\u3002",
                },
                "warehouseName": {
                    "type": "string",
                    "enum": ["\u7269\u6599\u5e93", "\u534a\u6210\u54c1\u5e93", "\u6210\u54c1\u5e93", "\u95f2\u7f6e\u5e93", "\u8f66\u95f4\u4e34\u65f6\u5e93"],
                    "description": "\u7528\u6237\u6307\u5b9a\u7684\u4ed3\u5e93\u540d\u79f0\uff1blist_warehouses \u548c find_mold_warehouses \u53ef\u4f20\u7a7a\u3002",
                },
                "moldNo": {
                    "type": "string",
                    "description": "\u6a21\u5177\u53f7\u3002list_parts \u4e00\u822c\u9700\u8981\uff1b\u95f2\u7f6e\u5e93\u53ef\u4e3a\u7a7a\u3002",
                },
                "question": {
                    "type": "string",
                    "description": "\u7528\u6237\u539f\u59cb\u95ee\u9898\uff0c\u53ef\u4f20\u7a7a\u3002",
                },
            },
            "required": ["intent"],
        },
    },
}

ACCOUNT_PERMISSION_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "account_permission_query",
        "description": (
            "\u8bfb\u53d6\u5f53\u524d ERP \u767b\u5f55\u8d26\u53f7\u7684\u89d2\u8272\u3001\u83dc\u5355\u548c\u6743\u9650\uff0c\u7528\u4e8e\u8bca\u65ad\u529f\u80fd\u4e3a\u4ec0\u4e48\u53ef\u7528\u6216\u4e0d\u53ef\u7528\u3002"
            "\u9700\u8981\u4fee\u6539 ERP \u6743\u9650\u65f6\uff0c\u53ea\u751f\u6210\u5f85\u786e\u8ba4\u7684\u89d2\u8272/\u83dc\u5355\u53d8\u66f4\u9884\u89c8\uff0c\u4e0d\u76f4\u63a5\u5199\u5165\u3002"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["diagnose", "assign_user_roles", "update_role_menus"],
                    "description": "diagnose \u53ea\u8bca\u65ad\uff1b\u53e6\u5916\u4e24\u79cd\u53ea\u751f\u6210\u786e\u8ba4\u5361\u7247\u3002",
                },
                "targetUserId": {
                    "type": "integer",
                    "description": "\u8981\u8c03\u6574\u89d2\u8272\u7684 ERP \u7528\u6237 ID\u3002",
                },
                "roleIds": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "\u786e\u8ba4\u540e\u5e94\u4fdd\u6301\u7684\u5b8c\u6574\u89d2\u8272 ID \u5217\u8868\u3002",
                },
                "roleId": {
                    "type": "integer",
                    "description": "\u8981\u8c03\u6574\u83dc\u5355\u6743\u9650\u7684\u89d2\u8272 ID\u3002",
                },
                "menuIds": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "\u786e\u8ba4\u540e\u5e94\u4fdd\u6301\u7684\u5b8c\u6574\u83dc\u5355 ID \u5217\u8868\u3002",
                },
                "question": {
                    "type": "string",
                    "description": "\u7528\u6237\u539f\u59cb\u95ee\u9898\uff0c\u7528\u4e8e\u8bca\u65ad\u6587\u6848\u3002",
                },
            },
            "required": ["intent"],
        },
    },
}

PART_STATUS_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "part_status_query",
        "description": (
            "只读查询 ERP 零件状态页面。用于用户询问某个模具号、零件号对应零件的当前状态、"
            "进度、是否入库、是否发货、是否待开工等。必须同时提供模具号和零件号。"
            "例如“M250238-P4 U2-13零件状态”中 moldNo 是 M250238-P4，partNo 是 U2-13。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "moldNo": {
                    "type": "string",
                    "description": "模具号，例如 M250238-P4。",
                },
                "partNo": {
                    "type": "string",
                    "description": "零件号，例如 UB-08、U2-13、A1-02。",
                },
                "projectNo": {
                    "type": "string",
                    "description": "项目号，可选；用户未提供时传空字符串。",
                },
            },
            "required": ["moldNo", "partNo"],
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
    SKILLS_DIR / "part_status_query.md",
    SKILLS_DIR / "account_permission_query.md",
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
    "warehouse_query": SKILLS_DIR / "warehouse_query.md",
    "part_status_query": SKILLS_DIR / "part_status_query.md",
    "account_permission_query": SKILLS_DIR / "account_permission_query.md",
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
    WAREHOUSE_QUERY_TOOL,
    PART_STATUS_QUERY_TOOL,
    ACCOUNT_PERMISSION_QUERY_TOOL,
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
    allowed_skills = getattr(profile, "allowed_skills", frozenset()) | ALWAYS_AVAILABLE_QUERY_SKILLS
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
