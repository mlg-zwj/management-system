"""聊天和采购工作流的 Agent 编排服务。

Agent 负责判断用户消息是普通聊天还是采购意图，记录会话事件，
在长流程需要用户输入时暂停，并从已保存的工作流状态继续执行。
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel

from backend.app.agent.policy import (
    CAPABILITY_CHAT,
    policy_for_role,
)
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
from backend.app.agent.routing import message_preflight
from backend.app.agent.routing import skill_router
from backend.app.agent.routing import skill_execution
from backend.app.agent.routing import tool_calls as skill_tool_calls
from backend.app.agent.skills import (
    apply_account_permission_change,
    read_procurement_approval_context,
    read_purchase_approval_context,
    run_erp_context_skill,
    run_outsource_action_sequence,
    run_outsource_action_skill,
    run_outsource_exception_skill,
    run_outsource_followup_skill,
    run_outsource_query_skill,
    run_part_status_query_skill,
    run_account_permission_query_skill,
    run_procurement_approval_action,
    run_procurement_approval_query,
    run_procurement_action_skill,
    run_procurement_query_skill,
    run_purchase_approval_action,
    run_purchase_approval_query,
    run_scheduling_query_skill,
    run_warehouse_query_skill,
)
from backend.app.agent.skills.outsource_l1_router import (
    classify_outsource_l1,
    is_outsource_query_repeat_request,
    route_outsource_manager_message,
)
from backend.app.agent.skills.scheduling_action import run_scheduling_action_skill
from backend.app.config.settings import get_settings
from backend.app.core.tracing import new_trace_id
from backend.app.db.session import async_session_factory
from backend.app.events import EventBus, EventLayer, StandardEvent
from backend.app.llm import LLMAdapter, LLMRequest
from backend.app.modules.account.adapters import permission_intent as account_permission_intent
from backend.app.modules.account.handlers import permission as account_permission_handler
from backend.app.modules.part_status.adapters import query_intent as part_status_query_intent
from backend.app.modules.part_status.adapters import (
    query_presentation as part_status_query_presentation,
)
from backend.app.modules.part_status.handlers import (
    conversation_query as part_status_conversation_query,
)
from backend.app.modules.procurement.adapters import (
    conversation_workflow as procurement_conversation_workflow,
)
from backend.app.modules.procurement.adapters import approval_payloads
from backend.app.modules.procurement.adapters import approval_presentation
from backend.app.modules.procurement.adapters import query_intent as procurement_query_intent
from backend.app.modules.procurement.adapters.query_presentation import (
    procurement_query_presentation,
)
from backend.app.modules.procurement.handlers import (
    approval_conversation,
    approval_entry,
    conversation_actions,
    conversation_query,
    conversation_workflow_edges,
    conversation_workflow_runtime,
    design_import,
    supplier_followup_notifications,
    supplier_order_query,
    supplier_sessions,
)
from backend.app.modules.outsource.adapters import query_intent as outsource_query_intent
from backend.app.modules.outsource.adapters import action_payloads as outsource_action_payloads
from backend.app.modules.outsource.handlers import actions as outsource_action_handler
from backend.app.modules.outsource.handlers import query as outsource_query_handler
from backend.app.modules.scheduling.adapters import query_intent as scheduling_query_intent
from backend.app.modules.scheduling.adapters import action_payloads as scheduling_action_payloads
from backend.app.modules.scheduling.handlers import actions as scheduling_action_handler
from backend.app.modules.scheduling.handlers import preplan_interactions as scheduling_interaction_handler
from backend.app.modules.scheduling.handlers import query as scheduling_query_handler
from backend.app.modules.warehouse.adapters import query_intent as warehouse_query_intent
from backend.app.modules.warehouse.adapters import query_presentation as warehouse_query_presentation
from backend.app.modules.warehouse.adapters import query_routing as warehouse_query_routing
from backend.app.modules.warehouse.handlers import conversation_query as warehouse_conversation_query
from backend.app.services.session_state import SessionSnapshot, SessionStateService

UTC = timezone.utc
DESIGN_MANAGER_APPROVAL_PROFILE = "design_manager_approval"
PURCHASE_MANAGER_APPROVAL_PROFILE = "purchase_manager_approval"
DESIGN_ORDER_TRANSFER_STATE_KEY = "design_order_transfer"
PURCHASE_MANAGER_APPROVAL_STATE_KEY = "purchase_manager_approval"
PROCUREMENT_KEYWORDS = procurement_query_intent.PROCUREMENT_KEYWORDS
PROCUREMENT_CODE_RE = procurement_query_intent.PROCUREMENT_CODE_RE
COMPLETE_MOLD_CODE_RE = re.compile(
    r"^M[A-Za-z0-9]+(?:[-_.][A-Za-z]+\d+)+$",
    re.I,
)
INCOMPLETE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{4,}(?:[-_.][A-Za-z]*)?(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_NAMES = warehouse_query_intent.WAREHOUSE_NAMES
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
WAREHOUSE_CONTEXT_STATE_KEY = "warehouse_query_context"
ACCOUNT_PERMISSION_CONTEXT_STATE_KEY = "account_permission_query_context"
SCHEDULING_QUERY_KEYWORDS = scheduling_query_intent.SCHEDULING_QUERY_KEYWORDS
SCHEDULING_ORDER_CODE_RE = scheduling_query_intent.SCHEDULING_ORDER_CODE_RE
SCHEDULING_FULL_PART_CODE_RE = scheduling_query_intent.SCHEDULING_FULL_PART_CODE_RE
PRODUCTION_PLANNER_CONTEXT_MARKERS = (
    "排产",
    "生产计划",
    "production_planner",
    "scheduling_user",
    "scheduler",
)
PROCUREMENT_FILE_EXTENSIONS = procurement_query_intent.PROCUREMENT_FILE_EXTENSIONS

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


class AgentMessageResponse(BaseModel):
    """Agent 单轮处理后返回给前端的 HTTP 响应结构。"""

    session_id: str
    decision: str
    assistant_message: str
    status: str


class AttachmentRef(BaseModel):
    """前端提供的会话已上传文件引用。"""

    file_id: str | None = None
    relative_path: str | None = None
    original_filename: str | None = None


@dataclass(slots=True)
class SkillRoutingDecision:
    """LLM tool routing result for one user turn."""

    skill_name: str | None = None
    query: str | None = None
    payload: dict[str, Any] | None = None
    source: str = "none"
    error: str | None = None


@dataclass(slots=True)
class AgentService:
    """协调会话状态、事件发布、LLM 调用和工作流执行。"""

    session_state: SessionStateService
    event_bus: EventBus
    llm: LLMAdapter | None = None

    async def handle_message(
        self,
        *,
        session_id: str,
        content: str,
        display_content: str | None = None,
        trace_id: str | None = None,
        attachments: list[AttachmentRef] | None = None,
        bearer_token: str | None = None,
        actor_role: str | None = None,
        active_role_key: str | None = None,
    ) -> AgentMessageResponse:
        """追加用户消息、路由意图，并返回助手响应。"""

        trace_id = trace_id or new_trace_id()
        snapshot = await self.session_state.get_session(session_id)
        policy = policy_for_role(actor_role or "dev")
        clean_content = content.strip()
        if not clean_content:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="reject_empty",
                assistant_message="消息不能为空。",
                status=str(snapshot.state.get("status") or "created"),
            )

        await self._append_message(
            snapshot=snapshot,
            role="user",
            content=(display_content or "").strip() or clean_content,
            trace_id=trace_id,
            event_type="message.user.created",
            attachments=attachments or [],
        )
        snapshot = await self.session_state.get_session(session_id)
        snapshot = await self._ensure_explicit_active_role(snapshot, active_role_key)
        if not policy.allows(CAPABILITY_CHAT):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.chat",
                assistant_message="当前角色没有对话权限，请联系管理员调整账号角色。",
                status=str(snapshot.state.get("status") or "created"),
            )

        active_role = self._active_role_profile(snapshot, actor_role)
        active_role_key = active_role.key if active_role is not None else None
        preflight = await message_preflight.resolve_role_preflight(
            snapshot=snapshot,
            trace_id=trace_id,
            clean_content=clean_content,
            active_role_key=active_role_key,
            actor_role=actor_role,
            bearer_token=bearer_token,
            deps=self._message_preflight_dependencies(),
        )
        if preflight.response is not None:
            return preflight.response
        if preflight.skill_decision is not None:
            skill_decision = preflight.skill_decision
        else:
            skill_decision = await self._route_skill_with_llm(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                active_role_key=active_role_key,
                actor_role=actor_role,
            )
        return await skill_execution.execute_skill_decision(
            snapshot=snapshot,
            trace_id=trace_id,
            clean_content=clean_content,
            bearer_token=bearer_token,
            actor_role=actor_role,
            active_role_key=active_role_key,
            active_role=active_role,
            policy=policy,
            skill_decision=skill_decision,
            deps=self._skill_execution_dependencies(),
        )

    def _procurement_workflow_runtime_dependencies(
        self,
    ) -> conversation_workflow_runtime.ProcurementConversationWorkflowRuntimeDependencies:
        return conversation_workflow_runtime.ProcurementConversationWorkflowRuntimeDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            append_message=self._append_message,
            get_settings=get_settings,
            resolve_procurement_attachment=self._resolve_procurement_attachment,
            publish_purchase_order_from_file=self._publish_local_purchase_order_from_file,
            notify_supplier_resident_sessions=self._notify_supplier_resident_sessions,
            supplier_inquiry_service_factory=self._procurement_supplier_inquiry_service,
            send_supplier_inquiry=self._send_supplier_inquiry,
            procurement_token=self._procurement_token,
            procurement_receive_site_options=self._procurement_receive_site_options,
            procurement_failure_message=self._procurement_failure_message,
            compact_procurement_result=self._compact_procurement_result,
            procurement_success_message=self._procurement_success_message,
            local_purchase_order_message=self._local_purchase_order_message,
            supplier_inquiry_payload=self._supplier_inquiry_payload,
            supplier_reply_message=self._supplier_reply_message,
            normalize_supplier_response_for_resume=self._normalize_supplier_response_for_resume,
            supplier_range_from_content=self._supplier_range_from_content,
            supplier_category_from_content=self._supplier_category_from_content,
            list_dicts=self._list_dicts,
        )

    def _procurement_conversation_query_dependencies(
        self,
    ) -> conversation_query.ProcurementConversationQueryDependencies:
        return conversation_query.ProcurementConversationQueryDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_query_skill=run_procurement_query_skill,
            extract_procurement_query=self._extract_procurement_query,
            procurement_detail_query_missing_explicit_order_no=(
                self._procurement_detail_query_missing_explicit_order_no
            ),
            resolve_procurement_followup_query=self._resolve_procurement_followup_query,
            procurement_query_context_patch=self._procurement_query_context_patch,
            procurement_query_widgets=self._procurement_query_widgets,
            procurement_query_message=self._procurement_query_message,
            procurement_query_ui_actions=self._procurement_query_ui_actions,
        )

    def _procurement_conversation_action_dependencies(
        self,
    ) -> conversation_actions.ProcurementConversationActionDependencies:
        return conversation_actions.ProcurementConversationActionDependencies(
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_erp_context_skill=run_erp_context_skill,
            run_action_skill=run_procurement_action_skill,
            notify_supplier_followup_request=self._notify_supplier_followup_request,
            procurement_action_message=self._procurement_action_message,
            procurement_action_ui_actions=self._procurement_action_ui_actions,
        )

    def _warehouse_conversation_query_dependencies(
        self,
    ) -> warehouse_conversation_query.WarehouseConversationQueryDependencies:
        return warehouse_conversation_query.WarehouseConversationQueryDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_query_skill=run_warehouse_query_skill,
            warehouse_decision_from_context=self._warehouse_decision_from_context,
            normalize_warehouse_name=self._normalize_warehouse_name,
            extract_warehouse_name=self._extract_warehouse_name,
            extract_warehouse_mold_no=self._extract_warehouse_mold_no,
            extract_warehouse_item_code=self._extract_warehouse_item_code,
            warehouse_incomplete_code_parts=self._warehouse_incomplete_code_parts,
            incomplete_code_message=self._incomplete_code_message,
            warehouse_context=self._warehouse_context,
            warehouse_result_matches=self._warehouse_result_matches,
            warehouse_query_message=self._warehouse_query_message,
            warehouse_query_ui_actions=self._warehouse_query_ui_actions,
            warehouse_query_widgets=self._warehouse_query_widgets,
            warehouse_matched_warehouses_interaction=(
                self._warehouse_matched_warehouses_interaction
            ),
            context_state_key=WAREHOUSE_CONTEXT_STATE_KEY,
        )

    def _part_status_conversation_query_dependencies(
        self,
    ) -> part_status_conversation_query.PartStatusConversationQueryDependencies:
        return part_status_conversation_query.PartStatusConversationQueryDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_query_skill=run_part_status_query_skill,
        )

    def _account_permission_dependencies(
        self,
    ) -> account_permission_handler.AccountPermissionDependencies:
        return account_permission_handler.AccountPermissionDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            new_trace_id=new_trace_id,
            procurement_token=self._procurement_token,
            run_query_skill=run_account_permission_query_skill,
            apply_permission_change=apply_account_permission_change,
            context_state_key=ACCOUNT_PERMISSION_CONTEXT_STATE_KEY,
        )

    def _outsource_query_dependencies(self) -> outsource_query_handler.OutsourceQueryDependencies:
        return outsource_query_handler.OutsourceQueryDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_query_skill=run_outsource_query_skill,
            run_followup_skill=run_outsource_followup_skill,
            run_exception_skill=run_outsource_exception_skill,
        )

    def _outsource_action_dependencies(self) -> outsource_action_handler.OutsourceActionDependencies:
        return outsource_action_handler.OutsourceActionDependencies(
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_action_skill=run_outsource_action_skill,
            run_action_sequence=run_outsource_action_sequence,
        )

    def _scheduling_query_dependencies(self) -> scheduling_query_handler.SchedulingQueryDependencies:
        return scheduling_query_handler.SchedulingQueryDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            procurement_token=self._procurement_token,
            run_query_skill=run_scheduling_query_skill,
            infer_query_intent=self._infer_scheduling_query_intent,
            scheduling_context=self._scheduling_context,
        )

    def _scheduling_action_dependencies(self) -> scheduling_action_handler.SchedulingActionDependencies:
        return scheduling_action_handler.SchedulingActionDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            get_settings=get_settings,
            run_action_skill=run_scheduling_action_skill,
            can_run_action=self._can_run_scheduling_action,
        )

    def _scheduling_interaction_dependencies(
        self,
    ) -> scheduling_interaction_handler.SchedulingInteractionDependencies:
        return scheduling_interaction_handler.SchedulingInteractionDependencies(
            assistant_only=self._assistant_only,
            query_scheduling_status=self._query_scheduling_status,
            action_deps=self._scheduling_action_dependencies(),
        )

    def _skill_router_dependencies(self) -> skill_router.SkillRouterDependencies:
        return skill_router.SkillRouterDependencies(
            llm=getattr(self, "llm", None),
            publish=self._publish,
            next_turn_id=self._next_turn_id,
            decision_factory=SkillRoutingDecision,
            explicit_procurement_followup_action_route=(
                self._explicit_procurement_followup_action_route
            ),
            can_use_warehouse_query=self._can_use_warehouse_query,
            fallback_warehouse_skill_route=self._fallback_warehouse_skill_route,
            fallback_part_status_skill_route=self._fallback_part_status_skill_route,
            fallback_account_permission_skill_route=(
                self._fallback_account_permission_skill_route
            ),
            fallback_has_procurement_query_intent=self._fallback_has_procurement_query_intent,
            extract_procurement_query=self._extract_procurement_query,
            fallback_has_scheduling_query_intent=self._fallback_has_scheduling_query_intent,
            infer_scheduling_query_intent=self._infer_scheduling_query_intent,
            extract_warehouse_mold_no=self._extract_warehouse_mold_no,
            is_bare_warehouse_mold_no=self._is_bare_warehouse_mold_no,
            route_outsource_manager_message=route_outsource_manager_message,
            extract_outsource_query=self._extract_outsource_query,
            extract_outsource_project_no=outsource_action_payloads.extract_project_no,
            production_planner_should_query_scheduling=(
                scheduling_query_intent.production_planner_should_query_scheduling
            ),
            decision_from_tool_calls=self._decision_from_tool_calls,
            can_use_skill=self._can_use_skill,
        )

    def _skill_execution_dependencies(self) -> skill_execution.SkillExecutionDependencies:
        return skill_execution.SkillExecutionDependencies(
            can_use_skill=self._can_use_skill,
            assistant_only=self._assistant_only,
            role_skill_denied_message=self._role_skill_denied_message,
            can_use_warehouse_query=self._can_use_warehouse_query,
            query_part_status=self._query_part_status,
            query_account_permission=self._query_account_permission,
            query_warehouse_inventory=self._query_warehouse_inventory,
            query_outsource_status=self._query_outsource_status,
            run_outsource_followup=self._run_outsource_followup,
            run_outsource_exception=self._run_outsource_exception,
            run_outsource_action=self._run_outsource_action,
            query_scheduling_status=self._query_scheduling_status,
            scheduling_action_confirmation=self._scheduling_action_confirmation,
            scheduling_action_type_for_skill=self._scheduling_action_type_for_skill,
            query_procurement_status=self._query_procurement_status,
            run_procurement_action=self._run_procurement_action,
            has_procurement_intent=self._has_procurement_intent,
            chat_with_llm=self._chat_with_llm,
            is_outsource_query_repeat_request=is_outsource_query_repeat_request,
            resolve_outsource_repeat_question=self._resolve_outsource_repeat_question,
        )

    def _message_preflight_dependencies(
        self,
    ) -> message_preflight.MessagePreflightDependencies:
        return message_preflight.MessagePreflightDependencies(
            assistant_only=self._assistant_only,
            run_scheduling_action_from_pending=self._run_scheduling_action_from_pending,
            scheduling_action_confirmation_from_text=(
                self._scheduling_action_confirmation_from_text
            ),
            query_scheduling_status=self._query_scheduling_status,
            scheduling_context=self._scheduling_context,
            infer_scheduling_query_intent=self._infer_scheduling_query_intent,
            scheduling_is_text_confirmation=scheduling_query_intent.is_scheduling_text_confirmation,
            scheduling_should_write=(
                scheduling_query_intent.production_planner_should_write_scheduling
            ),
            scheduling_should_query=(
                scheduling_query_intent.production_planner_should_query_scheduling
            ),
            scheduling_should_continue=(
                scheduling_query_intent.production_planner_should_continue_scheduling
            ),
            scheduling_filters_from_text=scheduling_query_intent.scheduling_filters_from_text,
            scheduling_extract_part_no=scheduling_query_intent.extract_scheduling_part_no,
            route_outsource_manager_message=route_outsource_manager_message,
            should_rerun_outsource_query=self._should_rerun_outsource_query,
            resolve_outsource_repeat_question=self._resolve_outsource_repeat_question,
            query_outsource_status=self._query_outsource_status,
            chat_with_llm=self._chat_with_llm,
            extract_outsource_query=self._extract_outsource_query,
            extract_outsource_project_no=outsource_action_payloads.extract_project_no,
            decision_factory=SkillRoutingDecision,
        )

    async def _publish_local_purchase_order_from_file(self, **kwargs: Any) -> dict[str, Any]:
        return await conversation_workflow_edges.publish_local_purchase_order_from_file(
            **kwargs,
        )

    def _procurement_supplier_inquiry_service(self) -> Any:
        return conversation_workflow_edges.procurement_supplier_inquiry_service()

    async def _run_procurement_workflow(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        attachments: list[AttachmentRef],
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await conversation_workflow_runtime.run_procurement_workflow(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            attachments=attachments,
            bearer_token=bearer_token,
            deps=self._procurement_workflow_runtime_dependencies(),
        )

    async def _notify_supplier_resident_sessions(
        self,
        *,
        assignments: Any,
        trace_id: str,
    ) -> None:
        _ = trace_id
        await supplier_sessions.notify_supplier_resident_orders(
            session_state=self.session_state,
            event_store=self.event_bus,
            assignments=assignments,
        )

    async def _notify_supplier_followup_request(
        self,
        *,
        action_payload: dict[str, Any],
        result: dict[str, Any],
        trace_id: str,
    ) -> None:
        supplier_orders = supplier_order_query.SupplierOrderQuery(async_session_factory)
        await supplier_followup_notifications.notify_supplier_followup_request(
            action_payload=action_payload,
            result=result,
            trace_id=trace_id,
            session_state=self.session_state,
            get_supplier_order_by_id=supplier_orders.get_supplier_order_by_id,
            publish=self._publish,
        )

    async def _query_procurement_status(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        actor_role: str | None,
        routed_query: str | None = None,
        routed_payload: dict[str, Any] | None = None,
    ) -> AgentMessageResponse:
        return await conversation_query.handle_procurement_query(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            actor_role=actor_role,
            routed_query=routed_query,
            routed_payload=routed_payload,
            deps=self._procurement_conversation_query_dependencies(),
        )

    async def _query_part_status(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
        return await part_status_conversation_query.handle_part_status_query(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            payload=payload,
            deps=self._part_status_conversation_query_dependencies(),
        )

    async def _query_warehouse_inventory(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        payload: dict[str, Any],
        skill_name: str = "warehouse_query",
    ) -> AgentMessageResponse:
        return await warehouse_conversation_query.handle_warehouse_query(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            payload=payload,
            skill_name=skill_name,
            deps=self._warehouse_conversation_query_dependencies(),
        )

    async def _query_account_permission(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
        return await account_permission_handler.handle_account_permission_query(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            payload=payload,
            deps=self._account_permission_dependencies(),
        )

    async def submit_account_permission_apply(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        return await account_permission_handler.submit_account_permission_apply(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            deps=self._account_permission_dependencies(),
        )

    async def _query_outsource_status(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        routed_query: str | None = None,
    ) -> AgentMessageResponse:
        return await outsource_query_handler.query_outsource_status(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            routed_query=routed_query,
            deps=self._outsource_query_dependencies(),
        )

    async def _run_outsource_followup(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        routed_query: str | None = None,
    ) -> AgentMessageResponse:
        return await outsource_query_handler.run_outsource_followup(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            routed_query=routed_query,
            deps=self._outsource_query_dependencies(),
        )

    async def _run_outsource_exception(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        routed_query: str | None = None,
    ) -> AgentMessageResponse:
        return await outsource_query_handler.run_outsource_exception(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            routed_query=routed_query,
            deps=self._outsource_query_dependencies(),
        )

    async def _run_outsource_action(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        skill_name: str,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
        return await outsource_action_handler.run_outsource_action(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            skill_name=skill_name,
            payload=payload,
            deps=self._outsource_action_dependencies(),
        )

    async def _query_scheduling_status(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        routed_query: str | None = None,
        routed_payload: dict[str, Any] | None = None,
    ) -> AgentMessageResponse:
        return await scheduling_query_handler.query_scheduling_status(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            routed_query=routed_query,
            routed_payload=routed_payload,
            deps=self._scheduling_query_dependencies(),
        )

    async def submit_scheduling_interaction(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None = None,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        return await scheduling_interaction_handler.submit_scheduling_interaction(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            deps=self._scheduling_interaction_dependencies(),
        )

    async def _handle_scheduling_action_interaction(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
        return await scheduling_action_handler.handle_scheduling_action_interaction(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            payload=payload,
            deps=self._scheduling_action_dependencies(),
        )

    async def _scheduling_action_confirmation_from_text(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
    ) -> AgentMessageResponse:
        return await scheduling_action_handler.scheduling_action_confirmation_from_text(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            deps=self._scheduling_action_dependencies(),
        )

    async def _run_scheduling_action_from_pending(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        pending: dict[str, Any],
        content: str,
    ) -> AgentMessageResponse:
        return await scheduling_action_handler.run_scheduling_action_from_pending(
            snapshot=snapshot,
            trace_id=trace_id,
            pending=pending,
            content=content,
            deps=self._scheduling_action_dependencies(),
        )

    async def _scheduling_action_confirmation(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        action_type: str,
        action: str,
        values: dict[str, Any],
        reason: str,
    ) -> AgentMessageResponse:
        return await scheduling_action_handler.scheduling_action_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
            reason=reason,
            deps=self._scheduling_action_dependencies(),
        )

    async def _run_confirmed_scheduling_action(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        action_type: str,
        action: str,
        values: dict[str, Any],
    ) -> AgentMessageResponse:
        return await scheduling_action_handler.run_confirmed_scheduling_action(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
            deps=self._scheduling_action_dependencies(),
        )

    async def _run_procurement_action(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        skill_name: str,
        payload: dict[str, Any],
        active_role_key: str | None = None,
    ) -> AgentMessageResponse:
        return await conversation_actions.handle_procurement_action(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            bearer_token=bearer_token,
            skill_name=skill_name,
            payload=payload,
            active_role_key=active_role_key,
            deps=self._procurement_conversation_action_dependencies(),
        )

    def _resolve_procurement_followup_query(
        self,
        snapshot: SessionSnapshot,
        content: str,
        query: str,
    ) -> str:
        return procurement_query_intent.resolve_procurement_followup_query(
            snapshot.state,
            content,
            query,
        )

    def _is_procurement_order_list_request(self, content: str) -> bool:
        return procurement_query_intent.is_procurement_order_list_request(content)

    def _is_procurement_followup_query(self, content: str, query: str) -> bool:
        return procurement_query_intent.is_procurement_followup_query(content, query)

    def _procurement_detail_query_missing_explicit_order_no(
        self,
        content: str,
        query: str,
    ) -> bool:
        return procurement_query_intent.detail_query_missing_explicit_order_no(content, query)

    def _procurement_user_supplied_order_code(self, content: str, query: str) -> bool:
        return procurement_query_intent.user_supplied_order_code(content, query)

    def _has_procurement_query_action(self, content: str) -> bool:
        return procurement_query_intent.has_procurement_query_action(content)

    def _procurement_detail_content_requested(self, content: str) -> bool:
        return procurement_query_intent.detail_content_requested(content)

    def _procurement_delivery_content_requested(self, content: str) -> bool:
        return procurement_query_intent.delivery_content_requested(content)

    def _procurement_arrival_content_requested(self, content: str) -> bool:
        return procurement_query_intent.arrival_content_requested(content)

    def _procurement_inbound_content_requested(self, content: str) -> bool:
        return procurement_query_intent.inbound_content_requested(content)

    def _procurement_query_question(self, result: dict[str, Any]) -> str:
        return procurement_query_intent.query_question(result)

    def _procurement_query_has_order_filter(self, result: dict[str, Any]) -> bool:
        return procurement_query_intent.query_has_order_filter(result)

    def _procurement_query_detail_content_allowed(self, result: dict[str, Any]) -> bool:
        return procurement_query_intent.query_detail_content_allowed(result)

    def _procurement_query_context_patch(self, result: dict[str, Any]) -> dict[str, Any]:
        return procurement_query_intent.query_context_patch(result)

    def _should_rerun_outsource_query(self, snapshot: SessionSnapshot, content: str) -> bool:
        return outsource_query_intent.should_rerun_outsource_query(
            snapshot.state,
            self._conversation_history(snapshot),
            content,
            is_repeat_request=is_outsource_query_repeat_request,
            classify_query=classify_outsource_l1,
        )

    def _resolve_outsource_repeat_question(self, snapshot: SessionSnapshot, content: str) -> str:
        return outsource_query_intent.resolve_outsource_repeat_question(
            snapshot.state,
            self._conversation_history(snapshot),
            content,
            is_repeat_request=is_outsource_query_repeat_request,
            classify_query=classify_outsource_l1,
        )

    def _last_user_outsource_query(self, snapshot: SessionSnapshot) -> str | None:
        return outsource_query_intent.last_user_outsource_query(
            self._conversation_history(snapshot),
            is_repeat_request=is_outsource_query_repeat_request,
            classify_query=classify_outsource_l1,
        )

    async def _route_skill_with_llm(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        active_role_key: str | None,
        actor_role: str | None = None,
    ) -> SkillRoutingDecision:
        return await skill_router.route_skill_with_llm(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            active_role_key=active_role_key,
            actor_role=actor_role,
            deps=self._skill_router_dependencies(),
        )

    async def resume_procurement_with_receive_sites(
        self,
        *,
        snapshot: SessionSnapshot,
        assignments: list[dict[str, Any]],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        """用户选择收货点后，恢复暂停的采购流程。"""

        return await conversation_workflow_runtime.resume_with_receive_sites(
            snapshot=snapshot,
            assignments=assignments,
            trace_id=trace_id,
            bearer_token=bearer_token,
            deps=self._procurement_workflow_runtime_dependencies(),
        )

    async def resume_procurement_with_supplier_response(
        self,
        *,
        snapshot: SessionSnapshot,
        response: dict[str, Any],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        """用户确认供应商报价后，恢复暂停的采购流程。"""

        return await conversation_workflow_runtime.resume_with_supplier_response(
            snapshot=snapshot,
            response=response,
            trace_id=trace_id,
            bearer_token=bearer_token,
            deps=self._procurement_workflow_runtime_dependencies(),
        )

    def _normalize_supplier_response_for_resume(
        self,
        snapshot: SessionSnapshot,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        workflow = snapshot.state.get("procurement_workflow")
        return procurement_conversation_workflow.normalize_supplier_response_for_resume(
            workflow=workflow if isinstance(workflow, dict) else None,
            response=response,
        )

    def _supplier_prompt_delivery_date(self, inquiry: dict[str, Any]) -> Any:
        return procurement_conversation_workflow.supplier_prompt_delivery_date(inquiry)

    async def _chat_with_llm(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        actor_role: str | None = None,
    ) -> AgentMessageResponse:
        if self.llm is None:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="chat",
                assistant_message="我已收到。当前后端未配置真实 LLM，只能记录这轮对话。",
                status=str(snapshot.state.get("status") or "created"),
            )

        request = LLMRequest(
            session_id=snapshot.id,
            user_id=snapshot.user_id,
            conversation_id=snapshot.id,
            turn_id=self._next_turn_id(snapshot),
            system=self._system_prompt(snapshot, actor_role=actor_role),
            messages=self._conversation_history(snapshot),
            temperature=0.4,
            max_tokens=2048,
        )
        assistant_message_id = str(uuid4())
        assistant_created_at = datetime.now(UTC).isoformat()
        await self._publish(
            "message.assistant.started",
            snapshot=snapshot,
            trace_id=trace_id,
            layer="llm",
            payload={
                "id": assistant_message_id,
                "role": "assistant",
                "content": "",
                "created_at": assistant_created_at,
            },
        )
        reasoning_content = "正在处理你的请求，整理回复内容。\n"
        await self._publish(
            "message.assistant.reasoning_delta",
            snapshot=snapshot,
            trace_id=trace_id,
            layer="agent",
            payload={
                "id": assistant_message_id,
                "role": "assistant",
                "delta": reasoning_content,
            },
        )

        response = None
        content_parts: list[str] = []
        async for chunk in self.llm.stream_complete(request, trace_id=trace_id):
            if chunk.delta:
                content_parts.append(chunk.delta)
                await self._publish(
                    "message.assistant.delta",
                    snapshot=snapshot,
                    trace_id=trace_id,
                    layer="llm",
                    payload={
                        "id": assistant_message_id,
                        "role": "assistant",
                        "delta": chunk.delta,
                        "content": "".join(content_parts),
                    },
                )
            if chunk.response is not None:
                response = chunk.response

        assistant_message = ""
        if response is not None:
            assistant_message = (response.parsed_text or "").strip()
        if not assistant_message:
            assistant_message = "".join(content_parts).strip()
        if not assistant_message:
            error_message = "UNKNOWN_ERROR"
            if response is not None:
                error_message = response.error_message or response.error_class or "UNKNOWN_ERROR"
            assistant_message = f"LLM 调用失败：{error_message}"

        metrics_payload: dict[str, Any] | None = None
        if response is not None:
            metrics_payload = {
                "model": response.model or request.model,
                "modelVersion": response.model_version or request.model_version,
                "latencyMs": response.latency_ms,
                "promptTokens": response.usage.prompt_tokens,
                "completionTokens": response.usage.completion_tokens,
                "totalTokens": response.usage.total_tokens,
                "finishReason": response.finish_reason,
                "errorClass": response.error_class,
            }
            await self._publish(
                "message.assistant.metrics",
                snapshot=snapshot,
                trace_id=trace_id,
                layer="llm",
                payload={
                    "id": assistant_message_id,
                    **metrics_payload,
                },
            )

        reasoning_done_delta = "回复已生成。\n"
        final_reasoning_content = f"{reasoning_content}{reasoning_done_delta}"
        await self._publish(
            "message.assistant.reasoning_delta",
            snapshot=snapshot,
            trace_id=trace_id,
            layer="agent",
            payload={
                "id": assistant_message_id,
                "role": "assistant",
                "delta": reasoning_done_delta,
                "content": final_reasoning_content,
            },
        )
        await self._publish(
            "message.assistant.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            layer="llm",
            payload={
                "id": assistant_message_id,
                "role": "assistant",
                "content": assistant_message,
                "finish_reason": response.finish_reason if response else "unknown",
                "error_class": response.error_class if response else "unknown",
                "reasoningContent": final_reasoning_content,
                "reasoning_content": final_reasoning_content,
            },
        )

        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="chat",
            assistant_message=assistant_message,
            status=str(snapshot.state.get("status") or "created"),
            message_id=assistant_message_id,
            created_at=assistant_created_at,
            reasoning_content=final_reasoning_content,
            metrics=metrics_payload,
        )

    async def parse_procurement_design_upload(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        file_path: Path,
        original_filename: str,
        sheet_type: str,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await design_import.parse_procurement_design_upload(
            snapshot=snapshot,
            trace_id=trace_id,
            file_path=file_path,
            original_filename=original_filename,
            sheet_type=sheet_type,
            bearer_token=bearer_token,
            settings=get_settings(),
            deps=self._procurement_design_import_dependencies(),
        )

    async def confirm_procurement_design_import(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await design_import.confirm_procurement_design_import(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            settings=get_settings(),
            deps=self._procurement_design_import_dependencies(),
        )

    async def bootstrap_procurement_approval(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await approval_entry.bootstrap_procurement_approval(
            snapshot=snapshot,
            trace_id=trace_id,
            bearer_token=bearer_token,
            settings=get_settings(),
            deps=self._approval_entry_dependencies(),
        )

    async def open_procurement_approval_detail(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await approval_entry.open_procurement_approval_detail(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            settings=get_settings(),
            deps=self._approval_entry_dependencies(),
        )

    async def submit_procurement_approval_action(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        return await approval_entry.submit_procurement_approval_action(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            settings=get_settings(),
            deps=self._approval_entry_dependencies(),
        )

    async def _project_purchase_approval_to_buyer_task(
        self,
        *,
        approval: dict[str, Any],
        trace_id: str,
    ) -> dict[str, Any]:
        return await approval_entry.project_purchase_approval_to_buyer_task(
            approval=approval,
            trace_id=trace_id,
            session_state=self.session_state,
            event_store=self.event_bus,
            publish=self._publish,
            buyer_task_payload_from_purchase_approval=(
                self._buyer_task_payload_from_purchase_approval
            ),
            json_snapshot=self._json_snapshot,
        )

    async def _load_purchase_split_detail(
        self,
        *,
        base_url: str,
        token: str,
        request_id: int | None,
    ) -> dict[str, Any] | None:
        return await approval_entry.load_purchase_split_detail(
            base_url=base_url,
            token=token,
            request_id=request_id,
        )

    def _approval_profile_for_snapshot(self, snapshot: SessionSnapshot) -> str:
        return approval_entry.approval_profile_for_snapshot(
            snapshot,
            active_profile=self._active_role_profile(snapshot),
        )

    def _approval_entry_dependencies(
        self,
    ) -> approval_entry.ApprovalEntryDependencies:
        return approval_entry.ApprovalEntryDependencies(
            active_role_profile=self._active_role_profile,
            approval_conversation_dependencies=self._approval_conversation_dependencies,
        )

    def _approval_conversation_dependencies(
        self,
    ) -> approval_conversation.ApprovalConversationDependencies:
        return approval_conversation.ApprovalConversationDependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            procurement_token=self._procurement_token,
            procurement_failure_message=self._procurement_failure_message,
            approval_context_reader=self._approval_context_reader,
            approval_query_runner=self._approval_query_runner,
            approval_action_runner=self._approval_action_runner,
            approval_state_key=self._approval_state_key,
            approval_event_prefix=self._approval_event_prefix,
            approval_status=self._approval_status,
            approval_state=self._approval_state,
            load_current_approval_todos=self._load_current_approval_todos,
            approval_rows=self._approval_rows,
            current_approval_rows=self._current_approval_rows,
            approval_selected_row=self._approval_selected_row,
            approval_permission_message=self._approval_permission_message,
            approval_list_message=self._approval_list_message,
            approval_detail_widget=self._approval_detail_widget,
            approval_action_interaction=self._approval_action_interaction,
            approval_result_message=self._approval_result_message,
            load_purchase_split_detail=self._load_purchase_split_detail,
            project_purchase_approval_to_buyer_task=self._project_purchase_approval_to_buyer_task,
            buyer_projection_summary=self._buyer_projection_summary,
            json_snapshot=self._json_snapshot,
            list_dicts=self._list_dicts,
            int_or_none=self._int_or_none,
            first_non_empty=self._first_non_empty,
        )

    def _approval_context_reader(self, profile: str):
        return read_purchase_approval_context if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else read_procurement_approval_context

    def _approval_query_runner(self, profile: str):
        return run_purchase_approval_query if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else run_procurement_approval_query

    def _approval_action_runner(self, profile: str):
        return run_purchase_approval_action if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else run_procurement_approval_action

    def _approval_state_key(self, profile: str) -> str:
        return PURCHASE_MANAGER_APPROVAL_STATE_KEY if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else DESIGN_ORDER_TRANSFER_STATE_KEY

    def _approval_event_prefix(self, profile: str) -> str:
        return "workflow.procurement.purchase_approval" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "workflow.procurement.design_order_transfer"

    def _approval_status(self, profile: str, phase: str) -> str:
        return f"purchase_manager_approval_{phase}" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else f"design_order_transfer_{phase}"

    def _approval_state(self, snapshot: SessionSnapshot, profile: str) -> dict[str, Any]:
        state = snapshot.state.get(self._approval_state_key(profile))
        return state if isinstance(state, dict) else {}

    def _load_current_approval_todos(self, profile: str, base_url: str, token: str) -> dict[str, Any]:
        return self._approval_query_runner(profile)(
            base_url=base_url,
            token=token,
            query_type="todo_list",
            page_num=1,
            page_size=10,
        )

    def _approval_rows(self, payload: Any) -> list[dict[str, Any]]:
        return approval_presentation.approval_rows(payload)

    def _current_approval_rows(self, profile: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return approval_presentation.current_approval_rows(profile, rows)

    def _is_design_manager_todo_row(self, row: dict[str, Any]) -> bool:
        return approval_presentation.is_design_manager_todo_row(row)

    def _bool_or_none(self, value: Any) -> bool | None:
        return approval_presentation.bool_or_none(value)

    def _approval_total(self, payload: Any, rows: list[dict[str, Any]]) -> int:
        return approval_presentation.approval_total(payload, rows)

    def _approval_selected_row(self, state: dict[str, Any], request_id: int) -> dict[str, Any]:
        return approval_presentation.approval_selected_row(state, request_id)

    def _approval_permission_message(self, profile: str) -> str:
        return approval_presentation.approval_permission_message(profile)

    def _approval_list_message(self, profile: str, rows: list[dict[str, Any]]) -> str:
        return approval_presentation.approval_list_message(profile, rows)

    def _approval_detail_message(self, profile: str, detail: dict[str, Any]) -> str:
        return approval_presentation.approval_detail_message(profile, detail)

    def _approval_result_message(self, profile: str, result: dict[str, Any]) -> str:
        return approval_presentation.approval_result_message(profile, result)

    def _approval_list_widget(self, profile: str, rows: list[dict[str, Any]], total: int) -> dict[str, Any]:
        return approval_presentation.approval_list_widget(profile, rows, total)

    def _approval_detail_widget(self, profile: str, detail: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_detail_widget(profile, detail)

    def _approval_result_widget(self, profile: str, result: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_result_widget(profile, result)

    def _approval_action_interaction(self, profile: str, detail: dict[str, Any], selected: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_action_interaction(profile, detail, selected)

    def _approval_list_interaction(self, profile: str, rows: list[dict[str, Any]]) -> dict[str, Any] | None:
        return approval_presentation.approval_list_interaction(profile, rows)

    def _approval_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_row(row)

    def _approval_request_info(self, detail: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_request_info(detail)

    def _approval_task_info(self, detail: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_task_info(detail)

    def _approval_request_no(self, payload: dict[str, Any]) -> Any:
        return approval_presentation.approval_request_no(payload)

    def _approval_detail_rows(self, detail: dict[str, Any]) -> list[dict[str, Any]]:
        return approval_presentation.approval_detail_rows(detail)

    def _approval_detail_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return approval_presentation.approval_detail_row(row)

    def _procurement_design_import_dependencies(
        self,
    ) -> design_import.DesignImportDependencies:
        return design_import.dependencies(
            session_state=self.session_state,
            assistant_only=self._assistant_only,
            publish=self._publish,
            procurement_token=self._procurement_token,
            procurement_failure_message=self._procurement_failure_message,
        )

    def _buyer_task_payload_from_purchase_approval(
        self,
        approval: dict[str, Any],
        detail: dict[str, Any],
        result: dict[str, Any],
    ) -> dict[str, Any]:
        return approval_payloads.buyer_task_payload_from_purchase_approval(
            approval,
            detail,
            result,
        )

    def _buyer_projection_summary(self, projection: dict[str, Any] | None) -> dict[str, Any] | None:
        return approval_payloads.buyer_projection_summary(projection)

    def _first_list_dicts(self, source: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
        for key in keys:
            rows = self._list_dicts(source.get(key))
            if rows:
                return rows
        return []

    def _list_any(self, value: Any) -> list[Any]:
        if value is None:
            return []
        return value if isinstance(value, list) else [value]

    def _int_or_none(self, value: Any) -> int | None:
        try:
            if value in (None, ""):
                return None
            return int(value)
        except (TypeError, ValueError):
            return None

    def _stable_hash(self, value: Any) -> str:
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def _json_snapshot(self, value: Any) -> Any:
        seen: set[int] = set()

        def normalize(item: Any) -> Any:
            if item is None or isinstance(item, (str, int, float, bool)):
                return item
            if isinstance(item, datetime):
                return item.isoformat()
            if isinstance(item, UUID):
                return str(item)
            if isinstance(item, dict):
                object_id = id(item)
                if object_id in seen:
                    return "[Circular]"
                seen.add(object_id)
                try:
                    return {str(key): normalize(child) for key, child in item.items()}
                finally:
                    seen.remove(object_id)
            if isinstance(item, (list, tuple, set)):
                object_id = id(item)
                if object_id in seen:
                    return "[Circular]"
                seen.add(object_id)
                try:
                    return [normalize(child) for child in item]
                finally:
                    seen.remove(object_id)
            return str(item)

        return normalize(value)

    async def _assistant_only(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        decision: str,
        assistant_message: str,
        status: str,
        message_id: str | None = None,
        created_at: str | None = None,
        reasoning_content: str | None = None,
        metrics: dict[str, Any] | None = None,
        ui_actions: list[dict[str, Any]] | None = None,
        interaction: dict[str, Any] | None = None,
        widgets: list[dict[str, Any]] | None = None,
    ) -> AgentMessageResponse:
        await self._append_message(
            snapshot=snapshot,
            role="assistant",
            content=assistant_message,
            trace_id=trace_id,
            event_type="message.assistant.created",
            message_id=message_id,
            created_at=created_at,
            reasoning_content=reasoning_content,
            metrics=metrics,
            ui_actions=ui_actions,
            interaction=interaction,
            widgets=widgets,
        )
        return AgentMessageResponse(
            session_id=str(snapshot.id),
            decision=decision,
            assistant_message=assistant_message,
            status=status,
        )

    async def _append_message(
        self,
        *,
        snapshot: SessionSnapshot,
        role: str,
        content: str,
        trace_id: str,
        event_type: str,
        message_id: str | None = None,
        created_at: str | None = None,
        attachments: list[AttachmentRef] | None = None,
        reasoning_content: str | None = None,
        metrics: dict[str, Any] | None = None,
        ui_actions: list[dict[str, Any]] | None = None,
        interaction: dict[str, Any] | None = None,
        widgets: list[dict[str, Any]] | None = None,
    ) -> None:
        message = {
            "id": message_id or str(uuid4()),
            "role": role,
            "content": content,
            "created_at": created_at or datetime.now(UTC).isoformat(),
        }
        if reasoning_content:
            message["reasoningContent"] = reasoning_content
        if metrics:
            message["metrics"] = metrics
        if ui_actions:
            message["uiActions"] = ui_actions
        if interaction:
            message["interaction"] = interaction
        if widgets:
            message["widgets"] = widgets
        if attachments:
            message["attachments"] = [
                attachment.model_dump(exclude_none=True) for attachment in attachments
            ]
        messages = [*snapshot.state.get("messages", []), message]
        await self.session_state.patch_state(str(snapshot.id), {"messages": messages})
        await self._publish(
            event_type,
            snapshot=snapshot,
            trace_id=trace_id,
            payload=message,
        )

    async def _publish(
        self,
        event_type: str,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        payload: dict[str, Any],
        layer: EventLayer = "agent",
    ) -> None:
        await self.event_bus.publish(
            StandardEvent(
                type=event_type,
                layer=layer,
                trace_id=trace_id,
                session_id=str(snapshot.id),
                payload=payload,
            )
        )

    def _conversation_history(self, snapshot: SessionSnapshot) -> list[dict[str, Any]]:
        messages = snapshot.state.get("messages")
        if not isinstance(messages, list):
            return []
        history: list[dict[str, Any]] = []
        for message in messages[-16:]:
            if not isinstance(message, dict):
                continue
            role = message.get("role")
            content = message.get("content")
            if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
                history.append({"role": role, "content": content})
        return history

    def _active_role_profile(
        self,
        snapshot: SessionSnapshot,
        actor_role: str | None = None,
    ) -> AgentRoleProfile | None:
        return resolve_active_role_profile(snapshot.state, actor_role=actor_role)

    async def _ensure_explicit_active_role(
        self,
        snapshot: SessionSnapshot,
        active_role_key: str | None,
    ) -> SessionSnapshot:
        profile = role_profile_for_key(active_role_key)
        if profile is None and not active_role_key:
            profile = self._infer_role_profile_from_session_context(snapshot)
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
        updated = await self.session_state.patch_state(str(snapshot.id), patch)
        if isinstance(updated, SessionSnapshot):
            return updated
        return await self.session_state.get_session(str(snapshot.id))

    def _infer_role_profile_from_session_context(self, snapshot: SessionSnapshot) -> AgentRoleProfile | None:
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

    def _active_role_key(
        self,
        snapshot: SessionSnapshot,
        actor_role: str | None = None,
    ) -> str | None:
        key = active_role_key_from_state(snapshot.state, actor_role=actor_role)
        return key or None

    def _can_use_skill(
        self,
        profile: AgentRoleProfile | None,
        skill_name: str | None,
    ) -> bool:
        if not skill_name or skill_name in {"warehouse_list", "warehouse_mold_query", "warehouse_part_query"}:
            return True
        return is_skill_allowed(profile, skill_name)

    def _role_skill_denied_message(
        self,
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

    def _system_prompt(self, snapshot: SessionSnapshot, *, actor_role: str | None = None) -> str:
        active_role = self._active_role_profile(snapshot, actor_role)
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

    def _has_procurement_file(
        self,
        attachments: list[AttachmentRef],
        snapshot: SessionSnapshot,
    ) -> bool:
        return procurement_query_intent.has_procurement_file(attachments, snapshot)

    def _procurement_token(
        self,
        primary_token: str | None,
        fallback_token: str | None,
    ) -> str | None:
        return procurement_query_intent.procurement_token(primary_token, fallback_token)

    def _has_procurement_intent(self, content: str) -> bool:
        return procurement_query_intent.has_procurement_intent(content)

    def _decision_from_tool_calls(
        self,
        tool_calls: list[dict[str, Any]],
        content: str,
    ) -> SkillRoutingDecision:
        route = skill_tool_calls.decision_from_tool_calls(tool_calls, content)
        return SkillRoutingDecision(
            skill_name=route.skill_name,
            query=route.query,
            payload=route.payload,
            source=route.source,
            error=route.error,
        )

    def _fallback_skill_route(
        self,
        content: str,
        *,
        reason: str,
        snapshot: SessionSnapshot | None = None,
    ) -> SkillRoutingDecision:
        return skill_router.fallback_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
            deps=self._skill_router_dependencies(),
        )

    def _role_scoped_preflight_route(
        self,
        content: str,
        *,
        active_role_key: str | None,
        reason: str,
        snapshot: SessionSnapshot | None = None,
    ) -> SkillRoutingDecision:
        return skill_router.role_scoped_preflight_route(
            content,
            active_role_key=active_role_key,
            reason=reason,
            snapshot=snapshot,
            deps=self._skill_router_dependencies(),
        )

    def _fallback_account_permission_skill_route(
        self,
        content: str,
        *,
        reason: str,
    ) -> SkillRoutingDecision:
        route = account_permission_intent.fallback_route(content)
        if not route:
            return SkillRoutingDecision(source="fallback", error=reason)
        return SkillRoutingDecision(
            skill_name=str(route.get("skillName") or ""),
            query=str(route.get("query") or content),
            payload=route.get("payload") if isinstance(route.get("payload"), dict) else {},
            source="fallback",
            error=reason,
        )

    def _fallback_part_status_skill_route(
        self,
        content: str,
        *,
        reason: str,
        snapshot: SessionSnapshot | None = None,
    ) -> SkillRoutingDecision:
        route = part_status_query_intent.fallback_route(
            content,
            snapshot=snapshot,
            error=reason,
        )
        if not route:
            return SkillRoutingDecision(source="fallback", error=reason)
        return SkillRoutingDecision(
            skill_name=str(route.get("skillName") or ""),
            query=str(route.get("query") or ""),
            payload=route.get("payload") if isinstance(route.get("payload"), dict) else {},
            source=str(route.get("source") or "fallback"),
            error=str(route.get("error") or reason),
        )

    def _part_status_query_requested(
        self,
        content: str,
        snapshot: SessionSnapshot | None = None,
    ) -> bool:
        return part_status_query_intent.query_requested(content, snapshot)

    def _part_status_payload_from_context(
        self,
        snapshot: SessionSnapshot | None,
        content: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return part_status_query_intent.payload_from_context(snapshot, content, payload)

    def _part_status_context(self, snapshot: SessionSnapshot | None) -> dict[str, Any]:
        return part_status_query_intent.context(snapshot)

    def _part_status_has_pending(self, snapshot: SessionSnapshot | None) -> bool:
        return part_status_query_intent.has_pending(snapshot)

    def _extract_part_status_mold_no(self, content: str) -> str:
        return part_status_query_intent.extract_mold_no(content)

    def _extract_part_status_part_no(self, content: str) -> str:
        return part_status_query_intent.extract_part_no(content)

    def _extract_part_status_part_candidates(self, content: str) -> list[str]:
        return part_status_query_intent.extract_part_candidates(content)

    def _mask_part_status_mold_no(self, content: str) -> str:
        return part_status_query_intent.mask_mold_no(content)

    def _extract_part_status_project_no(self, content: str) -> str:
        return part_status_query_intent.extract_project_no(content)

    def _part_status_incomplete_code_parts(
        self,
        content: str,
        mold_no: str,
        part_no: str,
    ) -> list[str]:
        return part_status_query_intent.incomplete_code_parts(content, mold_no, part_no)

    def _warehouse_incomplete_code_parts(self, content: str, mold_no: str) -> list[str]:
        if (mold_no and not self._is_complete_mold_no(mold_no)) or (
            not mold_no and self._extract_incomplete_mold_no(content)
        ):
            return ["模具号"]
        return []

    def _is_complete_mold_no(self, value: str) -> bool:
        code = str(value or "").strip()
        return bool(COMPLETE_MOLD_CODE_RE.fullmatch(code))

    def _is_complete_part_no(self, value: str) -> bool:
        return part_status_query_intent.is_complete_part_no(value)

    def _extract_incomplete_mold_no(self, content: str) -> str:
        masked = warehouse_query_intent.WAREHOUSE_MOLD_CODE_RE.sub(
            lambda match: " " * len(match.group(0)),
            content,
        )
        match = INCOMPLETE_MOLD_CODE_RE.search(masked)
        return match.group(0).strip() if match else ""

    def _extract_incomplete_part_no(self, content: str) -> str:
        return part_status_query_intent.extract_incomplete_part_no(content)

    def _incomplete_code_message(self, fields: list[str], *, query_type: str) -> str:
        if query_type == "part_status":
            return part_status_query_presentation.incomplete_code_message(fields)
        unique_fields: list[str] = []
        for field in fields:
            if field not in unique_fields:
                unique_fields.append(field)
        field_text = "和".join(unique_fields) or "编号"
        examples: list[str] = []
        if "模具号" in unique_fields:
            examples.append("模具号 M250238-P4")
        if "零件号" in unique_fields:
            examples.append("零件号 U2-13")
        example_text = "，例如：" + "，".join(examples) if examples else ""
        return f"识别到{field_text}可能不完整，请补全后再查库{example_text}。"

    def _is_part_status_part_candidate(self, value: str) -> bool:
        return part_status_query_intent.is_part_candidate(value)

    def _normalize_part_status_part_candidate(self, value: str) -> str:
        return part_status_query_intent.normalize_part_candidate(value)

    def _part_status_missing_message(
        self,
        mold_no: str,
        part_no: str,
        missing: list[str],
    ) -> str:
        return part_status_query_presentation.missing_message(mold_no, part_no, missing)

    def _can_run_scheduling_action(self, snapshot: SessionSnapshot) -> bool:
        profile = self._active_role_profile(snapshot)
        return profile is not None and role_capability(profile, "schedulingAction", False)

    def _scheduling_context(self, snapshot: SessionSnapshot) -> dict[str, Any]:
        context = snapshot.state.get("scheduling_context")
        return context if isinstance(context, dict) else {}

    def _scheduling_action_type_for_skill(self, action: str) -> str:
        return scheduling_action_payloads.action_type_for_skill(action)

    def _explicit_procurement_followup_action_route(self, content: str) -> SkillRoutingDecision:
        return procurement_query_intent.explicit_procurement_followup_action_route(
            content,
            decision_factory=SkillRoutingDecision,
        )

    def _extract_procurement_followup_payload(self, content: str) -> dict[str, Any] | None:
        return procurement_query_intent.extract_procurement_followup_payload(content)

    def _warehouse_route_decision(
        self,
        route: warehouse_query_routing.WarehouseRouteDecision,
    ) -> SkillRoutingDecision:
        return SkillRoutingDecision(
            skill_name=route.skill_name,
            query=route.query,
            payload=route.payload,
            source=route.source,
            error=route.error,
        )

    def _fallback_warehouse_skill_route(
        self,
        content: str,
        *,
        reason: str,
        snapshot: SessionSnapshot | None = None,
        context_only: bool = False,
    ) -> SkillRoutingDecision:
        return self._warehouse_route_decision(
            warehouse_query_routing.fallback_route(
                content,
                reason=reason,
                snapshot=snapshot,
                context_only=context_only,
            )
        )

    def _warehouse_context(self, snapshot: SessionSnapshot | None) -> dict[str, Any]:
        return warehouse_query_routing.warehouse_context(snapshot)

    def _warehouse_result_matches(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return warehouse_query_presentation.warehouse_result_matches(result)

    def _warehouse_decision_from_context(
        self,
        snapshot: SessionSnapshot,
        content: str,
        *,
        fallback_skill_name: str | None,
        fallback_payload: dict[str, Any],
    ) -> SkillRoutingDecision:
        return self._warehouse_route_decision(
            warehouse_query_routing.decision_from_context(
                snapshot,
                content,
                fallback_skill_name=fallback_skill_name,
                fallback_payload=fallback_payload,
            )
        )

    def _warehouse_from_context_selection(self, content: str, context: dict[str, Any]) -> str:
        return warehouse_query_intent.warehouse_from_context_selection(content, context)

    def _warehouse_selection_index(self, content: str) -> int | None:
        return warehouse_query_intent.warehouse_selection_index(content)

    def _looks_like_warehouse_selection_attempt(
        self,
        content: str,
        context: dict[str, Any],
    ) -> bool:
        return warehouse_query_intent.looks_like_warehouse_selection_attempt(content, context)

    def _fallback_has_scheduling_query_intent(self, content: str) -> bool:
        return scheduling_query_intent.fallback_has_scheduling_query_intent(
            content,
            has_procurement_query_intent=self._fallback_has_procurement_query_intent(content),
            scheduling_order_code_re=SCHEDULING_ORDER_CODE_RE,
            scheduling_full_part_code_re=SCHEDULING_FULL_PART_CODE_RE,
        )

    def _looks_like_scheduling_preplan_request(self, content: str) -> bool:
        return scheduling_query_intent.looks_like_scheduling_preplan_request(
            content,
            scheduling_order_code_re=SCHEDULING_ORDER_CODE_RE,
        )

    def _infer_scheduling_query_intent(self, content: str) -> str:
        return scheduling_query_intent.infer_scheduling_query_intent(
            content,
            scheduling_order_code_re=SCHEDULING_ORDER_CODE_RE,
        )

    def _parse_tool_arguments(self, arguments: Any) -> dict[str, Any]:
        return skill_tool_calls.parse_tool_arguments(arguments)

    def _fallback_has_procurement_query_intent(self, content: str) -> bool:
        return procurement_query_intent.fallback_has_procurement_query_intent(
            content,
            scheduling_order_code_re=SCHEDULING_ORDER_CODE_RE,
        )

    def _fallback_has_outsource_query_intent(self, content: str) -> bool:
        return outsource_query_intent.fallback_has_outsource_query_intent(content)

    def _is_warehouse_list_question(self, content: str) -> bool:
        return warehouse_query_intent.is_warehouse_list_question(content)

    def _extract_warehouse_name(self, content: str) -> str:
        return warehouse_query_intent.extract_warehouse_name(content)

    def _normalize_warehouse_name(self, value: Any) -> str:
        return warehouse_query_intent.normalize_warehouse_name(value)

    def _extract_warehouse_mold_no(self, content: str) -> str:
        return warehouse_query_intent.extract_warehouse_mold_no(content)

    def _is_bare_warehouse_mold_no(self, content: str, mold_no: str) -> bool:
        return warehouse_query_intent.is_bare_warehouse_mold_no(content, mold_no)

    def _is_bare_warehouse_name(self, content: str, warehouse_name: str) -> bool:
        return warehouse_query_intent.is_bare_warehouse_name(content, warehouse_name)

    def _warehouse_mold_list_requested(self, content: str) -> bool:
        return warehouse_query_intent.warehouse_mold_list_requested(content)

    def _warehouse_generic_mold_list_requested(self, content: str, *, warehouse_name: str, mold_no: str = "") -> bool:
        return warehouse_query_intent.warehouse_generic_mold_list_requested(
            content,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
        )

    def _warehouse_strict_part_detail_requested(self, content: str) -> bool:
        return warehouse_query_intent.warehouse_strict_part_detail_requested(content)

    def _warehouse_part_detail_requested(self, content: str) -> bool:
        return warehouse_query_intent.warehouse_part_detail_requested(content)

    def _extract_warehouse_item_code(self, content: str) -> str:
        return warehouse_query_intent.extract_warehouse_item_code(content)

    def _warehouse_location_query_requested(self, content: str) -> bool:
        return warehouse_query_intent.warehouse_location_query_requested(content)

    def _mentions_previous_mold(self, content: str) -> bool:
        return warehouse_query_intent.mentions_previous_mold(content)

    def _mentions_previous_warehouse(self, content: str) -> bool:
        return warehouse_query_intent.mentions_previous_warehouse(content)

    def _can_use_warehouse_query(self, snapshot: SessionSnapshot, actor_role: str | None) -> bool:
        profile = self._active_role_profile(snapshot, actor_role)
        if role_capability(profile, "warehouseQuery", False):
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

    def _extract_procurement_query(self, content: str) -> str:
        return procurement_query_intent.extract_procurement_query(content)

    def _extract_outsource_query(self, content: str) -> str:
        return outsource_query_intent.extract_outsource_query(content)

    def _is_procurement_attachment(self, attachment: AttachmentRef) -> bool:
        return procurement_query_intent.is_procurement_attachment(attachment)

    def _resolve_procurement_attachment(
        self,
        snapshot: SessionSnapshot,
        attachments: list[AttachmentRef],
    ) -> tuple[AttachmentRef, Path]:
        return procurement_query_intent.resolve_procurement_attachment(
            snapshot,
            attachments,
            resolve_attachment_path=self._resolve_attachment_path,
            attachment_factory=AttachmentRef,
        )

    def _resolve_attachment_path(
        self,
        snapshot: SessionSnapshot,
        attachment: AttachmentRef,
    ) -> Path | None:
        raw_path = attachment.relative_path
        if not raw_path and attachment.file_id:
            raw_path = self._path_from_uploaded_files(snapshot, attachment.file_id)
        if not raw_path:
            return None

        candidates = self._path_candidates(raw_path)
        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                return candidate
        return None

    def _path_from_uploaded_files(self, snapshot: SessionSnapshot, file_id: str) -> str | None:
        uploaded_files = snapshot.state.get("uploaded_files")
        if not isinstance(uploaded_files, list):
            return None
        for item in uploaded_files:
            if not isinstance(item, dict) or item.get("file_id") != file_id:
                continue
            path = item.get("effective_relative_path") or item.get("relative_path")
            return str(path) if path else None
        return None

    def _path_candidates(self, raw_path: str) -> list[Path]:
        path = Path(raw_path)
        if path.is_absolute():
            return [path]
        settings = get_settings()
        return [
            path,
            Path.cwd() / path,
            Path(settings.workspace_root) / path,
        ]

    def _compact_procurement_result(self, result: dict[str, Any]) -> dict[str, Any]:
        return procurement_query_intent.compact_procurement_result(result)

    def _procurement_success_message(self, result: dict[str, Any]) -> str:
        return procurement_query_intent.procurement_success_message(result)

    def _procurement_failure_message(self, exc: Exception) -> str:
        return procurement_query_intent.procurement_failure_message(exc)

    def _local_purchase_order_message(self, result: dict[str, Any]) -> str:
        return procurement_conversation_workflow.local_purchase_order_message(result)

    def _list_dicts(self, value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]

    def _supplier_inquiry_payload(
        self,
        *,
        inquiry_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return conversation_workflow_edges.supplier_inquiry_payload(
            inquiry_id=inquiry_id,
            payload=payload,
        )

    async def _send_supplier_inquiry(
        self,
        *,
        inquiry_id: str,
        payload: dict[str, Any],
    ) -> str | None:
        settings = get_settings()
        return await conversation_workflow_edges.send_supplier_inquiry(
            inquiry_id=inquiry_id,
            payload=payload,
            webhook_url=settings.procurement_supplier_inquiry_webhook_url,
        )

    def _supplier_reply_message(self, response: dict[str, Any]) -> str:
        return procurement_conversation_workflow.supplier_reply_message(response)

    def _part_status_query_message(self, result: dict[str, Any]) -> str:
        return part_status_query_presentation.query_message(result)

    def _part_status_quantity_text(self, value: Any, unit: str) -> str:
        return part_status_query_presentation.quantity_text(value, unit)

    def _warehouse_query_message(self, result: dict[str, Any]) -> str:
        return warehouse_query_presentation.warehouse_query_message(
            result,
            warehouse_names=WAREHOUSE_NAMES,
        )

    def _warehouse_selection_invalid_message(self, snapshot: SessionSnapshot) -> str:
        context = self._warehouse_context(snapshot)
        mold_no = str(
            (context.get("pendingSelection") if isinstance(context.get("pendingSelection"), dict) else {}).get("moldNo")
            or context.get("lastMoldNo")
            or ""
        ).strip()
        matches = self._list_dicts(context.get("matchedWarehouses"))
        names = "、".join(
            f"{index + 1}. {str(item.get('warehouseName') or '').strip()}"
            for index, item in enumerate(matches)
            if item.get("warehouseName")
        )
        if names:
            return f"没有匹配到你选择的仓库。{mold_no or '该模具'} 可选仓库是：{names}。请回复仓库名或序号继续查看零件明细。"
        return "没有匹配到你选择的仓库。请重新查询模具号所在仓库后再选择。"

    def _warehouse_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return warehouse_query_presentation.warehouse_query_ui_actions(result)

    def _warehouse_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return warehouse_query_presentation.warehouse_query_widgets(result)

    def _warehouse_matched_warehouses_interaction(
        self,
        result: dict[str, Any],
    ) -> dict[str, Any] | None:
        return warehouse_query_presentation.warehouse_matched_warehouses_interaction(result)

    def _procurement_query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        return procurement_query_presentation.query_message(result, structured=structured)

    def _procurement_query_structured_message(
        self,
        *,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        loose_delivery_plans: list[dict[str, Any]],
        loose_arrivals: list[dict[str, Any]],
        loose_inbounds: list[dict[str, Any]],
        total: Any,
        errors: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> str:
        return procurement_query_presentation.query_structured_message(
            query=query,
            filters=filters,
            orders=orders,
            dispatches=dispatches,
            loose_delivery_plans=loose_delivery_plans,
            loose_arrivals=loose_arrivals,
            loose_inbounds=loose_inbounds,
            total=total,
            errors=errors,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )

    def _procurement_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return procurement_query_presentation.query_ui_actions(result)

    def _procurement_action_message(self, result: dict[str, Any]) -> str:
        return procurement_query_presentation.action_message(result)

    def _procurement_action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return procurement_query_presentation.action_ui_actions(result)

    def _procurement_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return procurement_query_presentation.query_widgets(result)

    def _procurement_order_list_widget(
        self,
        *,
        orders: list[dict[str, Any]],
        available_count: int,
        total: Any,
        loose_delivery_plans: list[dict[str, Any]],
        loose_arrivals: list[dict[str, Any]],
        loose_inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        return procurement_query_presentation.order_list_widget(
            orders=orders,
            available_count=available_count,
            total=total,
            loose_delivery_plans=loose_delivery_plans,
            loose_arrivals=loose_arrivals,
            loose_inbounds=loose_inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )

    def _procurement_order_list_widget_row(
        self,
        *,
        order: dict[str, Any],
        index: int,
        delivery_plans: list[dict[str, Any]],
        arrivals: list[dict[str, Any]],
        inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        return procurement_query_presentation.order_list_widget_row(
            order=order,
            index=index,
            delivery_plans=delivery_plans,
            arrivals=arrivals,
            inbounds=inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )

    def _procurement_order_widget(
        self,
        *,
        order: dict[str, Any],
        index: int,
        delivery_plans: list[dict[str, Any]],
        arrivals: list[dict[str, Any]],
        inbounds: list[dict[str, Any]],
        include_details: bool,
        include_delivery: bool,
        include_arrivals: bool,
        include_inbounds: bool,
    ) -> dict[str, Any]:
        return procurement_query_presentation.order_widget(
            order=order,
            index=index,
            delivery_plans=delivery_plans,
            arrivals=arrivals,
            inbounds=inbounds,
            include_details=include_details,
            include_delivery=include_delivery,
            include_arrivals=include_arrivals,
            include_inbounds=include_inbounds,
        )

    def _procurement_detail_widget_row(self, detail: dict[str, Any]) -> dict[str, Any]:
        return procurement_query_presentation.detail_widget_row(detail)

    def _procurement_status_widget_row(
        self,
        row: dict[str, Any],
        *,
        no_keys: tuple[str, ...],
        status_keys: tuple[str, ...],
    ) -> dict[str, Any]:
        return procurement_query_presentation.status_widget_row(
            row,
            no_keys=no_keys,
            status_keys=status_keys,
        )

    def _procurement_query_scope_text(self, query: str, filters: dict[str, Any]) -> str:
        return procurement_query_presentation.query_scope_text(query, filters)

    def _procurement_query_intro(
        self,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        total: Any,
    ) -> str:
        return procurement_query_presentation.query_intro(
            query,
            filters,
            orders,
            dispatches,
            total,
        )

    def _purchase_order_status_text(self, status: Any) -> str:
        return procurement_query_presentation.purchase_order_status_text(status)

    def _compact_order_details(self, details: list[dict[str, Any]]) -> str:
        return procurement_query_presentation.compact_order_details(details)

    def _supplier_procurement_query_message(
        self,
        *,
        query: str,
        orders: list[dict[str, Any]],
        total: Any,
        errors: list[dict[str, Any]],
    ) -> str:
        return procurement_query_presentation.supplier_query_message(
            query=query,
            orders=orders,
            total=total,
            errors=errors,
        )

    def _is_supplier_query_result(self, result: dict[str, Any]) -> bool:
        return procurement_query_presentation.is_supplier_query_result(result)

    def _compact_status_rows(self, rows: list[dict[str, Any]]) -> str:
        return procurement_query_presentation.compact_status_rows(rows)

    def _compact_status_errors(self, errors: list[dict[str, Any]]) -> str:
        return procurement_query_presentation.compact_status_errors(errors)

    def _first_non_empty(self, source: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                return value
        return None

    def _procurement_receive_site_options(self, value: str) -> list[dict[str, Any]]:
        return procurement_conversation_workflow.procurement_receive_site_options(value)

    def _supplier_range_from_content(self, content: str) -> tuple[int | None, int | None]:
        return procurement_conversation_workflow.supplier_range_from_content(content)

    def _supplier_category_from_content(self, content: str) -> str | None:
        return procurement_conversation_workflow.supplier_category_from_content(content)

    def _next_turn_id(self, snapshot: SessionSnapshot) -> int:
        messages = snapshot.state.get("messages")
        if not isinstance(messages, list):
            return 1
        return sum(
            1
            for message in messages
            if isinstance(message, dict) and message.get("role") == "user"
        )
