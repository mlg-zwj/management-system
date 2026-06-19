"""仓库 skill 执行入口。"""

from __future__ import annotations

from typing import Any


WAREHOUSE_SKILLS = {
    "warehouse_list",
    "warehouse_mold_query",
    "warehouse_part_query",
    "warehouse_query",
}


async def execute_skill_decision(
    *,
    snapshot: Any,
    trace_id: str,
    clean_content: str,
    bearer_token: str | None,
    actor_role: str | None,
    skill_decision: Any,
    deps: Any,
) -> Any | None:
    if skill_decision.skill_name not in WAREHOUSE_SKILLS:
        return None
    if not deps.can_use_warehouse_query(snapshot, actor_role):
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="permission.denied.warehouse_query",
            assistant_message="当前会话没有仓库库存查询权限，请使用仓库人员常驻会话。",
            status=str(snapshot.state.get("status") or "created"),
        )
    return await deps.query_warehouse_inventory(
        snapshot=snapshot,
        trace_id=trace_id,
        content=clean_content,
        bearer_token=bearer_token,
        skill_name=skill_decision.skill_name or "warehouse_query",
        payload=skill_decision.payload or {},
    )
