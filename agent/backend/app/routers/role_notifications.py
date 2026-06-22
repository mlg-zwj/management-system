"""角色提醒路由，和待办任务队列分离。"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from backend.app.agent.role_profiles import role_state_payload
from backend.app.auth_db.models import AuthUser
from backend.app.dependencies import (
    ErpUserContext,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_session_state_service,
)
from backend.app.erp_identity import role_resident_profile, role_resident_title
from backend.app.platform.sessions import role_access as session_role_access
from backend.app.services import SessionSnapshot, SessionStateService

router = APIRouter(prefix="/api/role-notifications", tags=["role-notifications"])


@router.post("/{role_key}/clear")
async def clear_role_notifications(
    role_key: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> dict[str, Any]:
    snapshot = await _ensure_accessible_role_notification_session(
        role_key=role_key,
        session_state=session_state,
        user=user,
        current_user=current_user,
        erp_user=erp_user,
    )
    updated = await session_state.patch_state(
        snapshot.id,
        {
            "role_notifications": [],
            "role_notifications_cleared_at": _latest_notification_time(snapshot),
        },
    )
    return {"sessionId": str(updated.id), "roleNotifications": []}


async def _ensure_accessible_role_notification_session(
    *,
    role_key: str,
    session_state: SessionStateService,
    user: Any,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> SessionSnapshot:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not normalized:
        raise HTTPException(status_code=400, detail="roleKey 不能为空。")
    if normalized == "supplier":
        if not session_role_access.is_supplier_actor(current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能清空供应商提醒。")
        return await session_state.ensure_supplier_resident_session(user_id=user.id)
    if not session_role_access.can_open_role_resident(normalized, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前身份不能清空该角色提醒。")
    owner = await session_state.ensure_role_resident_identity(normalized)
    return await session_state.ensure_role_resident_session(
        role_key=normalized,
        user_id=owner.id,
        title=profile.title if profile is not None else role_resident_title(normalized),
        extra_state={
            "roleResidentLabel": profile.label if profile is not None else normalized,
            **role_state_payload(normalized),
        },
    )


def _latest_notification_time(snapshot: SessionSnapshot) -> str | None:
    notifications = [
        item
        for item in snapshot.state.get("role_notifications", [])
        if isinstance(item, dict)
    ]
    if not notifications:
        return None
    latest = notifications[-1].get("created_at")
    return latest if isinstance(latest, str) else None
