"""侧边栏会话摘要路由编排。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.erp_identity import role_resident_profile
from backend.app.modules.sidebar_visibility import (
    ensure_default_sidebar_visibility_extensions_registered,
)
from backend.app.platform.sessions import role_access as session_role_access
from backend.app.platform.sessions import sidebar as session_sidebar

ensure_default_sidebar_visibility_extensions_registered()


async def resolve_sidebar_session_summaries(
    *,
    role_key: str,
    session_state: Any,
    user: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> list[dict[str, Any]]:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not normalized:
        raise HTTPException(status_code=400, detail="roleKey 不能为空。")

    target_user_ids = await _sidebar_target_user_ids(
        normalized,
        session_state=session_state,
        user=user,
        current_user=current_user,
        erp_user=erp_user,
    )
    snapshots = await session_state.list_sessions_for_users(target_user_ids)
    summaries: list[dict[str, Any]] = []
    seen_session_ids: set[str] = set()
    for snapshot in snapshots:
        session_id = str(snapshot.id)
        if session_id in seen_session_ids:
            continue
        if not session_sidebar.sidebar_session_visible_for_role(snapshot, normalized):
            continue
        seen_session_ids.add(session_id)
        summaries.append(session_sidebar.sidebar_summary_payload(snapshot))
    return summaries[:50]


async def _sidebar_target_user_ids(
    normalized_role_key: str,
    *,
    session_state: Any,
    user: Any,
    current_user: Any | None,
    erp_user: Any | None,
) -> list[Any]:
    if normalized_role_key == "supplier":
        if not session_role_access.is_supplier_actor(current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能查看供应商会话提醒。")
        return [user.id]
    if not session_role_access.can_open_role_resident(normalized_role_key, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前 ERP 身份不能查看该角色会话提醒。")

    target_user_ids: list[Any] = []
    role_owner = await session_state.ensure_role_resident_identity(normalized_role_key)
    target_user_ids.append(role_owner.id)
    if normalized_role_key == "purchase_manager":
        purchase_owner = await session_state.ensure_role_resident_identity("purchase_user")
        target_user_ids.append(purchase_owner.id)
    return target_user_ids
