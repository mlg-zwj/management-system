"""账户权限查询 payload 适配。"""

from __future__ import annotations

from typing import Any


def query_payload(arguments: dict[str, Any], content: str) -> dict[str, Any]:
    question = str(arguments.get("question") or content).strip()
    return {
        "intent": str(arguments.get("intent") or "diagnose").strip() or "diagnose",
        "targetUserId": arguments.get("targetUserId") or arguments.get("target_user_id"),
        "roleIds": arguments.get("roleIds") or arguments.get("role_ids"),
        "roleId": arguments.get("roleId") or arguments.get("role_id"),
        "menuIds": arguments.get("menuIds") or arguments.get("menu_ids"),
        "question": question,
    }


def fallback_query_payload(content: str) -> dict[str, Any]:
    return {"intent": "diagnose", "question": content}


def query_skill_kwargs(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "intent": str(payload.get("intent") or "diagnose"),
        "target_user_id": payload.get("targetUserId") or payload.get("target_user_id"),
        "role_ids": payload.get("roleIds") or payload.get("role_ids"),
        "role_id": payload.get("roleId") or payload.get("role_id"),
        "menu_ids": payload.get("menuIds") or payload.get("menu_ids"),
    }
