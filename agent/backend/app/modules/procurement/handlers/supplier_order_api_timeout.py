"""供应商订单 API 超时动作编排。"""

from __future__ import annotations

from typing import Any

from backend.app.agent.policy import CAPABILITY_PROCUREMENT
from backend.app.modules.procurement import api_context
from backend.app.modules.procurement.handlers import supplier_order_api_events


async def mark_supplier_order_timeouts(
    *,
    timeout_minutes: int,
    timeout_workflow: Any,
    session_state: Any,
    event_store: Any,
    current_user: Any,
) -> dict[str, Any]:
    api_context.require_capability(current_user, CAPABILITY_PROCUREMENT, "当前角色不能处理供应商超时。")
    items = await timeout_workflow.mark_priced_order_timeouts(timeout_minutes=timeout_minutes)
    for item in items:
        next_assignment = item.get("nextAssignment") if isinstance(item, dict) else None
        if isinstance(next_assignment, dict):
            await supplier_order_api_events.dispatch_next_assignment_published(
                session_state=session_state,
                event_store=event_store,
                next_assignment=next_assignment,
                actor=api_context.actor_payload(current_user, None),
            )
    return {"count": len(items), "items": items}
