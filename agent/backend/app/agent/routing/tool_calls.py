"""LLM tool call 到 Agent skill 的中立路由转换。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from backend.app.modules.account.adapters import permission_payloads as account_permission_payloads
from backend.app.modules.outsource.adapters import action_payloads as outsource_action_payloads
from backend.app.modules.warehouse.adapters import query_routing as warehouse_query_routing


@dataclass(slots=True)
class SkillToolCallDecision:
    skill_name: str | None = None
    query: str | None = None
    payload: dict[str, Any] | None = None
    source: str = "llm"
    error: str | None = None


def decision_from_tool_calls(
    tool_calls: list[dict[str, Any]],
    content: str,
) -> SkillToolCallDecision:
    for tool_call in tool_calls:
        function = tool_call.get("function") if isinstance(tool_call, dict) else None
        function = function if isinstance(function, dict) else {}
        name = function.get("name") or tool_call.get("name")
        arguments = parse_tool_arguments(
            function.get("arguments") or tool_call.get("arguments")
        )
        if name == "procurement_query":
            query = str(arguments.get("query") or "").strip() if "query" in arguments else content
            filters = arguments.get("filters")
            return SkillToolCallDecision(
                skill_name="procurement_query",
                query=query,
                payload={
                    "intent": str(arguments.get("intent") or "").strip(),
                    "filters": filters if isinstance(filters, dict) else {},
                },
            )
        if name == "outsource_query":
            query = str(arguments.get("query") or "").strip() if "query" in arguments else content
            return SkillToolCallDecision(skill_name="outsource_query", query=query)
        if name == "outsource_followup":
            query = str(arguments.get("query") or "").strip() if "query" in arguments else content
            return SkillToolCallDecision(skill_name="outsource_followup", query=query)
        if name == "outsource_exception":
            query = str(arguments.get("query") or "").strip() if "query" in arguments else content
            return SkillToolCallDecision(skill_name="outsource_exception", query=query)
        if name == "outsource_action":
            action_request = outsource_action_payloads.tool_action_request(arguments)
            skill_name = str(action_request.get("skillName") or "")
            return SkillToolCallDecision(
                skill_name=f"outsource_action.{skill_name}" if skill_name else None,
                payload=action_request["payload"],
            )
        if name == "scheduling_query":
            query = str(arguments.get("query") or "").strip() if "query" in arguments else content
            filters = arguments.get("filters")
            return SkillToolCallDecision(
                skill_name="scheduling_query",
                query=query,
                payload={
                    "intent": str(arguments.get("intent") or "").strip(),
                    "filters": filters if isinstance(filters, dict) else {},
                },
            )
        if name == "part_status_query":
            return SkillToolCallDecision(
                skill_name="part_status_query",
                query=" ".join(
                    part
                    for part in (
                        str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip(),
                        str(arguments.get("partNo") or arguments.get("part_no") or "").strip(),
                    )
                    if part
                ),
                payload={
                    "moldNo": str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip(),
                    "partNo": str(arguments.get("partNo") or arguments.get("part_no") or "").strip(),
                    "projectNo": str(
                        arguments.get("projectNo") or arguments.get("project_no") or ""
                    ).strip(),
                },
            )
        if name == "scheduling_action":
            action = str(arguments.get("action") or "").strip()
            payload = arguments.get("payload")
            return SkillToolCallDecision(
                skill_name=f"scheduling_action.{action}" if action else None,
                payload=payload if isinstance(payload, dict) else {},
            )
        if name == "procurement_action":
            skill_name = str(arguments.get("skillName") or arguments.get("skill_name") or "")
            payload = arguments.get("payload")
            return SkillToolCallDecision(
                skill_name=f"procurement_action.{skill_name}" if skill_name else None,
                payload=payload if isinstance(payload, dict) else {},
            )
        if name == "warehouse_query":
            return _warehouse_decision(warehouse_query_routing.tool_call_route(arguments, content))
        if name == "account_permission_query":
            payload = account_permission_payloads.query_payload(arguments, content)
            return SkillToolCallDecision(
                skill_name="account_permission_query",
                query=str(payload.get("question") or content),
                payload=payload,
            )
    return SkillToolCallDecision()


def parse_tool_arguments(arguments: Any) -> dict[str, Any]:
    if isinstance(arguments, dict):
        return arguments
    if isinstance(arguments, str) and arguments.strip():
        try:
            parsed = json.loads(arguments)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _warehouse_decision(route: warehouse_query_routing.WarehouseRouteDecision) -> SkillToolCallDecision:
    return SkillToolCallDecision(
        skill_name=route.skill_name,
        query=route.query,
        payload=route.payload,
        source=route.source,
        error=route.error,
    )
