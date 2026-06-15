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
    "你是采购对话系统的 skill 调度器。"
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
            "只读查询当前 ERP 登录用户可见的委外项目、委外工单、委外批次和加工商匹配结果。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "兼容字段：具体委外单号、批次号、项目号、模号或加工商名称。",
                },
                "intent": {
                    "type": "string",
                    "enum": [
                        "list_orders",
                        "order_detail",
                        "list_batches",
                        "batch_detail",
                        "list_pending_projects",
                        "list_match_suppliers",
                        "list_mold_outsource",
                    ],
                    "description": "委外查询意图。泛查工单用 list_orders，查加工商匹配用 list_match_suppliers。",
                },
                "filters": {
                    "type": "object",
                    "description": "结构化查询条件；泛查询必须传空对象。",
                    "properties": {
                        "orderNo": {"type": "string", "description": "委外单号。"},
                        "batchNo": {"type": "string", "description": "委外批次号。"},
                        "projectNo": {"type": "string", "description": "委外项目号，例如 E26-0001。"},
                        "moldNo": {"type": "string", "description": "模具号。"},
                        "keyword": {"type": "string", "description": "加工商、零件或项目关键词。"},
                        "statusText": {"type": "string", "description": "状态文字，例如待发单、已发外。"},
                        "outsourceScope": {"type": "string", "description": "委外范围：part 或 operation。"},
                    },
                    "additionalProperties": False,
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
            "只读查询 ERP 仓库库存。用 intent 统一表达：查仓库列表、查某仓库模具号、"
            "查某仓库某模具零件明细，或按模具号反查存在的仓库。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["list_warehouses", "list_molds", "list_parts", "find_mold_warehouses"],
                    "description": "查询意图。",
                },
                "warehouseName": {
                    "type": "string",
                    "enum": ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"],
                    "description": "用户指定的仓库名称；list_warehouses 和 find_mold_warehouses 可传空。",
                },
                "moldNo": {
                    "type": "string",
                    "description": "模具号。list_parts 一般需要；闲置库可为空。",
                },
                "question": {
                    "type": "string",
                    "description": "用户原始问题，可传空。",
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

ACCOUNT_PERMISSION_QUERY_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "account_permission_query",
        "description": (
            "读取当前 ERP 登录账号的角色、菜单和权限，用于诊断功能为什么可用或不可用。"
            "需要修改 ERP 权限时，只生成待确认的角色/菜单变更预览，不直接写入。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["diagnose", "assign_user_roles", "update_role_menus"],
                    "description": "diagnose 只诊断；另外两种只生成确认卡片。",
                },
                "targetUserId": {
                    "type": "integer",
                    "description": "要调整角色的 ERP 用户 ID。",
                },
                "roleIds": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "确认后应保持的完整角色 ID 列表。",
                },
                "roleId": {
                    "type": "integer",
                    "description": "要调整菜单权限的角色 ID。",
                },
                "menuIds": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "确认后应保持的完整菜单 ID 列表。",
                },
                "question": {
                    "type": "string",
                    "description": "用户原始问题，用于诊断文案。",
                },
            },
            "required": ["intent"],
        },
    },
}

SKILL_DOC_PATHS = (
    SKILLS_DIR / "procurement_query.md",
    SKILLS_DIR / "outsource_query.md",
    SKILLS_DIR / "procurement_action.md",
    SKILLS_DIR / "warehouse_query.md",
    SKILLS_DIR / "part_status_query.md",
    SKILLS_DIR / "account_permission_query.md",
)
SKILL_TOOLS = (
    PROCUREMENT_QUERY_TOOL,
    OUTSOURCE_QUERY_TOOL,
    PROCUREMENT_ACTION_TOOL,
    WAREHOUSE_QUERY_TOOL,
    PART_STATUS_QUERY_TOOL,
    ACCOUNT_PERMISSION_QUERY_TOOL,
)


@lru_cache(maxsize=1)
def _base_skill_router_system_prompt() -> str:
    docs = "\n\n".join(doc for doc in (_read_skill_doc(path) for path in SKILL_DOC_PATHS) if doc)
    if not docs:
        return BASE_SKILL_ROUTER_SYSTEM_PROMPT
    return f"{BASE_SKILL_ROUTER_SYSTEM_PROMPT}\n\n可用 skills 说明文档：\n\n{docs}"


def build_skill_router_system_prompt(active_role_key: str | None = None) -> str:
    prompt = _base_skill_router_system_prompt()
    profile = role_profile_for_key(active_role_key)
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
