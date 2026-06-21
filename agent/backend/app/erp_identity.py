"""ERP identity to Agent role-resident mapping.

The values in this module are derived from ERP `/getInfo` fields, mainly
`user.role[*].roleKey`, top-level `roles`, `permissions`, `dept` and supplier
`partnerId`. Agent may present these profiles, but ERP remains the final
authorization authority for business writes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.app.agent.role_profiles import role_profile_payload


@dataclass(frozen=True, slots=True)
class RoleResidentProfile:
    key: str
    label: str
    title: str
    role_keys: frozenset[str]
    permission_prefixes: tuple[str, ...] = ()

    def matches_role_keys(self, role_keys: set[str]) -> bool:
        return not self.role_keys.isdisjoint(role_keys)

    def matches_permissions(self, permissions: set[str]) -> bool:
        return any(
            permission.startswith(prefix)
            for permission in permissions
            for prefix in self.permission_prefixes
        )


ROLE_RESIDENT_PROFILES: tuple[RoleResidentProfile, ...] = (
    RoleResidentProfile(
        key="design_user",
        label="设计人员",
        title="设计人员常驻会话",
        role_keys=frozenset({"design_user", "entrust_design_user"}),
        permission_prefixes=("design:upload:",),
    ),
    RoleResidentProfile(
        key="design_manager",
        label="设计主管",
        title="设计主管常驻会话",
        role_keys=frozenset(
            {
                "design_approver",
                "design_manager",
                "design_supervisor",
                "design_director",
                "entrust_design_approver",
                "entrust_design_manager",
            }
        ),
        permission_prefixes=("design:order:approve",),
    ),
    RoleResidentProfile(
        key="purchase_user",
        label="采购人员",
        title="采购人员常驻会话",
        role_keys=frozenset(
            {
                "purchase_user",
                "buyer",
                "purchaser",
                "purchase_staff",
                "entrust_purchaser",
                "entrust_purchase_user",
            }
        ),
        permission_prefixes=("purchase:ai:", "procurement:buyer:"),
    ),
    RoleResidentProfile(
        key="purchase_manager",
        label="采购主管",
        title="采购主管常驻会话",
        role_keys=frozenset(
            {
                "purchase_manager",
                "purchase_approver",
                "procurement_manager",
                "entrust_purchase_manager",
            }
        ),
        permission_prefixes=("purchase:decision:", "procurement:manager:"),
    ),
    RoleResidentProfile(
        key="outsource_manager",
        label="委外主管",
        title="委外主管常驻会话",
        role_keys=frozenset(
            {
                "outsource_manager",
                "outsource_supervisor",
                "outsourcing_manager",
                "production_outsource_manager",
                "entrust_outsource_manager",
                # ERP「委外AI对话」菜单同时授权给采购主管/采购人员等角色。
                "purchase_manager",
                "purchase_approver",
                "procurement_manager",
                "entrust_purchase_manager",
                "purchase_user",
                "buyer",
                "purchaser",
                "purchase_staff",
                "entrust_purchaser",
                "entrust_purchase_user",
            }
        ),
        permission_prefixes=(
            "entrust:project:",
            "entrust:order:",
            "entrust:upload:",
            "entrust:inquiry:",
            "entrust:dashboard:",
            "entrust:fulfillment:dashboard",
            "entrust:exception:our",
            "system:outsourceOrder:",
            "system:outsourceBatch:",
            "ai:procurementConversation:outsourceManager",
        ),
    ),
    RoleResidentProfile(
        key="warehouse_user",
        label="仓库人员",
        title="仓库人员常驻会话",
        role_keys=frozenset(
            {
                "warehouse_user",
                "warehouse",
                "warehouse_staff",
                "warehouse_manager",
                "entrust_warehouse_user",
            }
        ),
        permission_prefixes=("warehouse:",),
    ),
    RoleResidentProfile(
        key="production_planner",
        label="排产人员",
        title="排产人员常驻会话",
        role_keys=frozenset({"production_planner", "production_user", "scheduling_user", "scheduler"}),
        permission_prefixes=("production:", "scheduling:"),
    ),
    RoleResidentProfile(
        key="supplier",
        label="供应商",
        title="供应商常驻会话",
        role_keys=frozenset({"supplier", "supplier_user"}),
        permission_prefixes=("supplier:",),
    ),
    RoleResidentProfile(
        key="processor",
        label="加工方",
        title="加工方常驻会话",
        role_keys=frozenset({"processor", "outsource_processor", "machining_vendor"}),
        permission_prefixes=("processor:", "outsource:"),
    ),
    RoleResidentProfile(
        key="quality_user",
        label="品质人员",
        title="品质人员常驻会话",
        role_keys=frozenset({"quality", "quality_user", "quality_manager", "qc", "qc_user", "inspector"}),
        permission_prefixes=("quality:", "qc:"),
    ),
)

PAUSED_ROLE_RESIDENT_KEYS = frozenset()
ROLE_RESIDENT_PROFILE_BY_KEY = {profile.key: profile for profile in ROLE_RESIDENT_PROFILES}
ROLE_RESIDENT_ALIASES = {
    "buyer": "purchase_user",
    "purchaser": "purchase_user",
    "purchase_staff": "purchase_user",
    "entrust_purchaser": "purchase_user",
    "entrust_purchase_user": "purchase_user",
    "purchase_approver": "purchase_manager",
    "purchase_supervisor": "purchase_manager",
    "procurement_manager": "purchase_manager",
    "entrust_purchase_manager": "purchase_manager",
    "design_approver": "design_manager",
    "warehouse": "warehouse_user",
    "warehouse-user": "warehouse_user",
    "quality": "quality_user",
    "production_user": "production_planner",
    "outsource-manager": "outsource_manager",
    "outsource_supervisor": "outsource_manager",
    "outsourcing_manager": "outsource_manager",
    "production_outsource_manager": "outsource_manager",
    "entrust_outsource_manager": "outsource_manager",
}


def is_paused_role_resident_key(role_key: str) -> bool:
    raw = str(role_key or "").strip().lower()
    normalized = ROLE_RESIDENT_ALIASES.get(raw, raw)
    return normalized in PAUSED_ROLE_RESIDENT_KEYS


def _active_role_resident_profiles() -> tuple[RoleResidentProfile, ...]:
    return tuple(
        profile
        for profile in ROLE_RESIDENT_PROFILES
        if profile.key not in PAUSED_ROLE_RESIDENT_KEYS
    )


def _has_paused_role_resident_match(
    *,
    role_keys: set[str],
    permissions: set[str],
) -> bool:
    return any(
        profile.key in PAUSED_ROLE_RESIDENT_KEYS
        and (profile.matches_role_keys(role_keys) or profile.matches_permissions(permissions))
        for profile in ROLE_RESIDENT_PROFILES
    )


def normalize_string_set(value: Any) -> set[str]:
    if not isinstance(value, (list, tuple, set)):
        return set()
    return {str(item).strip() for item in value if str(item or "").strip()}


def role_resident_profile(role_key: str) -> RoleResidentProfile | None:
    normalized = str(role_key or "").strip().lower()
    return ROLE_RESIDENT_PROFILE_BY_KEY.get(
        ROLE_RESIDENT_ALIASES.get(normalized, normalized)
    )


def role_resident_title(role_key: str) -> str:
    profile = role_resident_profile(role_key)
    return profile.title if profile is not None else f"{role_key} 常驻会话"


def user_can_access_role_resident(
    role_key: str,
    *,
    role_keys: Any = None,
    permissions: Any = None,
    scope_type: str | None = None,
    is_admin: bool = False,
    is_supplier: bool = False,
    current_auth_role: str | None = None,
) -> bool:
    """Return whether the current identity may open or view the given role resident."""

    profile = role_resident_profile(role_key)
    normalized = profile.key if profile is not None else str(role_key or "").strip().lower()
    if not normalized:
        return False
    if is_admin:
        return True
    if is_supplier:
        return normalized == "supplier"
    if role_keys is not None or permissions is not None:
        payloads = available_role_resident_payloads(
            role_keys=role_keys,
            permissions=permissions,
            scope_type=scope_type,
            is_admin=False,
            is_supplier=is_supplier,
        )
        if any(item["key"] == normalized for item in payloads):
            return True
    if current_auth_role:
        auth_profile = role_resident_profile(current_auth_role)
        auth_key = auth_profile.key if auth_profile is not None else current_auth_role
        return normalized == auth_key
    return False


def primary_role_resident_key(
    *,
    role_keys: Any,
    scope_type: str | None = None,
    permissions: Any = None,
) -> str:
    role_key_set = normalize_string_set(role_keys)
    permission_set = normalize_string_set(permissions)
    for profile in _active_role_resident_profiles():
        if profile.matches_role_keys(role_key_set):
            return profile.key
    for profile in _active_role_resident_profiles():
        if profile.matches_permissions(permission_set):
            return profile.key
    if _has_paused_role_resident_match(
        role_keys=role_key_set,
        permissions=permission_set,
    ):
        return ""

    # Compatibility for older ERP `/getInfo` responses that expose only scopeType.
    normalized_scope = str(scope_type or "").strip().lower()
    if normalized_scope in {"buyer", "purchase", "procurement", "purchaser"}:
        return "purchase_user"
    return normalized_scope


def available_role_resident_payloads(
    *,
    role_keys: Any,
    permissions: Any,
    scope_type: str | None,
    is_admin: bool,
    is_supplier: bool,
) -> list[dict[str, Any]]:
    """Return frontend-ready role resident entries from ERP identity fields."""

    role_key_set = normalize_string_set(role_keys)
    permission_set = normalize_string_set(permissions)
    primary_key = primary_role_resident_key(
        role_keys=role_key_set,
        scope_type=scope_type,
        permissions=permission_set,
    )
    payloads: list[dict[str, Any]] = []

    has_paused_match = _has_paused_role_resident_match(
        role_keys=role_key_set,
        permissions=permission_set,
    )
    for profile in _active_role_resident_profiles():
        matched_role_keys = sorted(profile.role_keys & role_key_set)
        matched_permissions = sorted(
            permission
            for permission in permission_set
            if any(permission.startswith(prefix) for prefix in profile.permission_prefixes)
        )
        if matched_role_keys:
            source = "erp_role_keys"
        elif matched_permissions:
            source = "erp_permissions"
        else:
            source = ""

        if source:
            agent_profile = role_profile_payload(profile.key)
            payloads.append(
                {
                    "key": profile.key,
                    "label": profile.label,
                    "title": profile.title,
                    "matchedRoleKeys": matched_role_keys,
                    "matchedPermissions": matched_permissions,
                    "source": source,
                    "isPrimary": profile.key == primary_key,
                    "roleProfile": agent_profile,
                    "capabilities": agent_profile.get("capabilities", {}) if agent_profile else {},
                    "allowedSkills": agent_profile.get("allowedSkills", []) if agent_profile else [],
                    "proactiveTopics": agent_profile.get("proactiveTopics", []) if agent_profile else [],
                }
            )

    if payloads:
        return payloads
    if has_paused_match:
        return []

    normalized_scope = str(scope_type or "").strip().lower()
    if normalized_scope in {"buyer", "purchase", "procurement", "purchaser"}:
        profile = ROLE_RESIDENT_PROFILE_BY_KEY["purchase_user"]
        agent_profile = role_profile_payload(profile.key)
        return [
            {
                "key": profile.key,
                "label": profile.label,
                "title": profile.title,
                "matchedRoleKeys": [],
                "matchedPermissions": [],
                "source": "erp_scope_type",
                "isPrimary": True,
                "roleProfile": agent_profile,
                "capabilities": agent_profile.get("capabilities", {}) if agent_profile else {},
                "allowedSkills": agent_profile.get("allowedSkills", []) if agent_profile else [],
                "proactiveTopics": agent_profile.get("proactiveTopics", []) if agent_profile else [],
            }
        ]

    return []
