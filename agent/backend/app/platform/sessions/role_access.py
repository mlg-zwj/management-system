"""会话角色访问与 active role 状态补丁。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from backend.app.agent.role_profiles import role_profile_for_key, role_state_payload
from backend.app.erp_identity import role_resident_profile, user_can_access_role_resident

BUYER_ROLE_KEYS = {
    "buyer",
    "purchase_user",
    "purchase_staff",
    "entrust_purchaser",
    "entrust_purchase_user",
}


def is_supplier_actor(current_user: Any | None, erp_user: Any | None) -> bool:
    if erp_user is not None:
        return erp_user.is_supplier
    return current_user is not None and current_user.role == "supplier"


def is_admin_actor(current_user: Any | None, erp_user: Any | None) -> bool:
    if erp_user is not None:
        return erp_user.is_admin
    return current_user is not None and current_user.role == "admin"


def is_buyer_actor(current_user: Any | None, erp_user: Any | None) -> bool:
    if erp_user is not None:
        if erp_user.is_admin:
            return True
        if erp_user.role_keys:
            return bool(set(erp_user.role_keys) & BUYER_ROLE_KEYS)
        return erp_user.scope_type in {"buyer", "purchase", "procurement"} and not erp_user.is_supplier
    return current_user is not None and current_user.role in {"admin", "buyer"}


def can_open_role_resident(
    role_key: str,
    current_user: Any | None,
    erp_user: Any | None,
) -> bool:
    profile = role_resident_profile(role_key)
    normalized_role_key = profile.key if profile is not None else role_key
    if erp_user is not None:
        return user_can_access_role_resident(
            normalized_role_key,
            role_keys=erp_user.role_keys,
            permissions=erp_user.permissions,
            scope_type=erp_user.scope_type,
            is_admin=erp_user.is_admin,
            is_supplier=erp_user.is_supplier,
        )
    if current_user is None:
        return False
    return user_can_access_role_resident(
        normalized_role_key,
        is_admin=current_user.role == "admin",
        current_auth_role=current_user.role,
    )


def active_role_state_patch(
    *,
    snapshot: Any,
    requested_role: str,
    requested_label: str | None,
    requested_title: str | None,
    current_user: Any | None,
    erp_user: Any | None,
) -> dict[str, Any]:
    raw_role = requested_role.strip().lower()
    agent_profile = role_profile_for_key(raw_role)
    resident_profile = role_resident_profile(raw_role)
    normalized_role = (
        agent_profile.key
        if agent_profile is not None
        else resident_profile.key if resident_profile is not None else raw_role
    )
    if not normalized_role:
        raise HTTPException(status_code=400, detail="activeRoleKey 不能为空。")

    existing_resident = str(snapshot.state.get("roleResidentKey") or "").strip().lower()
    if existing_resident and existing_resident != normalized_role:
        raise HTTPException(status_code=409, detail="角色常驻会话不能切换为其他 activeRole。")

    if not can_select_active_role(normalized_role, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前身份不能切换到该 activeRole。")

    role_label = (
        requested_label.strip()
        if isinstance(requested_label, str) and requested_label.strip()
        else resident_profile.label if resident_profile is not None
        else agent_profile.label if agent_profile is not None
        else normalized_role
    )
    role_title = (
        requested_title.strip()
        if isinstance(requested_title, str) and requested_title.strip()
        else resident_profile.title if resident_profile is not None
        else agent_profile.title if agent_profile is not None
        else f"{role_label}对话"
    )
    patch = role_state_payload(normalized_role, source="user_selected")
    if existing_resident:
        patch.update(
            {
                "roleResidentKey": normalized_role,
                "roleResidentLabel": role_label,
                "roleResidentTitle": role_title,
            }
        )
        return patch
    patch.update(
        {
            "agent_profile": normalized_role,
            "roleContextKey": normalized_role,
            "roleContextLabel": role_label,
            "roleContextTitle": role_title,
        }
    )
    return patch


def can_select_active_role(
    role_key: str,
    current_user: Any | None,
    erp_user: Any | None,
) -> bool:
    if erp_user is not None and erp_user.is_supplier:
        return role_key == "supplier"
    return can_open_role_resident(role_key, current_user, erp_user)


def role_resident_key_for_auth_user(user: Any) -> str:
    profile = role_resident_profile(user.role)
    return profile.key if profile is not None else user.role
