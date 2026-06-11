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
                        "具体订单号、供应商、项目或模号；没有明确条件时传空字符串。"
                    ),
                }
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

SKILL_DOC_PATHS = (
    SKILLS_DIR / "procurement_query.md",
    SKILLS_DIR / "procurement_action.md",
    SKILLS_DIR / "warehouse_query.md",
)
SKILL_TOOLS = (
    PROCUREMENT_QUERY_TOOL,
    PROCUREMENT_ACTION_TOOL,
    WAREHOUSE_MOLD_QUERY_TOOL,
    WAREHOUSE_PART_QUERY_TOOL,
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
