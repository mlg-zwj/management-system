"""账号权限 skill 执行入口。"""

from __future__ import annotations

from typing import Any


async def execute_skill_decision(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    skill_decision: Any,
    deps: Any,
) -> Any | None:
    if skill_decision.skill_name != "account_permission_query":
        return None
    return await deps.query_account_permission(
        snapshot=snapshot,
        trace_id=trace_id,
        content=clean_content,
        bearer_token=bearer_token,
        payload=skill_decision.payload or {},
    )
