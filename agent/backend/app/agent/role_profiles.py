"""Agent 角色画像。

这个文件是“单 Agent 多角色”的后端真值之一：

- ERP 入口或会话 state 决定当前 activeRole。
- activeRole 映射到这里的 AgentRoleProfile。
- AgentRoleProfile 再决定 system prompt、可见前端能力、允许调用的 skills/action。

注意：这里不是正式权限中心。正式账号、角色、供应商归属和业务写入权限仍以 ERP
token/handoff + ERP 服务端鉴权为准。
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

PROCUREMENT_ACTION_PREFIX = "procurement_action."
OUTSOURCE_ACTION_PREFIX = "outsource_action."
SCHEDULING_ACTION_PREFIX = "scheduling_action."
TEMPLATE_VERSION = "role-profile-v1"


@dataclass(frozen=True, slots=True)
class AgentRoleProfile:
    """单个 Agent 角色的运行画像。

    字段含义：
    - key: 后端内部使用的 canonical role key，例如 purchase_user。
    - label/title: 给前端和 prompt 使用的中文展示名。
    - aliases: ERP 历史 roleKey、URL 参数或旧系统角色名的兼容别名。
    - focus: 注入 system prompt 的角色职责。
    - boundaries: 注入 system prompt 的权限边界，防止模型跨角色答复或越权写入。
    - workbench_layout/capabilities: 前端工作台和按钮能力的控制信息。
    - allowed_skills: 当前角色允许暴露给 LLM router 的工具/动作白名单。
    - proactive_topics: 后台任务可主动投递到该角色会话的事件主题。
    """

    key: str
    label: str
    title: str
    aliases: frozenset[str]
    focus: str
    boundaries: tuple[str, ...]
    workbench_layout: str
    capabilities: dict[str, Any]
    allowed_skills: frozenset[str]
    proactive_topics: tuple[str, ...]


def _action(name: str) -> str:
    """采购 action skill 的完整名，和 skills registry 里的枚举保持一致。"""
    return f"{PROCUREMENT_ACTION_PREFIX}{name}"


def _outsource_action(name: str) -> str:
    """委外 action skill 的完整名。"""
    return f"{OUTSOURCE_ACTION_PREFIX}{name}"


def _scheduling_action(name: str) -> str:
    """排产 action skill 的完整名。"""
    return f"{SCHEDULING_ACTION_PREFIX}{name}"


# 基础查询类 skill。查询通常只读 ERP，不直接改变业务事实。
QUERY_SKILL = "procurement_query"
OUTSOURCE_QUERY_SKILL = "outsource_query"
WAREHOUSE_QUERY_SKILL = "warehouse_query"
PART_STATUS_QUERY_SKILL = "part_status_query"
OUTSOURCE_FOLLOWUP_SKILL = "outsource_followup"
OUTSOURCE_EXCEPTION_SKILL = "outsource_exception"
OUTSOURCE_ACTION_SKILLS = frozenset(
    {
        _outsource_action("submit_decision"),
        _outsource_action("batch_inquiry"),
        _outsource_action("award_order"),
        _outsource_action("material_ship"),
        _outsource_action("product_receipt"),
        _outsource_action("sequence"),
    }
)
WAREHOUSE_MOLD_QUERY_SKILL = "warehouse_mold_query"
WAREHOUSE_PART_QUERY_SKILL = "warehouse_part_query"
SCHEDULING_QUERY_SKILL = "scheduling_query"
ACCOUNT_PERMISSION_QUERY_SKILL = "account_permission_query"
# 始终可用的轻量查询 skill。这里主要用于解释当前账号/权限上下文。
ALWAYS_AVAILABLE_QUERY_SKILLS = frozenset({ACCOUNT_PERMISSION_QUERY_SKILL})
WAREHOUSE_QUERY_SKILLS = frozenset({WAREHOUSE_QUERY_SKILL})
SCHEDULING_ACTION_SKILLS = frozenset(
    {
        _scheduling_action("formal_schedule_part"),
        _scheduling_action("formal_schedule_batch"),
        _scheduling_action("outsource_operation"),
        _scheduling_action("apply_route_adjustment"),
        _scheduling_action("move_gantt_item"),
        _scheduling_action("create_exception"),
        _scheduling_action("schedule_urgent_order"),
            }
)
ACCOUNT_PERMISSION_QUERY_SKILL = "account_permission_query"

# 主管类角色常用的只读查询集合。写操作仍要通过各自 action skills 明确授权。
SUPERVISOR_QUERY_SKILLS = frozenset(
    {
        QUERY_SKILL,
        WAREHOUSE_QUERY_SKILL,
        PART_STATUS_QUERY_SKILL,
        ACCOUNT_PERMISSION_QUERY_SKILL,
    }
)

# 采购人员/采购主管可执行的采购动作。真正写入时还会带 ERP token 到 ERP 侧二次鉴权。
BUYER_ACTION_SKILLS = frozenset(
    {
        _action("dispatch_quote"),
        _action("submit_quote_results"),
        _action("award_supplier_acceptance"),
        _action("followup_status"),
    }
)

# 供应商可执行的采购动作。只能处理 ERP 身份绑定供应商可见的任务。
SUPPLIER_ACTION_SKILLS = frozenset(
    {
        _action("supplier_reply"),
        _action("supplier_exception"),
        _action("followup_status"),
    }
)
FOLLOWUP_ACTION_SKILL = _action("followup_status")

# 后台任务或 ERP 入站事件可以主动投递给采购侧常驻会话的主题。
BUYER_PROACTIVE_TOPICS = (
    "buyer_task_created",
    "supplier_quote_received",
    "quote_deadline_reached",
    "delivery_exception",
)


# 全部 canonical role 的集中配置。
#
# 新增角色时，一般要同步检查：
# - agent/backend/app/erp_identity.py：ERP roleKeys/permissions 到 roleResident 的映射。
# - agent/frontend/src/lib/roleProfiles.ts：前端兜底能力和工作台展示。
# - docs/Agent子系统/参考资料/2026-06-12_角色能力矩阵.md：长期说明。
ROLE_PROFILES: tuple[AgentRoleProfile, ...] = (
    AgentRoleProfile(
        key="design_user",
        label="设计人员",
        title="设计人员常驻会话",
        aliases=frozenset({"designer", "design_staff", "entrust_design_user"}),
        focus="处理设计上传、料单解析、采购明细确认和设计侧补充说明。",
        boundaries=(
            "只负责设计侧输入和确认，不替代设计主管审批。",
            "不能直接绕过 ERP 创建采购审批结论。",
        ),
        workbench_layout="design_intake",
        capabilities={
            "designUpload": True,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": False,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "design_intake",
        },
        allowed_skills=frozenset({QUERY_SKILL}),
        proactive_topics=(
            "design_parse_result",
            "design_detail_missing",
            "purchase_request_released",
        ),
        # 预留给后台/ERP 主动投递到设计人员常驻会话的主题。
        # 当前设计上传解析和确认申请主要在当前对话会话内完成，不依赖这些 topic。
    ),
    AgentRoleProfile(
        key="design_manager",
        label="设计主管",
        title="设计主管常驻会话",
        aliases=frozenset(),
        focus="处理设计审批、明细确认、采购需求放行和设计异常退回。",
        boundaries=(
            "审批结论必须通过 ERP 审批接口写入。",
            "不代替采购主管做采购侧供应商决策。",
        ),
        workbench_layout="approval_inbox",
        capabilities={
            "designUpload": False,
            "approvalProfile": "design_manager",
            "buyerTasks": False,
            "warehouseQuery": True,
            "partStatusQuery": True,
            "accountPermissionQuery": True,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "approval_inbox",
        },
        allowed_skills=SUPERVISOR_QUERY_SKILLS,
        proactive_topics=(
            "design_approval_todo",
            "design_approval_overdue",
            "design_reject_followup",
        ),
    ),
    AgentRoleProfile(
        key="purchase_user",
        label="采购人员",
        title="采购人员常驻会话",
        aliases=frozenset(
            {
                "buyer",
                "purchaser",
                "purchase_staff",
                "entrust_purchaser",
                "entrust_purchase_user",
            }
        ),
        focus="处理采购任务读取、固定拆单分组地区确认、询价发布、报价汇总、截单比价和跟单异常。",
        boundaries=(
            "采购写操作必须带真实业务 ID，并由 ERP 当前登录态再次鉴权。",
            "不能替供应商报价、接单或拒单。",
        ),
        workbench_layout="buyer_task_board",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": True,
            "warehouseQuery": True,
            "partStatusQuery": True,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "buyer_task_board",
        },
        allowed_skills=frozenset({QUERY_SKILL, PART_STATUS_QUERY_SKILL})
        | WAREHOUSE_QUERY_SKILLS
        | BUYER_ACTION_SKILLS,
        proactive_topics=BUYER_PROACTIVE_TOPICS,
    ),
    AgentRoleProfile(
        key="purchase_manager",
        label="采购主管",
        title="采购主管常驻会话",
        aliases=frozenset(
            {
                "purchase_approver",
                "purchase_supervisor",
                "procurement_manager",
                "entrust_purchase_manager",
            }
        ),
        focus=(
            "处理采购任务读取、固定拆单分组地区确认、询价发布、报价汇总、截单比价、"
            "跟单异常、采购审批、采购员分派和采购异常升级。"
        ),
        boundaries=(
            "审批和决策写入必须通过 ERP 接口。",
            "不替供应商或仓库确认交付结果。",
        ),
        workbench_layout="buyer_manager_board",
        capabilities={
            "designUpload": False,
            "approvalProfile": "purchase_manager",
            "buyerTasks": True,
            "warehouseQuery": True,
            "partStatusQuery": True,
            "accountPermissionQuery": True,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "buyer_manager_board",
        },
        allowed_skills=SUPERVISOR_QUERY_SKILLS | BUYER_ACTION_SKILLS,
        proactive_topics=BUYER_PROACTIVE_TOPICS
        + (
            "purchase_approval_todo",
            "buyer_assignment_needed",
            "supplier_decision_needed",
        ),
    ),
    AgentRoleProfile(
        key="outsource_manager",
        label="委外主管",
        title="委外主管常驻会话",
        aliases=frozenset(
            {
                "outsource-manager",
                "outsource_supervisor",
                "outsourcing_manager",
                "production_outsource_manager",
                "entrust_outsource_manager",
            }
        ),
        focus="处理内部委外项目决策、加工商匹配、委外工单和委外批次跟进。",
        boundaries=(
            "委外主管是内部管理视角，不替加工方接单、报价或上报进度。",
            "项目决策、询价发送和工单状态写入必须通过 ERP 接口二次鉴权。",
            "禁止编造委外项目号（E26-xxxx）、工单号（EO-xxxx）、加工商或表格数据；"
            "查询类问题必须走 ERP 委外只读接口，不得用示例或采购侧项目代替。",
            "用户只需提供项目号（E26-xxxx）或模具号（Mxxxx）；不要要求用户提供委外工单号 EO-xxxx。",
        ),
        workbench_layout="outsource_management",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "outsourceManagement": True,
            "warehouseQuery": False,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "outsource_management",
        },
        allowed_skills=frozenset(
            {
                OUTSOURCE_QUERY_SKILL,
                OUTSOURCE_FOLLOWUP_SKILL,
                OUTSOURCE_EXCEPTION_SKILL,
            }
        )
        | OUTSOURCE_ACTION_SKILLS,
        proactive_topics=(
            "outsource_project_decision_needed",
            "processor_inquiry_needed",
            "outsource_delivery_risk",
        ),
    ),
    AgentRoleProfile(
        key="warehouse_user",
        label="仓库人员",
        title="仓库人员常驻会话",
        aliases=frozenset(
            {"warehouse", "warehouse_staff", "warehouse_manager", "entrust_warehouse_user"}
        ),
        focus="处理库存查询、到货、入库、收货异常和仓库侧协同反馈。",
        boundaries=(
            "库存写操作必须走 ERP 仓库接口，当前对话只开放只读库存查询。",
            "不替采购或供应商确认价格和接单。",
        ),
        workbench_layout="warehouse_inventory",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": True,
            "partStatusQuery": True,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "warehouse_inventory",
        },
        allowed_skills=frozenset({WAREHOUSE_QUERY_SKILL, PART_STATUS_QUERY_SKILL, FOLLOWUP_ACTION_SKILL}),
        proactive_topics=("arrival_notice", "inbound_exception", "inventory_check_needed"),
    ),
    AgentRoleProfile(
        key="production_planner",
        label="排产人员",
        title="排产人员常驻会话",
        aliases=frozenset({"production_user", "scheduling_user", "scheduler"}),
        focus="处理排产计划、交期影响、产能协调和生产需求确认。",
        boundaries=(
            "只处理排产计划、生产工单、产能、工序、机台和交期相关事项。",
            "涉及主业务状态写入时必须回到 ERP 权威流程。",
        ),
        workbench_layout="planning_overview",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": False,
            "supplierOrders": False,
            "moldZipUpload": True,
            "workOrderGeneration": True,
            "schedulingQuery": True,
            "schedulingAction": True,
            "partStatusQuery": True,
            "proactiveConversation": True,
            "workbenchLayout": "planning_overview",
        },
        allowed_skills=frozenset({SCHEDULING_QUERY_SKILL, PART_STATUS_QUERY_SKILL}) | SCHEDULING_ACTION_SKILLS,
        proactive_topics=("delivery_risk", "capacity_conflict", "schedule_followup"),
    ),
    AgentRoleProfile(
        key="supplier",
        label="供应商",
        title="供应商常驻会话",
        aliases=frozenset(
            {"supplier_user", "supplier_manager", "entrust_supplier", "entrust_supplier_user"}
        ),
        focus="处理供应商报价、接单、拒单、发货进度更新和交付异常反馈。",
        boundaries=(
            "只能查看和操作 ERP token 绑定供应商可见的任务。",
            "不能查看采购内部比价、其他供应商报价或仓库内部明细。",
        ),
        workbench_layout="supplier_order_board",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": False,
            "supplierOrders": True,
            "proactiveConversation": True,
            "workbenchLayout": "supplier_order_board",
        },
        allowed_skills=frozenset({QUERY_SKILL}) | SUPPLIER_ACTION_SKILLS,
        proactive_topics=(
            "supplier_inquiry_received",
            "award_received",
            "delivery_followup",
            "exception_reply_needed",
        ),
    ),
    AgentRoleProfile(
        key="processor",
        label="加工方",
        title="加工方常驻会话",
        aliases=frozenset({"outsource_processor", "machining_vendor"}),
        focus="处理加工任务、交付进度、异常反馈和外协协同确认。",
        boundaries=(
            "只处理绑定加工方可见任务。",
            "不替采购、仓库或质检写入权威结论。",
        ),
        workbench_layout="processor_task_board",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": False,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "processor_task_board",
        },
        allowed_skills=frozenset({QUERY_SKILL, FOLLOWUP_ACTION_SKILL}),
        proactive_topics=("processor_task_received", "processor_delivery_risk"),
    ),
    AgentRoleProfile(
        key="quality_user",
        label="品质人员",
        title="品质人员常驻会话",
        aliases=frozenset({"quality", "quality_manager", "qc", "qc_user", "inspector"}),
        focus="处理质检、验收、质量异常和质量结果协同。",
        boundaries=(
            "质检结论必须由 ERP 质检接口写入。",
            "不替采购或仓库确认业务完成。",
        ),
        workbench_layout="quality_inspection",
        capabilities={
            "designUpload": False,
            "approvalProfile": None,
            "buyerTasks": False,
            "warehouseQuery": False,
            "partStatusQuery": True,
            "supplierOrders": False,
            "proactiveConversation": True,
            "workbenchLayout": "quality_inspection",
        },
        allowed_skills=frozenset({QUERY_SKILL, PART_STATUS_QUERY_SKILL, FOLLOWUP_ACTION_SKILL}),
        proactive_topics=("quality_inspection_todo", "quality_exception"),
    ),
)

# 快速查找表：canonical key -> profile。
ROLE_PROFILE_BY_KEY = {profile.key: profile for profile in ROLE_PROFILES}

# 别名查找表：历史 roleKey/URL 参数/旧称 -> canonical key。
ROLE_PROFILE_ALIASES = {
    alias: profile.key
    for profile in ROLE_PROFILES
    for alias in profile.aliases
}
ROLE_PROFILE_ALIASES.update({profile.key: profile.key for profile in ROLE_PROFILES})

# actor_role 是接口层的粗角色，不能直接等同 ERP 角色；这里只做兜底映射。
ACTOR_ROLE_ALIASES = {
    "buyer": "purchase_user",
    "purchaser": "purchase_user",
    "supplier": "supplier",
    "warehouse": "warehouse_user",
    "user": "",
    "admin": "",
    "dev": "",
}


def normalize_role_profile_key(value: Any) -> str:
    """把任意角色输入规范成 canonical role key。

    这里兼容 ERP roleKey、URL query 里的 roleResident/aiRole，以及历史别名。
    """
    normalized = str(value or "").strip().lower()
    return ROLE_PROFILE_ALIASES.get(normalized, normalized)


def role_profile_for_key(value: Any) -> AgentRoleProfile | None:
    """按 key 或别名取角色画像；取不到表示当前角色没有后端画像。"""
    key = normalize_role_profile_key(value)
    return ROLE_PROFILE_BY_KEY.get(key)


def active_role_key_from_state(
    state: dict[str, Any],
    *,
    actor_role: str | None = None,
) -> str:
    """从会话 state 中解析当前 activeRole。

    优先级从强到弱：
    1. activeRole / activeRoleKey：当前会话已经明确设置的角色。
    2. roleResidentKey：角色常驻/待办会话入口。
    3. roleContextKey：个人长期对话携带的角色上下文。
    4. agent_profile：历史兼容字段。
    5. actor_role：接口层粗角色兜底。
    """
    for key in (
        "activeRole",
        "activeRoleKey",
        "roleResidentKey",
        "roleContextKey",
        "agent_profile",
    ):
        value = state.get(key)
        if isinstance(value, dict):
            value = value.get("key")
        profile = role_profile_for_key(value)
        if profile is not None:
            return profile.key
    actor_key = ACTOR_ROLE_ALIASES.get(str(actor_role or "").strip().lower(), actor_role or "")
    profile = role_profile_for_key(actor_key)
    return profile.key if profile is not None else ""


def resolve_active_role_profile(
    state: dict[str, Any],
    *,
    actor_role: str | None = None,
) -> AgentRoleProfile | None:
    """返回当前会话最终使用的角色画像。"""
    return role_profile_for_key(active_role_key_from_state(state, actor_role=actor_role))


def role_profile_payload(profile: AgentRoleProfile | str | None) -> dict[str, Any] | None:
    """生成可下发到前端和会话 state 的角色画像快照。"""
    resolved = role_profile_for_key(profile) if isinstance(profile, str) else profile
    if resolved is None:
        return None
    exposed_skills = resolved.allowed_skills | ALWAYS_AVAILABLE_QUERY_SKILLS
    return {
        "key": resolved.key,
        "label": resolved.label,
        "title": resolved.title,
        "focus": resolved.focus,
        "boundaries": list(resolved.boundaries),
        "workbenchLayout": resolved.workbench_layout,
        "capabilities": deepcopy(resolved.capabilities),
        "allowedSkills": sorted(exposed_skills),
        "proactiveTopics": list(resolved.proactive_topics),
        "templateVersion": TEMPLATE_VERSION,
    }


def role_state_payload(role_key: str, *, source: str = "role_profile") -> dict[str, Any]:
    """生成写入 session.state 的角色运行字段。

    新建角色会话、常驻会话、后台主动消息都会使用这个结构，确保前端和
    AgentService 看到同一套 activeRole/capabilities/allowedSkills。
    """
    profile = role_profile_for_key(role_key)
    payload = role_profile_payload(profile)
    if profile is None or payload is None:
        return {}
    return {
        "activeRole": {
            "key": profile.key,
            "label": profile.label,
            "source": source,
            "templateVersion": TEMPLATE_VERSION,
        },
        "roleProfile": payload,
        "roleCapabilities": deepcopy(profile.capabilities),
        "allowedSkills": sorted(profile.allowed_skills | ALWAYS_AVAILABLE_QUERY_SKILLS),
        "proactiveTopics": list(profile.proactive_topics),
    }


def role_capability(
    profile: AgentRoleProfile | None,
    key: str,
    default: Any = None,
) -> Any:
    """读取单个前端能力开关。"""
    if profile is None:
        return default
    return profile.capabilities.get(key, default)


def allowed_procurement_action_names(profile: AgentRoleProfile | None) -> set[str]:
    """提取采购 action 工具允许的 skillName 枚举值。"""
    if profile is None:
        return set()
    names: set[str] = set()
    for skill in profile.allowed_skills:
        if skill.startswith(PROCUREMENT_ACTION_PREFIX):
            names.add(skill.removeprefix(PROCUREMENT_ACTION_PREFIX))
    return names


def allowed_outsource_action_names(profile: AgentRoleProfile | None) -> set[str]:
    """提取委外 action 工具允许的 skillName 枚举值。"""
    if profile is None:
        return set()
    names: set[str] = set()
    for skill in profile.allowed_skills:
        if skill.startswith(OUTSOURCE_ACTION_PREFIX):
            names.add(skill.removeprefix(OUTSOURCE_ACTION_PREFIX))
    return names


def allowed_scheduling_action_names(profile: AgentRoleProfile | None) -> set[str]:
    """提取排产 action 工具允许的 action 枚举值。"""
    if profile is None:
        return set()
    names: set[str] = set()
    for skill in profile.allowed_skills:
        if skill.startswith(SCHEDULING_ACTION_PREFIX):
            names.add(skill.removeprefix(SCHEDULING_ACTION_PREFIX))
    return names


def is_skill_allowed(profile: AgentRoleProfile | None, skill_name: str | None) -> bool:
    """执行前的最后一道角色工具白名单检查。"""
    if profile is None or not skill_name:
        return True
    if skill_name.startswith(SCHEDULING_ACTION_PREFIX):
        return skill_name in profile.allowed_skills
    if skill_name.startswith(OUTSOURCE_ACTION_PREFIX):
        return skill_name in profile.allowed_skills
    if skill_name.startswith(PROCUREMENT_ACTION_PREFIX):
        return skill_name in profile.allowed_skills
    return skill_name in profile.allowed_skills


def filtered_skill_tools(
    tools: list[dict[str, Any]],
    profile: AgentRoleProfile | None,
) -> list[dict[str, Any]]:
    """按当前角色裁剪 LLM 可见工具。

    对 action 型工具不仅会过滤整个工具，还会缩小参数 enum，避免模型看到
    当前角色不能执行的动作。
    """
    if profile is None:
        return [deepcopy(tool) for tool in tools]
    next_tools: list[dict[str, Any]] = []
    allowed_actions = allowed_procurement_action_names(profile)
    allowed_outsource_actions = allowed_outsource_action_names(profile)
    allowed_scheduling_actions = allowed_scheduling_action_names(profile)
    for tool in tools:
        copied = deepcopy(tool)
        function = copied.get("function") if isinstance(copied.get("function"), dict) else {}
        name = function.get("name")
        if name == "procurement_action":
            if not allowed_actions:
                continue
            skill_property = (
                function.get("parameters", {})
                .get("properties", {})
                .get("skillName", {})
            )
            enum_values = skill_property.get("enum")
            if isinstance(enum_values, list):
                filtered_enum = [value for value in enum_values if value in allowed_actions]
                if not filtered_enum:
                    continue
                skill_property["enum"] = filtered_enum
            function["description"] = (
                f"{function.get('description', '')} 当前 activeRole={profile.key}，"
                f"只允许：{', '.join(sorted(allowed_actions))}。"
            )
            next_tools.append(copied)
            continue
        if name == "outsource_action":
            if not allowed_outsource_actions:
                continue
            skill_property = (
                function.get("parameters", {})
                .get("properties", {})
                .get("skillName", {})
            )
            enum_values = skill_property.get("enum")
            if isinstance(enum_values, list):
                filtered_enum = [value for value in enum_values if value in allowed_outsource_actions]
                if not filtered_enum:
                    continue
                skill_property["enum"] = filtered_enum
            function["description"] = (
                f"{function.get('description', '')} 当前 activeRole={profile.key}，"
                f"只允许：{', '.join(sorted(allowed_outsource_actions))}。"
            )
            next_tools.append(copied)
            continue
        if name == "scheduling_action":
            if not allowed_scheduling_actions:
                continue
            action_property = (
                function.get("parameters", {})
                .get("properties", {})
                .get("action", {})
            )
            enum_values = action_property.get("enum")
            if isinstance(enum_values, list):
                filtered_enum = [value for value in enum_values if value in allowed_scheduling_actions]
                if not filtered_enum:
                    continue
                action_property["enum"] = filtered_enum
            function["description"] = (
                f"{function.get('description', '')} activeRole={profile.key}; "
                f"allowed actions: {', '.join(sorted(allowed_scheduling_actions))}."
            )
            next_tools.append(copied)
            continue
        if isinstance(name, str) and (
            name in profile.allowed_skills or name in ALWAYS_AVAILABLE_QUERY_SKILLS
        ):
            next_tools.append(copied)
    return next_tools


def build_agent_system_prompt(
    *,
    base_prompt: str,
    state: dict[str, Any],
    actor_role: str | None = None,
    fallback_title: str | None = None,
) -> str:
    """把角色画像拼进最终 system prompt。

    base_prompt 是通用 Agent 行为要求；本函数补充当前 activeRole 的职责、
    前端能力、可用 tools 和权限边界。
    """
    profile = resolve_active_role_profile(state, actor_role=actor_role)
    if profile is None:
        role_key = str(
            state.get("roleResidentKey")
            or state.get("roleContextKey")
            or state.get("agent_profile")
            or ""
        ).strip()
        if not role_key:
            return base_prompt
        role_label = str(
            state.get("roleResidentLabel") or state.get("roleContextLabel") or role_key
        ).strip()
        role_title = str(
            state.get("roleResidentTitle")
            or state.get("roleContextTitle")
            or fallback_title
            or role_label
        ).strip()
        return (
            f"{base_prompt}\n"
            f"当前会话角色上下文：{role_title}。\n"
            f"角色职责：{role_label}：按当前角色职责回答。\n"
            "回答时保持通用对话框体验，但要提醒权限边界；不要假装用户拥有其他角色的数据或操作权限。"
        )

    capability_labels: list[str] = []
    for key, enabled in profile.capabilities.items():
        if key == "workbenchLayout":
            continue
        if enabled is True:
            capability_labels.append(key)
        elif enabled not in (False, None, ""):
            capability_labels.append(f"{key}={enabled}")
    capabilities = ", ".join(capability_labels) or "仅通用对话"
    allowed_skills = ", ".join(sorted(profile.allowed_skills)) or "无工具"
    boundaries = "\n".join(f"- {item}" for item in profile.boundaries)
    return (
        f"{base_prompt}\n"
        f"当前 activeRole：{profile.key}（{profile.label}）。\n"
        f"角色模板版本：{TEMPLATE_VERSION}。\n"
        f"角色职责：{profile.focus}\n"
        f"工作台布局：{profile.workbench_layout}。\n"
        f"前端能力：{capabilities}。\n"
        f"当前可用 skills：{allowed_skills}。\n"
        f"权限边界：\n{boundaries}\n"
        "回答时必须按当前 activeRole 组织信息；一次回复只扮演这一个角色。"
        "不要混合其他角色的视角，不要声称可以访问或操作未授权数据。"
        "不要把内部 skills、数据域或可查询表描述成用户可见的“库”；"
        "用户问“有哪些库/当前有哪些库”时，“库”默认指 ERP 仓库库存里的仓库。"
        "涉及写操作时，必须要求真实业务 ID，并说明最终以 ERP 鉴权和 ERP 状态为准。"
    )
