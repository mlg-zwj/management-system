"""账户权限 intent 识别规则。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.account.adapters import permission_payloads

ACCOUNT_PERMISSION_QUERY_KEYWORDS = (
    "权限",
    "账户",
    "账号",
    "角色",
    "菜单",
    "授权",
    "为什么不能",
    "为什么没有",
    "permission",
    "role",
)


def fallback_route(content: str) -> dict[str, Any]:
    normalized = content.lower()
    if not any(keyword.lower() in normalized for keyword in ACCOUNT_PERMISSION_QUERY_KEYWORDS):
        return {}
    return {
        "skillName": "account_permission_query",
        "query": content,
        "payload": permission_payloads.fallback_query_payload(content),
    }


def fallback_skill_route(
    content: str,
    *,
    reason: str,
    decision_factory: Any,
) -> Any:
    route = fallback_route(content)
    if not route:
        return decision_factory(source="fallback", error=reason)
    return decision_factory(
        skill_name=str(route.get("skillName") or ""),
        query=str(route.get("query") or content),
        payload=route.get("payload") if isinstance(route.get("payload"), dict) else {},
        source="fallback",
        error=reason,
    )
