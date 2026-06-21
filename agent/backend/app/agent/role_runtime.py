"""Agent activeRole 运行时辅助逻辑。"""

from __future__ import annotations

from backend.app.agent.role_profiles import (
    AgentRoleProfile,
    active_role_key_from_state,
    build_agent_system_prompt,
    is_skill_allowed,
    resolve_active_role_profile,
    role_capability,
    role_profile_for_key,
    role_profile_payload,
    role_state_payload,
)
from backend.app.services.session_state import SessionSnapshot, SessionStateService

PRODUCTION_PLANNER_CONTEXT_MARKERS = (
    "排产",
    "生产计划",
    "production_planner",
    "scheduling_user",
    "scheduler",
)

GENERAL_CHAT_SYSTEM_PROMPT = (
    "你是一个普通项目里的 AI 聊天助手。"
    "用自然、简洁、直接的中文回答用户问题；如果用户使用其他语言，可以跟随用户语言。"
    "系统当前通过 ERP token 调用采购查询和明确的采购协同动作；"
    "查询当前用户关联的采购订单、订单明细、供应商任务、送货或入库进度时，后端会自动调用查询技能。"
    "采购写操作必须使用 ERP 当前登录态和真实业务 ID，由 ERP 服务端再次鉴权。"
    "如果用户只表达模糊意图但没有业务卡片或真实 ID，直接说明需要补充什么。"
    "当信息不足时，直接说明需要用户补充什么。"
)
SCHEDULING_CHAT_SYSTEM_PROMPT = (
    "你是管理系统里的排产人员 AI 对话助手。"
    "只围绕排产计划、生产工单、工序工时、机台产能、交期影响、预排产和正式排产确认进行交互。"
    "查询排产系统数据时，后端会自动调用排产查询技能；不要要求用户提供采购订单号。"
    "涉及写入或正式排产时，必须等待后端卡片和人工确认，不能编造已经执行的结果。"
    "如果用户请求其他岗位能力，说明当前窗口只服务排产人员。"
)

_LEGACY_WAREHOUSE_QUERY_SKILLS = {
    "warehouse_list",
    "warehouse_mold_query",
    "warehouse_part_query",
}
WAREHOUSE_ROLE_KEYS = {
    "warehouse_user",
    "warehouse",
    "warehouse_staff",
    "warehouse_manager",
    "entrust_warehouse_user",
}
WAREHOUSE_QUERY_ROLE_KEYS = WAREHOUSE_ROLE_KEYS | {
    "purchase_user",
    "buyer",
    "purchaser",
    "purchase_staff",
    "entrust_purchaser",
    "entrust_purchase_user",
    "purchase_manager",
    "purchase_approver",
    "purchase_supervisor",
    "procurement_manager",
    "entrust_purchase_manager",
    "design_manager",
    "design_approver",
    "design_supervisor",
    "design_director",
    "entrust_design_manager",
    "entrust_design_approver",
}


def active_role_profile(
    snapshot: SessionSnapshot,
    actor_role: str | None = None,
) -> AgentRoleProfile | None:
    return resolve_active_role_profile(snapshot.state, actor_role=actor_role)


async def ensure_explicit_active_role(
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
    active_role_key: str | None,
) -> SessionSnapshot:
    profile = role_profile_for_key(active_role_key)
    if profile is None and not active_role_key:
        profile = infer_role_profile_from_session_context(snapshot)
    if profile is None:
        return snapshot
    current_key = active_role_key_from_state(snapshot.state)
    if current_key == profile.key:
        return snapshot
    patch = role_state_payload(profile.key, source="message_request")
    if not snapshot.state.get("roleResidentKey") and not snapshot.state.get("roleContextKey"):
        patch.update(
            {
                "agent_profile": profile.key,
                "roleContextKey": profile.key,
                "roleContextLabel": profile.label,
                "roleContextTitle": profile.title,
            }
        )
    updated = await session_state.patch_state(str(snapshot.id), patch)
    if isinstance(updated, SessionSnapshot):
        return updated
    return await session_state.get_session(str(snapshot.id))


def infer_role_profile_from_session_context(snapshot: SessionSnapshot) -> AgentRoleProfile | None:
    context = " ".join(
        str(value or "")
        for value in (
            snapshot.title,
            snapshot.state.get("roleResidentTitle"),
            snapshot.state.get("roleResidentLabel"),
            snapshot.state.get("roleContextTitle"),
            snapshot.state.get("roleContextLabel"),
            snapshot.state.get("agent_profile"),
        )
    ).lower()
    if any(marker.lower() in context for marker in PRODUCTION_PLANNER_CONTEXT_MARKERS):
        return role_profile_for_key("production_planner")
    return None


def active_role_key(
    snapshot: SessionSnapshot,
    actor_role: str | None = None,
) -> str | None:
    key = active_role_key_from_state(snapshot.state, actor_role=actor_role)
    return key or None


def can_use_skill(
    profile: AgentRoleProfile | None,
    skill_name: str | None,
) -> bool:
    if not skill_name or skill_name in _LEGACY_WAREHOUSE_QUERY_SKILLS:
        return True
    return is_skill_allowed(profile, skill_name)


def can_run_scheduling_action(profile: AgentRoleProfile | None) -> bool:
    return profile is not None and role_capability(profile, "schedulingAction", False)


def can_use_warehouse_query(
    snapshot: SessionSnapshot,
    actor_role: str | None,
    *,
    active_role_profile: AgentRoleProfile | None = None,
) -> bool:
    if role_capability(active_role_profile, "warehouseQuery", False):
        return True
    role_key = str(
        snapshot.state.get("roleResidentKey")
        or snapshot.state.get("roleContextKey")
        or snapshot.state.get("agent_profile")
        or ""
    ).strip().lower()
    role_label = str(
        snapshot.state.get("roleResidentLabel") or snapshot.state.get("roleContextLabel") or ""
    ).strip()
    normalized_actor = str(actor_role or "").strip().lower()
    return (
        role_key in WAREHOUSE_QUERY_ROLE_KEYS
        or "仓库" in role_label
        or "仓储" in role_label
        or "设计主管" in role_label
        or "采购主管" in role_label
        or normalized_actor in {"admin", "dev"}
        or normalized_actor in WAREHOUSE_QUERY_ROLE_KEYS
    )


def role_skill_denied_message(
    profile: AgentRoleProfile | None,
    skill_name: str | None,
) -> str:
    if profile is None:
        return "当前会话没有明确 activeRole，已停止调用该工具。请从对应 ERP 角色入口进入后再操作。"
    payload = role_profile_payload(profile) or {}
    allowed = payload.get("allowedSkills")
    allowed_text = "、".join(str(item) for item in allowed) if isinstance(allowed, list) else "无"
    return (
        f"当前 activeRole 是 {profile.label}，不允许调用 {skill_name or '该工具'}。"
        f"本角色可用 skills：{allowed_text}。请切换到对应角色入口或从业务卡片发起。"
    )


def system_prompt(
    snapshot: SessionSnapshot,
    *,
    actor_role: str | None = None,
) -> str:
    active_role = active_role_profile(snapshot, actor_role)
    base_prompt = (
        SCHEDULING_CHAT_SYSTEM_PROMPT
        if active_role is not None and active_role.key == "production_planner"
        else GENERAL_CHAT_SYSTEM_PROMPT
    )
    return build_agent_system_prompt(
        base_prompt=base_prompt,
        state=snapshot.state,
        actor_role=actor_role,
        fallback_title=snapshot.title,
    )
