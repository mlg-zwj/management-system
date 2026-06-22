"""统一任务平台的访问上下文构造。"""

from __future__ import annotations

from typing import Any

from backend.app.erp_identity import available_role_resident_payloads, role_resident_profile
from backend.app.platform.tasks.service import AgentTaskAccessContext


def task_access_context(
    *,
    current_user: Any | None,
    erp_user: Any | None,
) -> AgentTaskAccessContext | None:
    """按当前登录身份构造 task 可见性上下文。"""

    if erp_user is not None:
        if erp_user.is_admin:
            return AgentTaskAccessContext(
                is_admin=True,
                actor_user_id=erp_user.user_id,
                actor_role_key="admin",
            )
        if erp_user.is_supplier:
            return AgentTaskAccessContext(
                is_supplier=True,
                partner_id=erp_user.partner_id,
                allowed_role_keys=("supplier",),
                actor_user_id=erp_user.user_id,
                actor_role_key="supplier",
            )
        payloads = available_role_resident_payloads(
            role_keys=erp_user.role_keys,
            permissions=erp_user.permissions,
            scope_type=erp_user.scope_type,
            is_admin=False,
            is_supplier=False,
        )
        allowed = tuple(str(item.get("key") or "").strip().lower() for item in payloads)
        return AgentTaskAccessContext(
            allowed_role_keys=allowed,
            actor_user_id=erp_user.user_id,
            actor_role_key=erp_user.role_resident_key,
        )

    if current_user is not None:
        if current_user.role == "admin":
            return AgentTaskAccessContext(
                is_admin=True,
                actor_user_id=str(current_user.id),
                actor_role_key="admin",
            )
        raw_role = str(current_user.role or "").strip().lower()
        profile = role_resident_profile(raw_role)
        role_key = (
            profile.key
            if profile is not None
            else "purchase_user" if raw_role in {"buyer", "purchase", "procurement"} else raw_role
        )
        if role_key == "supplier":
            return AgentTaskAccessContext(
                is_supplier=True,
                partner_id=None,
                allowed_role_keys=("supplier",),
                actor_user_id=str(current_user.id),
                actor_role_key="supplier",
            )
        return AgentTaskAccessContext(
            allowed_role_keys=(role_key,),
            actor_user_id=str(current_user.id),
            actor_role_key=role_key,
        )

    return None
