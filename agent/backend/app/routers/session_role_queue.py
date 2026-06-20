"""会话角色待办入口编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.erp_identity import role_resident_profile
from backend.app.modules.role_queue import ensure_default_role_queue_providers_registered
from backend.app.platform.sessions import role_access as session_role_access
from backend.app.platform.tasks.role_queue_registry import (
    RoleQueueLoadContext,
    RoleQueueSummary,
    load_role_queue_summary,
)

ensure_default_role_queue_providers_registered()


async def resolve_role_queue_summary(
    *,
    role_key: str,
    session_state: Any,
    supplier_order_query: Any,
    buyer_orders: Any,
    agent_tasks: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> RoleQueueSummary:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not normalized:
        raise HTTPException(status_code=400, detail="roleKey 不能为空。")

    if normalized == "supplier":
        if not session_role_access.is_supplier_actor(current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能查看供应商待办。")
    elif not session_role_access.can_open_role_resident(normalized, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前 ERP 身份不能查看该角色待办。")

    return await load_role_queue_summary(
        RoleQueueLoadContext(
            role_key=normalized,
            label=profile.label if profile is not None else normalized,
            dependencies={
                "find_role_resident_session": session_state.find_role_resident_session,
                "list_purchase_orders": buyer_orders.list_purchase_orders,
                "supplier_order_query": supplier_order_query,
                "agent_tasks": agent_tasks,
            },
            current_user=current_user,
            erp_user=erp_user,
        )
    )
