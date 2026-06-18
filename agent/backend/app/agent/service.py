"""聊天和采购工作流的 Agent 编排服务。

Agent 负责判断用户消息是普通聊天还是采购意图，记录会话事件，
在长流程需要用户输入时暂停，并从已保存的工作流状态继续执行。
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx
from pydantic import BaseModel

from backend.app.agent.policy import (
    CAPABILITY_CHAT,
    CAPABILITY_PROCUREMENT_QUERY,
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
from backend.app.agent.skills import (
    apply_account_permission_change,
    available_skill_tools,
    build_skill_router_system_prompt,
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
    run_scheduling_action_skill,
    run_purchase_approval_action,
    run_purchase_approval_query,
    run_scheduling_query_skill,
    run_warehouse_query_skill,
    warehouse_list_result,
)
from backend.app.agent.skills.outsource_actions import extract_project_no
from backend.app.agent.skills.outsource_l1_router import (
    is_outsource_query_repeat_request,
    route_outsource_manager_message,
)
from backend.app.agent.skills.scheduling_action import run_scheduling_action_skill
from backend.app.config.settings import get_settings
from backend.app.core.tracing import new_trace_id
from backend.app.db.session import async_session_factory
from backend.app.events import EventBus, EventLayer, StandardEvent
from backend.app.llm import LLMAdapter, LLMRequest
from backend.app.services import ProcurementOrderService, ProcurementSupplierInquiryService
from backend.app.services.buyer_procurement_tasks import BuyerProcurementTaskService
from backend.app.services.session_state import SessionSnapshot, SessionStateService
from backend.app.auth_db.session import auth_session_factory
from backend.app.workflow.procurement import (
    ProcurementReceiveSiteRequired,
    ProcurementSupplierConfirmationRequired,
    run_procurement_workflow,
    run_procurement_workflow_from_split,
    run_procurement_workflow_from_supplier,
)
from backend.app.workflow.procurement.client import ProcurementApiClient
from backend.app.workflow.scheduling.client import SchedulingApiClient, SchedulingApiError

UTC = timezone.utc
DESIGN_MANAGER_APPROVAL_PROFILE = "design_manager_approval"
PURCHASE_MANAGER_APPROVAL_PROFILE = "purchase_manager_approval"
DESIGN_ORDER_TRANSFER_STATE_KEY = "design_order_transfer"
PURCHASE_MANAGER_APPROVAL_STATE_KEY = "purchase_manager_approval"
DESIGN_MANAGER_RESIDENT_TITLE = "设计主管AI对话"
PURCHASE_MANAGER_RESIDENT_TITLE = "采购主管的AI对话"
PURCHASE_MANAGER_PAGE_TITLE = "采购主管AI对话"
PROCUREMENT_KEYWORDS = {
    "采购",
    "下单",
    "请购",
    "申购",
    "供应商",
    "到货",
    "入库",
    "设计上传",
    "钢板",
    "物料",
    "purchase",
    "procurement",
    "order",
}
PROCUREMENT_QUERY_ACTION_KEYWORDS = {
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "我的",
    "当前",
    "关联的",
    "关联",
    "有关的",
    "有关",
    "相关的",
    "相关",
    "负责的",
    "负责",
    "最近",
    "状态",
    "进度",
    "跟单",
    "是否",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪",
    "到哪里",
}
PROCUREMENT_QUERY_OBJECT_KEYWORDS = {
    "零件",
    "物料",
    "订单",
    "采购单",
    "采购订单",
    "送货",
    "入库",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
    "执行",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交完",
}
PROCUREMENT_QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查看",
    "查",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "我的",
    "我",
    "当前",
    "关联的",
    "关联",
    "有关的",
    "有关",
    "相关的",
    "相关",
    "负责的",
    "负责",
    "最近",
    "所有",
    "所有的",
    "全部",
    "全部的",
    "帮我",
    "请",
    "零件",
    "物料",
    "采购订单",
    "采购单",
    "订单",
    "状态",
    "进度",
    "跟单",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪了",
    "到哪里了",
    "到哪",
    "到哪里",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
)
OUTSOURCE_QUERY_ACTION_KEYWORDS = {
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "当前",
    "最近",
    "状态",
    "进度",
    "待处理",
    "待决策",
    "待发单",
    "匹配",
}
OUTSOURCE_QUERY_OBJECT_KEYWORDS = {
    "委外",
    "外协",
    "委外工单",
    "委外单",
    "委外批次",
    "委外项目",
    "加工方",
    "加工商",
    "候选加工商",
    "模号",
    "项目号",
}
OUTSOURCE_QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "委外主管",
    "委外",
    "外协",
    "工单",
    "批次",
    "项目",
    "加工方",
    "加工商",
    "候选",
    "匹配",
    "状态",
    "进度",
    "待处理",
    "待决策",
    "待发单",
    "当前",
    "最近",
    "我的",
)
PROCUREMENT_DETAIL_CONTENT_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
PROCUREMENT_DELIVERY_CONTENT_KEYWORDS = ("送货", "发货", "交货", "交付")
PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS = ("到货", "到达")
PROCUREMENT_INBOUND_CONTENT_KEYWORDS = ("入库", "仓库")
PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT = 10
PROCUREMENT_ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])PO[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROCUREMENT_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PO|PR|M)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
COMPLETE_MOLD_CODE_RE = re.compile(
    r"^M[A-Za-z0-9]+(?:[-_.][A-Za-z]+\d+)+$",
    re.I,
)
INCOMPLETE_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{4,}(?:[-_.][A-Za-z]*)?(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_NAMES = ("物料库", "半成品库", "成品库", "闲置库", "车间临时库")
WAREHOUSE_ALIASES = {
    "材料库": "物料库",
    "原料库": "物料库",
    "物料库存": "物料库",
    "半成品库存": "半成品库",
    "成品库存": "成品库",
    "闲置库存": "闲置库",
    "临时库": "车间临时库",
    "车间临时库存": "车间临时库",
    "车间库": "车间临时库",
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
WAREHOUSE_CONTEXT_STATE_KEY = "warehouse_query_context"
ACCOUNT_PERMISSION_CONTEXT_STATE_KEY = "account_permission_query_context"
PART_STATUS_CONTEXT_STATE_KEY = "part_status_query_context"
PART_STATUS_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_EXPLICIT_PART_RE = re.compile(
    r"(?:零件号|零件编号|零件|part\s*no|partNo)\s*[:：]?\s*([A-Za-z0-9_.-]{2,})",
    re.I,
)
PART_STATUS_TRAILING_PART_RE = re.compile(
    r"([A-Za-z0-9_.-]{2,})\s*(?:零件号|零件编号|零件)",
    re.I,
)
PART_STATUS_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:[A-Z][A-Z0-9]{0,7}[-_][A-Z0-9]{1,16}|[A-Z]{1,8}\d{1,16})(?![A-Za-z0-9_.-])",
    re.I,
)
INCOMPLETE_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:[A-Z]{1,8}\d*[-_]?|[A-Z][A-Z0-9]{0,7}[-_][A-Z]*)(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_PROJECT_RE = re.compile(
    r"(?:项目号|项目编号|项目|project\s*no|projectNo)\s*[:：]?\s*([A-Za-z0-9_.-]{2,})",
    re.I,
)
PART_STATUS_QUERY_KEYWORDS = (
    "零件状态",
    "零件进度",
    "状态查询",
    "当前状态",
    "到哪了",
    "到哪一步",
    "进行到哪",
    "流转到哪",
    "是否入库",
    "有没有入库",
    "是否发货",
    "有没有发货",
    "待开工",
    "待排产",
)
PART_STATUS_PART_CODE_EXCLUSIONS = {
    "ERP",
    "API",
    "AI",
    "APS",
    "PO",
    "PR",
    "WO",
}
WAREHOUSE_LIST_KEYWORDS = (
    "有哪些仓库",
    "哪些仓库",
    "仓库列表",
    "都有哪些库",
    "有什么仓库",
    "都有什么仓库",
    "当前仓库",
    "当前都有什么库",
    "查看仓库",
    "看仓库",
    "查仓库",
)
WAREHOUSE_MOLD_LIST_KEYWORDS = ("模具号", "模号", "哪些模具", "哪些模号", "有哪些模具")
WAREHOUSE_GENERIC_MOLD_LIST_KEYWORDS = ("有什么", "有哪些", "库存", "查库", "查询", "查看", "查一下", "看看")
WAREHOUSE_STRICT_PART_DETAIL_KEYWORDS = ("零件", "明细")
WAREHOUSE_PART_DETAIL_KEYWORDS = ("零件", "明细", "有什么", "有哪些", "库存", "查库")
WAREHOUSE_CONTEXT_MOLD_REFERENCES = ("这个模具", "该模具", "刚才那个模具", "上一个模具", "它")
WAREHOUSE_ITEM_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?=[A-Za-z0-9_.-]*\d)[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_ITEM_CODE_EXCLUSIONS = {"ERP", "PO", "PR", "WO"}
ACCOUNT_PERMISSION_QUERY_KEYWORDS = (
    "权限",
    "账户",
    "账号",
    "角色",
    "菜单",
    "授权",
    "为什么不能",
    "为什么没有",
    "permission",
    "role",
)
SCHEDULING_QUERY_KEYWORDS = (
    "排产",
    "预排产",
    "待排产",
    "正式排产",
    "排程",
    "工序",
    "工时",
    "机台",
    "设备",
    "甘特",
    "风险",
    "延期",
    "负载",
    "异常",
    "插单",
    "急单",
    "项目进度",
    "模具进度",
    "工艺调整",
    "路线调整",
    "委外建议",
    "委外供应商",
    "产能",
    "生产计划",
    "APS",
    "schedule",
    "scheduling",
)
SCHEDULING_WRITE_KEYWORDS = (
    "正式排产",
    "批量排产",
    "下达",
    "落库",
    "formal schedule",
)
SCHEDULING_TEXT_CONFIRM_KEYWORDS = (
    "确认",
    "确定",
    "同意",
    "执行",
    "提交",
    "confirm",
    "approved",
)
SCHEDULING_ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:WO[A-Za-z0-9_.-]{4,}|\d{4,}-[A-Za-z]\d+)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_PREPLAN_SESSION_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PP[A-Za-z0-9_.-]{4,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_FULL_PART_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+-[A-Za-z0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(M\d{6}-P\d+)(?![A-Za-z0-9_.-])",
    re.I,
)
SCHEDULING_PART_TOKEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+){0,4}$")
PRODUCTION_PLANNER_SMALLTALK = {
    "hi",
    "hello",
    "你好",
    "您好",
    "谢谢",
    "好的",
    "收到",
    "测试",
}
PRODUCTION_PLANNER_CONTEXT_MARKERS = (
    "排产",
    "生产计划",
    "production_planner",
    "scheduling_user",
    "scheduler",
)
PROCUREMENT_FILE_EXTENSIONS = {".xls", ".xlsx", ".csv"}
SUPPLIER_INQUIRY_REPLY_PATH = "/api/procurement/supplier-inquiries/{inquiry_id}/reply"
DEFAULT_RECEIVE_SITE_OPTIONS = [
    {
        "receiveSiteId": 1,
        "receiveSiteName": "青岛",
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": "青岛",
    },
    {
        "receiveSiteId": 2,
        "receiveSiteName": "江苏",
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": "江苏",
    },
]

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
        if active_role_key == "production_planner" and self._is_scheduling_text_confirmation(clean_content):
            pending = snapshot.state.get("scheduling_pending_confirmation")
            if isinstance(pending, dict) and pending.get("actionType"):
                return await self._run_scheduling_action_from_pending(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    pending=pending,
                    content=clean_content,
                )
        if active_role_key == "production_planner" and self._production_planner_should_write_scheduling(clean_content):
            return await self._scheduling_action_confirmation_from_text(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
            )
        if active_role_key == "production_planner" and (
            self._production_planner_should_query_scheduling(clean_content)
            or self._production_planner_should_continue_scheduling(snapshot, clean_content)
        ):
            intent = self._infer_scheduling_query_intent(clean_content)
            context = self._scheduling_context(snapshot)
            if (
                intent == "list_orders"
                and str(context.get("pendingIntent") or "") == "part_operations"
                and self._extract_scheduling_part_no(clean_content, context=context)
            ):
                intent = "part_operations"
            return await self._query_scheduling_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                routed_query=clean_content,
                routed_payload={
                    "intent": intent,
                    "filters": self._scheduling_filters_from_text(clean_content, context=context),
                },
                bearer_token=bearer_token,
            )
        if active_role_key == "production_planner":
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.domain_only",
                assistant_message=(
                    "当前排产人员 AI 对话已关闭通用 LLM 兜底，只处理排产域确定性入口。"
                    "可以问“查看待排产工单”“查看某工单工序/工时”“查看机台排程”；"
                    "如果要生成生产工单，请在排产人员对话里输入“哪些工单可下达”触发工单候选卡片。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        if active_role_key == "outsource_manager":
            l1_route = route_outsource_manager_message(
                clean_content,
                extract_query=lambda: self._extract_outsource_query(clean_content),
                extract_project_no=lambda: extract_project_no(clean_content),
            )
            if l1_route.category == "chat" and self._should_rerun_outsource_query(snapshot, clean_content):
                repeat_question = self._resolve_outsource_repeat_question(snapshot, clean_content)
                skill_decision = SkillRoutingDecision(
                    skill_name="outsource_query",
                    query=self._extract_outsource_query(repeat_question),
                    source="outsource_l1.repeat",
                )
                return await self._query_outsource_status(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    content=repeat_question,
                    bearer_token=bearer_token,
                    routed_query=skill_decision.query,
                )
            if l1_route.category == "chat":
                return await self._chat_with_llm(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    actor_role=actor_role,
                )
            if l1_route.category == "action" and not l1_route.skill_name:
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="outsource.action.missing_intent",
                    assistant_message=(
                        "已识别为委外写操作，但未匹配到具体动作。"
                        "请补充项目号（如 E26-0001）或模具号（如 M250238），并说明要执行："
                        "项目决策、询价加工商、定标选标、原料发料或成品收货。"
                    ),
                    status=str(snapshot.state.get("status") or "created"),
                )
            skill_decision = SkillRoutingDecision(
                skill_name=l1_route.skill_name,
                query=l1_route.query,
                payload=l1_route.payload,
                source=l1_route.source,
            )
        else:
            skill_decision = await self._route_skill_with_llm(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                active_role_key=active_role_key,
                actor_role=actor_role,
            )
        if not self._can_use_skill(active_role, skill_decision.skill_name):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.role_skill",
                assistant_message=self._role_skill_denied_message(active_role, skill_decision.skill_name),
                status=str(snapshot.state.get("status") or "created"),
            )
        if skill_decision.skill_name == "part_status_query":
            return await self._query_part_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name == "account_permission_query":
            return await self._query_account_permission(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name in {
            "warehouse_list",
            "warehouse_mold_query",
            "warehouse_part_query",
            "warehouse_query",
        }:
            if not self._can_use_warehouse_query(snapshot, actor_role):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.warehouse_query",
                    assistant_message="当前会话没有仓库库存查询权限，请使用仓库人员常驻会话。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            if (
                skill_decision.skill_name == "warehouse_list"
                or str((skill_decision.payload or {}).get("intent") or "") == "list_warehouses"
            ):
                result = warehouse_list_result(clean_content)
                return await self._warehouse_query_response(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="warehouse.query.list_warehouses",
                    result=result,
                )
            return await self._query_warehouse_inventory(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                skill_name=skill_decision.skill_name or "warehouse_query",
                payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name == "outsource_query":
            if not role_capability(active_role, "outsourceManagement", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.outsource_query",
                    assistant_message="当前会话没有委外主管查询权限，请从委外主管 AI 对话入口进入。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            query_content = clean_content
            if is_outsource_query_repeat_request(clean_content):
                query_content = self._resolve_outsource_repeat_question(snapshot, clean_content)
            return await self._query_outsource_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=query_content,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
            )
        if skill_decision.skill_name == "outsource_followup":
            if not role_capability(active_role, "outsourceManagement", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.outsource_followup",
                    assistant_message="当前会话没有委外跟单权限，请从委外主管 AI 对话入口进入。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._run_outsource_followup(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
            )
        if skill_decision.skill_name == "outsource_exception":
            if not role_capability(active_role, "outsourceManagement", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.outsource_exception",
                    assistant_message="当前会话没有委外异常处理权限，请从委外主管 AI 对话入口进入。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._run_outsource_exception(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
            )
        if skill_decision.skill_name and skill_decision.skill_name.startswith("outsource_action."):
            if not role_capability(active_role, "outsourceManagement", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.outsource_action",
                    assistant_message="当前会话没有委外写操作权限，请从委外主管 AI 对话入口进入。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._run_outsource_action(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                skill_name=skill_decision.skill_name.removeprefix("outsource_action."),
                payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name == "scheduling_query":
            if not role_capability(active_role, "schedulingQuery", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.scheduling_query",
                    assistant_message="当前会话没有排产查询权限，请从排产人员AI对话入口进入。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._query_scheduling_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
                routed_payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name and skill_decision.skill_name.startswith("scheduling_action."):
            if not role_capability(active_role, "schedulingAction", False):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.scheduling_action",
                    assistant_message="当前会话没有排产操作权限，请从排产人员 AI 对话入口进入并通过确认卡操作。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._scheduling_action_confirmation(
                snapshot=snapshot,
                trace_id=trace_id,
                action_type=self._scheduling_action_type_for_skill(
                    skill_decision.skill_name.removeprefix("scheduling_action.")
                ),
                action=skill_decision.skill_name.removeprefix("scheduling_action."),
                values=skill_decision.payload or {},
                reason="llm_tool_call_requires_user_confirmation",
            )
        if skill_decision.skill_name == "procurement_query":
            if not policy.allows(CAPABILITY_PROCUREMENT_QUERY):
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="permission.denied.procurement_query",
                    assistant_message="当前角色不能查询采购订单和明细。请使用采购人员账号登录。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            return await self._query_procurement_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                actor_role=actor_role,
                routed_query=skill_decision.query,
                routed_payload=skill_decision.payload or {},
            )
        if skill_decision.skill_name and skill_decision.skill_name.startswith("procurement_action."):
            return await self._run_procurement_action(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                skill_name=skill_decision.skill_name.removeprefix("procurement_action."),
                payload=skill_decision.payload or {},
                active_role_key=active_role_key,
            )

        if skill_decision.source == "fallback" and self._has_procurement_intent(clean_content):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.unavailable",
                assistant_message=(
                    "当前对话只开放采购查询能力。你可以问“查一下我的采购订单”、"
                    "“POxxx 的订单明细”或“我的供应商接单任务”。采购文件上传下单功能当前未开放。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        return await self._chat_with_llm(snapshot=snapshot, trace_id=trace_id, actor_role=actor_role)

    async def _run_procurement_workflow(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        attachments: list[AttachmentRef],
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        settings = get_settings()
        try:
            attachment, file_path = self._resolve_procurement_attachment(snapshot, attachments)
        except ValueError as exc:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.missing_file",
                assistant_message=str(exc),
                status=str(snapshot.state.get("status") or "created"),
            )

        local_publish = await self._try_publish_local_purchase_order(
            snapshot=snapshot,
            trace_id=trace_id,
            content=content,
            attachment=attachment,
            file_path=file_path,
        )
        if local_publish is not None:
            return local_publish

        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        if not workflow_token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.missing_token",
                assistant_message=(
                    "已识别为采购流程，但没有可用的采购系统 token。请在后端 .env 中配置 "
                    "PROCUREMENT_TOKEN，或确认当前请求携带了可被采购系统识别的登录态 token。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )

        if not settings.procurement_base_url.strip():
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.missing_config",
                assistant_message=(
                    "已识别为采购流程，但尚未配置采购系统地址。请在后端环境变量中设置 "
                    "PROCUREMENT_BASE_URL，指向提供 /design/upload、/purchase、/material "
                    "接口的后端网关。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )

        workflow_state = {
            "base_url": settings.procurement_base_url.strip(),
            "token": workflow_token,
            "file_path": str(file_path),
            "sheet_type": settings.procurement_sheet_type,
            "receive_site_options": self._procurement_receive_site_options(
                settings.procurement_receive_site_options
            ),
        }
        # 采购工作流是同步 LangGraph 代码，放入工作线程执行，
        # 避免阻塞 FastAPI 事件循环。
        await self.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
        await self._publish(
            "workflow.procurement.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "workflow": "procurement",
                "intent": content,
                "file_id": attachment.file_id,
                "filename": attachment.original_filename,
                "file_path": str(file_path),
                "sheet_type": settings.procurement_sheet_type,
            },
        )

        try:
            result = await asyncio.to_thread(run_procurement_workflow, workflow_state)
        except ProcurementReceiveSiteRequired as exc:
            return await self._pause_for_receive_site(
                snapshot=snapshot,
                trace_id=trace_id,
                payload=exc.payload,
                resume_state=exc.resume_state,
            )
        except ProcurementSupplierConfirmationRequired as exc:
            return await self._pause_for_supplier_confirmation(
                snapshot=snapshot,
                trace_id=trace_id,
                payload=exc.payload,
                resume_state=exc.resume_state,
            )
        except Exception as exc:
            failure_message = self._procurement_failure_message(exc)
            await self.session_state.patch_state(
                str(snapshot.id),
                {
                    "status": "procurement_failed",
                    "procurement_error": str(exc),
                },
            )
            await self._publish(
                "workflow.procurement.failed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "workflow": "procurement",
                    "error": str(exc),
                    "file_id": attachment.file_id,
                    "filename": attachment.original_filename,
                },
            )
            return await self._assistant_only(
                snapshot=await self.session_state.get_session(str(snapshot.id)),
                trace_id=trace_id,
                decision="workflow.procurement.failed",
                assistant_message=failure_message,
                status="procurement_failed",
            )

        return await self._complete_procurement_workflow(
            snapshot=snapshot,
            trace_id=trace_id,
            result=result,
        )

    async def _try_publish_local_purchase_order(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        attachment: AttachmentRef,
        file_path: Path,
    ) -> AgentMessageResponse | None:
        supplier_start, supplier_end = self._supplier_range_from_content(content)
        supplier_category = self._supplier_category_from_content(content)
        service = ProcurementOrderService(async_session_factory)
        try:
            result = await service.publish_purchase_order_from_file(
                buyer_user_id=snapshot.user_id,
                source_session_id=snapshot.id,
                file_path=file_path,
                source_file_id=attachment.file_id,
                source_filename=attachment.original_filename,
                supplier_category=supplier_category,
                supplier_start=supplier_start,
                supplier_end=supplier_end,
            )
        except ValueError as exc:
            error = str(exc)
            if "未找到明细表头" in error or "不支持的采购文件格式" in error:
                return None
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.local_order_failed",
                assistant_message=f"采购单发布失败：{error}",
                status=str(snapshot.state.get("status") or "created"),
            )

        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_order_published",
                "procurement_order": result.get("order"),
            },
        )
        await self._publish(
            "workflow.procurement.purchase_order_published",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        await self._notify_supplier_resident_sessions(
            assignments=result.get("assignments"),
            trace_id=trace_id,
        )
        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.purchase_order_published",
            assistant_message=self._local_purchase_order_message(result),
            status="procurement_order_published",
        )

    async def _notify_supplier_resident_sessions(
        self,
        *,
        assignments: Any,
        trace_id: str,
    ) -> None:
        for assignment in self._list_dicts(assignments):
            if assignment.get("status") != "published":
                continue
            supplier_auth_user_id = assignment.get("supplierAuthUserId")
            if not supplier_auth_user_id:
                continue
            user = await self.session_state.ensure_auth_user_identity(
                UUID(str(supplier_auth_user_id))
            )
            resident = await self.session_state.ensure_supplier_resident_session(
                user_id=user.id
            )
            resident_orders = self._list_dicts(resident.state.get("supplier_orders"))
            next_orders = [
                item for item in resident_orders if str(item.get("id")) != str(assignment.get("id"))
            ]
            next_orders.insert(0, assignment)
            resident = await self.session_state.patch_state(
                str(resident.id),
                {
                    "status": "supplier_resident_active",
                    **role_state_payload("supplier"),
                    "supplier_orders": next_orders[:50],
                },
            )
            await self._append_role_proactive_message(
                snapshot=resident,
                trace_id=trace_id,
                topic="supplier_inquiry_received",
                content=self._supplier_resident_order_message(assignment),
                payload={"assignment": assignment},
            )
            await self._publish(
                "workflow.supplier.order_received",
                snapshot=resident,
                trace_id=trace_id,
                payload={"assignment": assignment},
            )

    async def _notify_supplier_followup_request(
        self,
        *,
        action_payload: dict[str, Any],
        result: dict[str, Any],
        trace_id: str,
    ) -> None:
        order_supplier_id = self._first_text(
            action_payload,
            (
                "agentOrderSupplierId",
                "agent_order_supplier_id",
                "projectionOrderSupplierId",
                "projection_order_supplier_id",
                "orderSupplierId",
                "order_supplier_id",
            ),
        )
        if not order_supplier_id:
            return
        try:
            procurement_orders = ProcurementOrderService(async_session_factory)
            assignment = await procurement_orders.get_supplier_order_by_id(
                order_supplier_id=order_supplier_id,
                active_only=True,
            )
        except (TypeError, ValueError):
            return
        if assignment is None:
            return

        residents: list[SessionSnapshot] = []
        supplier_auth_user_id = assignment.get("supplierAuthUserId")
        if supplier_auth_user_id:
            try:
                user = await self.session_state.ensure_auth_user_identity(
                    UUID(str(supplier_auth_user_id)),
                )
            except ValueError:
                user = None
            if user is not None:
                residents.append(
                    await self.session_state.ensure_supplier_resident_session(user_id=user.id),
                )
        else:
            partner_id = self._supplier_partner_id_from_assignment(assignment)
            if partner_id is not None:
                residents.extend(
                    await self.session_state.find_supplier_resident_sessions_by_partner_id(partner_id),
                )
        if not residents:
            return

        idempotency_key = str(
            result.get("idempotencyKey") or action_payload.get("eventId") or "",
        ).strip()
        content = self._supplier_followup_request_message(assignment, action_payload)
        seen_session_ids: set[str] = set()
        for resident in residents:
            if str(resident.id) in seen_session_ids:
                continue
            seen_session_ids.add(str(resident.id))
            state = dict(resident.state or {})
            event_at = datetime.now(UTC).isoformat()
            order_session_summary: dict[str, Any] | None = None
            order_session_message_recorded = False
            try:
                order_session = await self.session_state.ensure_supplier_order_followup_session(
                    user_id=resident.user_id,
                    assignment=assignment,
                    extra_state={
                        **role_state_payload("supplier"),
                        **self._supplier_partner_state_from_resident(state),
                    },
                )
            except ValueError:
                order_session = None
            if order_session is not None:
                order_state = dict(order_session.state or {})
                order_messages = self._list_dicts(order_state.get("messages"))
                order_already_recorded = bool(
                    idempotency_key
                    and any(
                        str(item.get("followupIdempotencyKey") or "") == idempotency_key
                        for item in order_messages
                    )
                )
                order_message = {
                    "id": str(uuid4()),
                    "role": "assistant",
                    "content": content,
                    "supplierOrderId": str(assignment.get("id") or ""),
                    "followupIdempotencyKey": idempotency_key or None,
                    "followupRequest": action_payload,
                    "created_at": event_at,
                }
                next_order_messages = (
                    order_messages if order_already_recorded else [*order_messages, order_message]
                )
                updated_order_session = await self.session_state.patch_state(
                    str(order_session.id),
                    {
                        "status": "supplier_order_followup_active",
                        "supplier_order": assignment,
                        "supplierOrder": assignment,
                        "messages": next_order_messages[-100:],
                        "unread": True,
                    },
                )
                order_session_summary = self._supplier_order_followup_session_summary(
                    updated_order_session,
                    assignment,
                    event_at=event_at,
                )
                if not order_already_recorded:
                    order_session_message_recorded = True
                    await self._publish(
                        "message.assistant.created",
                        snapshot=updated_order_session,
                        trace_id=trace_id,
                        payload=order_message,
                    )

            current_orders = self._list_dicts(state.get("supplier_orders"))
            assignment_id = str(assignment.get("id") or "")
            next_orders = [
                item for item in current_orders if str(item.get("id") or "") != assignment_id
            ]
            next_orders.insert(0, assignment)

            current_messages = self._list_dicts(state.get("messages"))
            already_recorded = bool(
                idempotency_key
                and any(
                    str(item.get("followupIdempotencyKey") or "") == idempotency_key
                    for item in current_messages
                )
            )
            message = {
                "id": str(uuid4()),
                "role": "assistant",
                "content": content,
                "supplierOrderId": assignment_id,
                "followupIdempotencyKey": idempotency_key or None,
                "followupRequest": action_payload,
                "created_at": event_at,
            }
            next_messages = current_messages if already_recorded else [*current_messages, message]
            current_linked_sessions = self._list_dicts(state.get("supplier_order_sessions"))
            next_linked_sessions = current_linked_sessions
            if order_session_summary is not None:
                next_linked_sessions = [
                    item
                    for item in current_linked_sessions
                    if str(item.get("sessionId") or "") != str(order_session_summary.get("sessionId") or "")
                ]
                next_linked_sessions.insert(0, order_session_summary)
            updated = await self.session_state.patch_state(
                str(resident.id),
                {
                    "status": "supplier_resident_active",
                    **role_state_payload("supplier"),
                    "supplier_orders": next_orders[:50],
                    "supplier_order_sessions": next_linked_sessions[:50],
                    "messages": next_messages[-80:],
                    "unread": True,
                },
            )
            if not already_recorded:
                await self._publish(
                    "message.assistant.created",
                    snapshot=updated,
                    trace_id=trace_id,
                    payload=message,
                )
            if order_session_summary is not None and order_session_message_recorded:
                await self._publish(
                    "workflow.supplier.order_followup_session.updated",
                    snapshot=updated,
                    trace_id=trace_id,
                    payload={
                        "session": order_session_summary,
                        "followupRequest": action_payload,
                    },
                )
            if already_recorded:
                continue
            await self._publish(
                "workflow.supplier.followup_requested",
                snapshot=updated,
                trace_id=trace_id,
                payload={
                    "assignment": assignment,
                    "request": action_payload,
                    "result": result,
                },
            )

    def _supplier_followup_request_message(
        self,
        assignment: dict[str, Any],
        action_payload: dict[str, Any],
    ) -> str:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        order_no = (
            self._first_text(action_payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order_payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order, ("orderNo", "purchaseOrderNo"))
            or "当前订单"
        )
        supplier_name = assignment.get("supplierName") or payload.get("supplierName") or "供应商"
        message = self._first_text(action_payload, ("message", "summary", "remark"))
        if not message:
            deadline = self._first_text(
                action_payload,
                ("deadlineDate", "deadline", "requiredDeliveryDate"),
            )
            deadline_text = f"按 {deadline} 交付" if deadline else "按订单交期交付"
            message = f"请确认该订单能否{deadline_text}，并反馈当前进度和异常情况。"
        return f"采购员发起跟单：{supplier_name}，订单 {order_no}。{message}"

    def _supplier_partner_state_from_resident(self, state: dict[str, Any]) -> dict[str, Any]:
        partner_state: dict[str, Any] = {}
        for key in ("erpPartnerId", "erpPartnerName"):
            value = state.get(key)
            if value is not None and str(value).strip():
                partner_state[key] = value
        return partner_state

    def _supplier_order_followup_session_summary(
        self,
        snapshot: SessionSnapshot,
        assignment: dict[str, Any],
        *,
        event_at: str,
    ) -> dict[str, Any]:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_no = (
            self._first_text(payload, ("orderNo", "purchaseOrderNo"))
            or self._first_text(order, ("orderNo", "purchaseOrderNo"))
        )
        return {
            "sessionId": str(snapshot.id),
            "title": snapshot.title or "采购跟单",
            "roleResidentKey": "supplier",
            "conversationKind": "supplier_order",
            "hasUnread": True,
            "updatedAt": event_at,
            "orderSupplierId": str(assignment.get("id") or ""),
            "purchaseOrderId": str(
                order.get("id")
                or assignment.get("purchaseOrderId")
                or payload.get("purchaseOrderId")
                or ""
            ),
            "orderNo": order_no,
        }

    def _first_text(self, source: dict[str, Any], keys: tuple[str, ...]) -> str | None:
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                text = str(value).strip()
                if text:
                    return text
        return None

    def _supplier_partner_id_from_assignment(self, assignment: dict[str, Any]) -> int | None:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
        for value in (
            supplier.get("partnerId"),
            supplier.get("externalSupplierId"),
            payload.get("partnerId"),
            payload.get("externalSupplierId"),
            assignment.get("partnerId"),
            assignment.get("externalSupplierId"),
        ):
            try:
                if value not in (None, ""):
                    return int(str(value))
            except (TypeError, ValueError):
                continue
        return None

    async def _append_role_proactive_message(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        topic: str,
        content: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        profile = self._active_role_profile(snapshot)
        profile_payload = role_profile_payload(profile)
        await self._append_message(
            snapshot=snapshot,
            role="assistant",
            content=content,
            trace_id=trace_id,
            event_type="message.assistant.created",
        )
        await self._publish(
            "workflow.role.proactive_message_created",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "topic": topic,
                "roleProfile": profile_payload,
                "payload": payload or {},
            },
        )

    def _supplier_resident_order_message(self, assignment: dict[str, Any]) -> str:
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        order_no = payload.get("orderNo") or order.get("orderNo") or "当前订单"
        requires_price = payload.get("requiresPrice") is not False
        details = payload.get("details")
        detail_count = len(details) if isinstance(details, list) else 0
        action = "询价" if requires_price else "下单确认"
        return f"收到新的{action}：{order_no}，共 {detail_count} 条明细，请在下方表格处理。"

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
        structured_payload = routed_payload if isinstance(routed_payload, dict) else {}
        structured_filters = structured_payload.get("filters")
        structured_filters = structured_filters if isinstance(structured_filters, dict) else {}
        has_structured_order_filter = any(
            str(structured_filters.get(key) or "").strip() for key in ("orderNo", "order_no")
        )
        query = (routed_query or "").strip() or self._extract_procurement_query(content)
        if (
            self._procurement_detail_query_missing_explicit_order_no(content, query)
            and not has_structured_order_filter
        ):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="procurement.query.missing_order_no",
                assistant_message=(
                    "查询订单明细需要在消息里带上具体采购订单号，例如："
                    "PO20260606002 订单明细。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        settings = get_settings()
        query = self._resolve_procurement_followup_query(snapshot, content, query)
        await self._publish(
            "workflow.procurement.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query},
        )
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        result = await asyncio.to_thread(
            run_procurement_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            intent=str(structured_payload.get("intent") or "") or None,
            filters=structured_filters,
            timeout=settings.llm_timeout_seconds,
        )
        if actor_role:
            result["viewerRole"] = actor_role.strip().lower()
        context_patch = self._procurement_query_context_patch(result)
        if context_patch:
            await self.session_state.patch_state(str(snapshot.id), context_patch)
            snapshot = SessionSnapshot(
                id=snapshot.id,
                user_id=snapshot.user_id,
                title=snapshot.title,
                state={**snapshot.state, **context_patch},
            )
        await self._publish(
            "workflow.procurement.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        widgets = self._procurement_query_widgets(result)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="procurement.query",
            assistant_message=self._procurement_query_message(result, structured=bool(widgets)),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._procurement_query_ui_actions(result),
            widgets=widgets,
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
        payload = self._part_status_payload_from_context(snapshot, content, payload)
        mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
        part_no = str(payload.get("partNo") or payload.get("part_no") or "").strip()
        project_no = str(payload.get("projectNo") or payload.get("project_no") or "").strip()
        incomplete = self._part_status_incomplete_code_parts(content, mold_no, part_no)
        if incomplete:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="part_status.query.incomplete_code",
                assistant_message=self._incomplete_code_message(incomplete, query_type="part_status"),
                status=str(snapshot.state.get("status") or "created"),
            )
        missing = []
        if not mold_no:
            missing.append("moldNo")
        if not part_no:
            missing.append("partNo")
        if missing:
            part_candidates = self._extract_part_status_part_candidates(content)
            if missing == ["partNo"] and len(part_candidates) > 1:
                candidate_text = "、".join(part_candidates)
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="part_status.query.ambiguous_partNo",
                    assistant_message=(
                        f"识别到多个可能的零件号：{candidate_text}，请确认要查询哪一个零件号。"
                    ),
                    status=str(snapshot.state.get("status") or "created"),
                )
            context = {
                **self._part_status_context(snapshot),
                "lastIntent": "part_status_query",
                "pendingQuery": {
                    "type": "part_status_query",
                    "moldNo": mold_no,
                    "partNo": part_no,
                    "projectNo": project_no,
                    "missing": missing,
                },
                "updatedAt": datetime.now(UTC).isoformat(),
            }
            snapshot = await self._patch_part_status_query_context(snapshot, context)
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"part_status.query.missing_{'_'.join(missing)}",
                assistant_message=self._part_status_missing_message(mold_no, part_no, missing),
                status=str(snapshot.state.get("status") or "created"),
            )

        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.part_status.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "moldNo": mold_no,
                "partNo": part_no,
                "projectNo": project_no,
            },
        )
        result = await asyncio.to_thread(
            run_part_status_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            mold_no=mold_no,
            part_no=part_no,
            project_no=project_no,
            timeout=settings.llm_timeout_seconds,
        )
        await self._publish(
            "workflow.part_status.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        if str(result.get("status") or "ok") in {"ok", "partial"}:
            query = result.get("query") if isinstance(result.get("query"), dict) else {}
            next_context = {
                **self._part_status_context(snapshot),
                "lastIntent": "part_status_query",
                "lastMoldNo": str(query.get("moldNo") or mold_no),
                "lastPartNo": str(query.get("partNo") or part_no),
                "lastProjectNo": str(query.get("projectNo") or project_no),
                "updatedAt": datetime.now(UTC).isoformat(),
            }
            next_context.pop("pendingQuery", None)
            snapshot = await self._patch_part_status_query_context(
                snapshot,
                next_context,
            )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"part_status.query.{result.get('status') or 'ok'}",
            assistant_message=self._part_status_query_message(result),
            status=str(snapshot.state.get("status") or "created"),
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
        context_decision = self._warehouse_decision_from_context(
            snapshot,
            content,
            fallback_skill_name=skill_name,
            fallback_payload=payload,
        )
        payload = context_decision.payload or payload
        intent = str(payload.get("intent") or "").strip()
        if not intent:
            if skill_name == "warehouse_mold_query":
                intent = "list_molds"
            elif skill_name == "warehouse_list":
                intent = "list_warehouses"
            else:
                intent = "list_parts"
        warehouse_name = self._normalize_warehouse_name(
            payload.get("warehouseName") or payload.get("warehouse_name")
        ) or self._extract_warehouse_name(content)
        mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
        mold_no = mold_no or self._extract_warehouse_mold_no(content)
        filters = payload.get("filters") if isinstance(payload.get("filters"), dict) else {}
        part_no = (
            str(
                payload.get("partNo")
                or payload.get("part_no")
                or filters.get("partNo")
                or filters.get("part_no")
                or filters.get("materialNo")
                or filters.get("material_no")
                or ""
            ).strip()
            or self._extract_warehouse_item_code(content)
        )
        if warehouse_name == "闲置库" and intent == "list_molds":
            intent = "list_parts"
        incomplete = self._warehouse_incomplete_code_parts(content, mold_no)
        if incomplete:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="warehouse.query.incomplete_code",
                assistant_message=self._incomplete_code_message(incomplete, query_type="warehouse"),
                status=str(snapshot.state.get("status") or "created"),
            )
        if intent == "find_mold_warehouses" and not mold_no:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="warehouse.query.missing_mold_no",
                assistant_message="跨仓库定位模具号需要先提供模具号。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if intent == "list_parts" and warehouse_name != "闲置库" and not mold_no:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="warehouse.query.missing_mold_no",
                assistant_message=(
                    f"查询{warehouse_name or '该仓库'}零件信息需要提供模具号。"
                    "你也可以先问“这个仓库有哪些模具号”。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )

        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.warehouse.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "skillName": skill_name,
                "intent": intent,
                "warehouseName": warehouse_name,
                "moldNo": mold_no,
                "partNo": part_no,
            },
        )
        result = await asyncio.to_thread(
            run_warehouse_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            skill_name=skill_name,
            intent=intent,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
            part_no=part_no,
            timeout=settings.llm_timeout_seconds,
        )
        await self._publish(
            "workflow.warehouse.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        snapshot = await self._patch_warehouse_query_context(snapshot, result)
        return await self._warehouse_query_response(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"warehouse.query.{result.get('intent') or intent}",
            result=result,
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
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        result = await asyncio.to_thread(
            run_account_permission_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            intent=str(payload.get("intent") or "diagnose"),
            target_user_id=payload.get("targetUserId") or payload.get("target_user_id"),
            role_ids=payload.get("roleIds") or payload.get("role_ids"),
            role_id=payload.get("roleId") or payload.get("role_id"),
            menu_ids=payload.get("menuIds") or payload.get("menu_ids"),
            timeout=min(float(settings.llm_timeout_seconds), 30.0),
        )
        await self._publish(
            "workflow.account.permission.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        interaction = None
        if result.get("status") == "pending_confirmation":
            pending = self._account_permission_pending_change(result)
            if pending:
                snapshot = await self._patch_account_permission_context(snapshot, pending)
                interaction = self._account_permission_interaction(pending)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"account.permission.{result.get('status') or 'ok'}",
            assistant_message=self._account_permission_message(result),
            status=str(snapshot.state.get("status") or "created"),
            interaction=interaction,
            widgets=self._account_permission_widgets(result),
        )

    async def submit_account_permission_apply(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        change_id = str(payload.get("changeId") or payload.get("change_id") or "").strip()
        context = self._account_permission_context(snapshot)
        pending = context.get("pendingChange") if isinstance(context.get("pendingChange"), dict) else {}
        if not change_id or str(pending.get("changeId") or "") != change_id:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="account.permission.missing_pending_change",
                assistant_message="没有找到待确认的账户权限变更，请重新生成确认卡片。",
                status=str(snapshot.state.get("status") or "created"),
            )
        accepted = payload.get("accepted")
        if accepted is False or str(payload.get("action") or "").strip().lower() == "cancel":
            next_context = {**context}
            next_context.pop("pendingChange", None)
            await self.session_state.patch_state(str(snapshot.id), {ACCOUNT_PERMISSION_CONTEXT_STATE_KEY: next_context})
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="account.permission.cancelled",
                assistant_message="已取消账户权限变更，未写入 ERP。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if accepted is not True:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="account.permission.confirmation_required",
                assistant_message="账户权限变更需要明确点击确认后才能写入 ERP。",
                status=str(snapshot.state.get("status") or "created"),
            )
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        result = await asyncio.to_thread(
            apply_account_permission_change,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            pending_change=pending,
            timeout=min(float(settings.llm_timeout_seconds), 30.0),
        )
        await self._publish(
            "workflow.account.permission.apply.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        if result.get("status") == "ok":
            next_context = {**context}
            next_context.pop("pendingChange", None)
            await self.session_state.patch_state(
                str(snapshot.id),
                {ACCOUNT_PERMISSION_CONTEXT_STATE_KEY: next_context},
            )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"account.permission.apply.{result.get('status') or 'ok'}",
            assistant_message=self._account_permission_message(result),
            status=str(snapshot.state.get("status") or "created"),
            widgets=self._account_permission_widgets(result),
        )

    def _account_permission_context(self, snapshot: SessionSnapshot | None) -> dict[str, Any]:
        if snapshot is None:
            return {}
        context = snapshot.state.get(ACCOUNT_PERMISSION_CONTEXT_STATE_KEY)
        return context if isinstance(context, dict) else {}

    def _account_permission_pending_change(self, result: dict[str, Any]) -> dict[str, Any]:
        pending = result.get("pendingChange")
        if not isinstance(pending, dict):
            return {}
        normalized = {**pending}
        if not str(normalized.get("changeId") or "").strip():
            normalized["changeId"] = f"account-permission:{self._stable_hash(normalized)}"
        return normalized

    async def _patch_account_permission_context(
        self,
        snapshot: SessionSnapshot,
        pending_change: dict[str, Any],
    ) -> SessionSnapshot:
        next_context = {
            **self._account_permission_context(snapshot),
            "pendingChange": pending_change,
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        patched_snapshot = await self.session_state.patch_state(
            str(snapshot.id),
            {ACCOUNT_PERMISSION_CONTEXT_STATE_KEY: next_context},
        )
        if isinstance(patched_snapshot, SessionSnapshot):
            return patched_snapshot
        return SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, ACCOUNT_PERMISSION_CONTEXT_STATE_KEY: next_context},
        )

    def _account_permission_interaction(self, pending_change: dict[str, Any]) -> dict[str, Any]:
        change_id = str(pending_change.get("changeId") or "").strip()
        return {
            "id": f"account-permission-apply:{change_id or self._stable_hash(pending_change)}",
            "type": "approval",
            "title": "确认账户权限变更",
            "message": f"确认后会写入 ERP。{self._account_permission_change_summary(pending_change)}",
            "actionType": "account.permission.apply",
            "riskLevel": "high",
            "values": {"changeId": change_id},
            "submitLabel": "确认写入",
        }

    def _account_permission_change_summary(self, pending_change: dict[str, Any]) -> str:
        operation = str(pending_change.get("operation") or "")
        if operation == "assign_user_roles":
            target_user_id = pending_change.get("targetUserId")
            before_roles = self._list_any(pending_change.get("beforeRoleIds"))
            after_roles = self._list_any(pending_change.get("afterRoleIds"))
            return f"用户 {target_user_id} 的角色将从 {before_roles} 调整为 {after_roles}。"
        if operation == "update_role_menus":
            role_id = pending_change.get("roleId")
            before_menus = self._list_any(pending_change.get("beforeMenuIds"))
            after_menus = self._list_any(pending_change.get("afterMenuIds"))
            return f"角色 {role_id} 的菜单权限将从 {len(before_menus)} 项调整为 {len(after_menus)} 项。"
        return "请核对本次账户权限变更。"

    def _account_permission_message(self, result: dict[str, Any]) -> str:
        message = str(result.get("message") or "").strip()
        if message:
            return message
        status = str(result.get("status") or "")
        if status == "ok":
            return "账户权限操作已完成。"
        if status == "pending_confirmation":
            return "已生成权限变更预览，请确认后再写入 ERP。"
        return "账户权限操作失败，请检查返回信息。"

    def _account_permission_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return []

    async def _query_outsource_status(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        routed_query: str | None = None,
    ) -> AgentMessageResponse:
        query = (routed_query or "").strip() or self._extract_outsource_query(content)

        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.outsource.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query},
        )
        result = await asyncio.to_thread(
            run_outsource_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            timeout=settings.llm_timeout_seconds,
        )
        context_patch = self._outsource_query_context_patch(content, result)
        if context_patch:
            await self.session_state.patch_state(str(snapshot.id), context_patch)
            snapshot = SessionSnapshot(
                id=snapshot.id,
                user_id=snapshot.user_id,
                title=snapshot.title,
                state={**snapshot.state, **context_patch},
            )
        await self._publish(
            "workflow.outsource.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        widgets = self._outsource_query_widgets(result)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"outsource.query.{result.get('intent') or 'read'}",
            assistant_message=self._outsource_query_message(result, structured=bool(widgets)),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._outsource_query_ui_actions(result),
            widgets=widgets,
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
        query = (routed_query or "").strip() or self._extract_outsource_query(content)
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.outsource.followup.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query},
        )
        result = await asyncio.to_thread(
            run_outsource_followup_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            timeout=settings.llm_timeout_seconds,
        )
        await self._publish(
            "workflow.outsource.followup.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        widgets = self._outsource_query_widgets(result)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"outsource.followup.{result.get('intent') or 'progress'}",
            assistant_message=self._outsource_followup_message(result, structured=bool(widgets)),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._outsource_query_ui_actions(result),
            widgets=widgets,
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
        query = (routed_query or "").strip() or self._extract_outsource_query(content)
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.outsource.exception.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query},
        )
        result = await asyncio.to_thread(
            run_outsource_exception_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            timeout=settings.llm_timeout_seconds,
        )
        await self._publish(
            "workflow.outsource.exception.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        widgets = self._outsource_query_widgets(result) if result.get("mode") == "list" else []
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"outsource.exception.{result.get('mode') or 'handle'}",
            assistant_message=self._outsource_exception_message(result, structured=bool(widgets)),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._outsource_query_ui_actions(result) if widgets else [],
            widgets=widgets,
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
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        if not workflow_token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="outsource.action.missing_token",
                assistant_message="委外写操作必须使用 ERP 当前登录 token，不能用 Agent 本地账号代替。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if not settings.procurement_base_url.strip():
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="outsource.action.missing_config",
                assistant_message="尚未配置 ERP 地址，不能执行委外写操作。",
                status=str(snapshot.state.get("status") or "created"),
            )

        await self._publish(
            "workflow.outsource.action.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"skillName": skill_name, "request": payload},
        )
        if skill_name == "sequence":
            actions = payload.get("actions")
            action_list = [str(item) for item in actions] if isinstance(actions, list) else []
            result = await asyncio.to_thread(
                run_outsource_action_sequence,
                base_url=settings.procurement_base_url.strip(),
                token=workflow_token,
                question=content,
                actions=action_list,
                payload=payload,
                timeout=settings.llm_timeout_seconds,
            )
        else:
            result = await asyncio.to_thread(
                run_outsource_action_skill,
                base_url=settings.procurement_base_url.strip(),
                token=workflow_token,
                skill_name=skill_name,
                question=content,
                payload=payload,
                timeout=settings.llm_timeout_seconds,
            )
        await self._publish(
            "workflow.outsource.action.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"outsource.action.{skill_name}",
            assistant_message=self._outsource_action_message(result),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._outsource_action_ui_actions(result),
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
        structured_payload = routed_payload if isinstance(routed_payload, dict) else {}
        structured_filters = structured_payload.get("filters")
        structured_filters = structured_filters if isinstance(structured_filters, dict) else {}
        structured_filters = self._scheduling_filters_from_state(
            snapshot,
            intent=str(structured_payload.get("intent") or ""),
            filters=structured_filters,
        )
        query = (routed_query or "").strip()
        intent = str(structured_payload.get("intent") or "") or self._infer_scheduling_query_intent(content)
        context = self._scheduling_context(snapshot)
        text_filters = self._scheduling_filters_from_text(content, context=context)
        structured_filters = {**text_filters, **structured_filters}
        if intent == "preplan_result" and not str(structured_filters.get("preplanSessionId") or "").strip():
            preplan = snapshot.state.get("scheduling_preplan")
            if isinstance(preplan, dict):
                session_id = str(
                    preplan.get("sessionId")
                    or preplan.get("preplanSessionId")
                    or ""
                ).strip()
                if session_id:
                    structured_filters = {**structured_filters, "preplanSessionId": session_id}
        mold = str(structured_filters.get("mold") or "").strip().upper()
        part = str(structured_filters.get("part") or "").strip().upper()
        if mold and part:
            structured_filters = {**structured_filters, "mold": mold, "part": self._scheduling_part_item(mold, part)}
        elif mold:
            structured_filters = {**structured_filters, "mold": mold}
        if intent == "part_operations" and not str(structured_filters.get("part") or "").strip():
            requested_order = str(structured_filters.get("order") or "").strip()
            order_match = SCHEDULING_ORDER_CODE_RE.search(content)
            if order_match and not requested_order:
                requested_order = order_match.group(0).upper()
                structured_filters = {**structured_filters, "order": requested_order}
            last_order = str(context.get("lastOrder") or "").strip()
            last_part = str(context.get("lastPart") or "").strip()
            if last_part and (not requested_order or not last_order or requested_order == last_order):
                structured_filters = {**structured_filters, "part": last_part}
            if not requested_order and not str(structured_filters.get("part") or "").strip() and mold:
                pending_context = {
                    **context,
                    "pendingIntent": "part_operations",
                    "lastMold": mold,
                    "updatedAt": datetime.now(UTC).isoformat(),
                }
                await self.session_state.patch_state(str(snapshot.id), {"scheduling_context": pending_context})
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="scheduling.query.missing_part",
                    assistant_message=(
                        f"要查模具 {mold} 的未排产工序，还需要零件号。"
                        "请回复零件号，例如 UB-07；也可以直接说：模具号 M250238-P4，零件号 UB-07，查询未排产工序。"
                    ),
                    status=str(snapshot.state.get("status") or "created"),
                )
            structured_payload = {**structured_payload, "intent": intent, "filters": structured_filters}
        settings = get_settings()
        await self._publish(
            "workflow.scheduling.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query, "payload": structured_payload},
        )
        workflow_token = self._procurement_token(bearer_token, settings.scheduling_api_token)
        result = await asyncio.to_thread(
            run_scheduling_query_skill,
            base_url=settings.scheduling_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            intent=intent or None,
            filters=structured_filters,
            timeout=settings.scheduling_timeout_seconds,
            write_timeout=(
                getattr(settings, "scheduling_write_timeout_seconds", settings.scheduling_timeout_seconds)
                if intent == "preplan_preview"
                else settings.scheduling_timeout_seconds
            ),
        )
        context_patch = self._scheduling_query_context_patch(result)
        if context_patch:
            await self.session_state.patch_state(str(snapshot.id), context_patch)
            snapshot = SessionSnapshot(
                id=snapshot.id,
                user_id=snapshot.user_id,
                title=snapshot.title,
                state={**snapshot.state, **context_patch},
            )
        await self._publish(
            "workflow.scheduling.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        widgets = self._scheduling_query_widgets(result)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.query.{result.get('intent') or 'read'}",
            assistant_message=self._scheduling_query_message(result, structured=bool(widgets)),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._scheduling_query_ui_actions(result),
            interaction=self._scheduling_query_interaction(result),
            widgets=widgets,
        )

    async def submit_scheduling_interaction(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None = None,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        action_type = str(payload.get("actionType") or payload.get("action_type") or "").strip()
        if action_type in {
            "scheduling.formal_schedule.confirm",
            "scheduling.batch_schedule.confirm",
            "scheduling.outsource.confirm",
            "scheduling.urgent.schedule.confirm",
            "scheduling.exception.create.confirm",
            "scheduling.route_adjustment.apply",
            "scheduling.gantt.move.confirm",
        }:
            return await self._handle_scheduling_action_interaction(
                snapshot=snapshot,
                trace_id=trace_id,
                action_type=action_type,
                payload=payload,
            )
        if action_type == "scheduling.preplan.preview":
            filters = {
                key: value
                for key, value in payload.items()
                if key
                in {
                    "order",
                    "part",
                    "mold",
                    "scheduleMode",
                    "schedule_mode",
                    "scopeType",
                    "scope_type",
                    "startDate",
                    "start_date",
                    "dueDate",
                    "due_date",
                }
                and value not in (None, "")
            }
            return await self._query_scheduling_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=str(payload.get("query") or "生成预排产方案"),
                routed_query=str(payload.get("query") or ""),
                routed_payload={"intent": "preplan_preview", "filters": filters},
                bearer_token=None,
            )
        if action_type == "scheduling.outsource.select":
            selected = str(
                payload.get("selectedValue")
                or payload.get("requestId")
                or payload.get("value")
                or payload.get("selection")
                or ""
            ).strip()
            preplan = snapshot.state.get("scheduling_preplan")
            preplan = preplan if isinstance(preplan, dict) else {}
            if selected == "view_suppliers":
                filters = {
                    key: value
                    for key, value in {
                        "order": payload.get("order") or preplan.get("order"),
                        "part": payload.get("part") or preplan.get("part"),
                        "operation": payload.get("operation"),
                        "resource": payload.get("resource") or payload.get("machine"),
                    }.items()
                    if value not in (None, "")
                }
                if not filters.get("operation"):
                    return await self._assistant_only(
                        snapshot=snapshot,
                        trace_id=trace_id,
                        decision="scheduling.outsource.suppliers.missing_operation",
                        assistant_message="要查询委外候选供应商，请先指定工序名称，例如“热处理”。",
                        status=str(snapshot.state.get("status") or "created"),
                    )
                return await self._query_scheduling_status(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    content=str(payload.get("query") or "查看委外候选供应商"),
                    bearer_token=None,
                    routed_query=str(payload.get("query") or ""),
                    routed_payload={"intent": "outsource_suppliers", "filters": filters},
                )
            if selected == "ignore":
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="scheduling.outsource.ignore",
                    assistant_message="已记录为暂不委外。阶段4委外仍需人工确认，后续可重新查看委外建议。",
                    status=str(snapshot.state.get("status") or "created"),
                )
            if selected == "accept":
                preplan = snapshot.state.get("scheduling_preplan")
                preplan = preplan if isinstance(preplan, dict) else {}
                order = str(payload.get("order") or preplan.get("order") or "").strip()
                part = str(payload.get("part") or preplan.get("part") or "").strip()
                operation = str(payload.get("operation") or "").strip()
                supplier = str(
                    payload.get("supplier")
                    or payload.get("supplierName")
                    or payload.get("supplier_name")
                    or ""
                ).strip()
                supplier_id = str(
                    payload.get("supplierId")
                    or payload.get("supplier_id")
                    or payload.get("processorId")
                    or payload.get("processor_id")
                    or ""
                ).strip()
                operation_id = str(payload.get("operationId") or payload.get("operation_id") or "").strip()
                reason = str(payload.get("reason") or "").strip()
                if not operation or not supplier:
                    return await self._assistant_only(
                        snapshot=snapshot,
                        trace_id=trace_id,
                        decision="scheduling.outsource.confirmation_missing_scope",
                        assistant_message="要进入委外写入确认，还需要明确工序和供应商。请先选择候选供应商，或直接说明要委外的工序和供应商。",
                        status=str(snapshot.state.get("status") or "created"),
                    )
                idempotency_key = (
                    str(payload.get("idempotencyKey") or payload.get("idempotency_key") or "").strip()
                    or f"scheduling:outsource:{self._stable_hash({'order': order, 'part': part, 'operation': operation, 'supplier': supplier})}"
                )
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="scheduling.outsource.confirmation_required",
                    assistant_message="委外写入会更新排产系统。请确认工序、供应商和原因无误后再提交。",
                    status=str(snapshot.state.get("status") or "created"),
                    interaction={
                        "id": f"scheduling-outsource-confirm:{idempotency_key}",
                        "type": "approval",
                        "title": "确认工序委外",
                        "message": f"确认后将把 {order or '-'} / {part or '-'} 的 {operation} 委外给 {supplier}。",
                        "actionType": "scheduling.outsource.confirm",
                        "riskLevel": "high",
                        "submitLabel": "确认委外",
                        "values": {
                            "order": order,
                            "part": part,
                            "operation": operation,
                            **({"operationId": operation_id} if operation_id else {}),
                            "supplier": supplier,
                            **({"supplierId": supplier_id} if supplier_id else {}),
                            "reason": reason,
                            "confirmed": True,
                            "idempotencyKey": idempotency_key,
                        },
                    },
                )
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.outsource.select.unknown",
                assistant_message="没有识别这一步委外选择，请重新选择“接受建议 / 暂不委外 / 查看候选供应商”。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if action_type == "scheduling.formal_schedule.confirm":
            settings = get_settings()
            action_payload = {
                key: value
                for key, value in {
                    "order": payload.get("order"),
                    "part": payload.get("part"),
                    "preplanSessionId": payload.get("preplanSessionId") or payload.get("preplan_session_id"),
                    "confirmed": payload.get("confirmed"),
                    "idempotencyKey": payload.get("idempotencyKey") or payload.get("idempotency_key"),
                    "actionType": action_type,
                }.items()
                if value not in (None, "")
            }
            result = await asyncio.to_thread(
                run_scheduling_action_skill,
                base_url=settings.scheduling_base_url.strip(),
                token=settings.scheduling_api_token.strip(),
                action="formal_schedule_part",
                payload=action_payload,
                timeout=getattr(
                    settings,
                    "scheduling_write_timeout_seconds",
                    settings.scheduling_timeout_seconds,
                ),
            )
            await self._publish(
                "workflow.scheduling.action.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload=result,
            )
            widgets = self._scheduling_action_widgets(result)
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{result.get('action') or 'formal_schedule_part'}",
                assistant_message=self._scheduling_action_message(result, structured=bool(widgets)),
                status=str(snapshot.state.get("status") or "created"),
                widgets=widgets,
            )
        if action_type == "scheduling.batch_schedule.confirm":
            settings = get_settings()
            action_payload = {
                key: value
                for key, value in {
                    "orders": payload.get("orders"),
                    "parts": payload.get("parts"),
                    "preplanSessionId": payload.get("preplanSessionId") or payload.get("preplan_session_id"),
                    "confirmed": payload.get("confirmed"),
                    "idempotencyKey": payload.get("idempotencyKey") or payload.get("idempotency_key"),
                    "actionType": action_type,
                }.items()
                if value not in (None, "")
            }
            result = await asyncio.to_thread(
                run_scheduling_action_skill,
                base_url=settings.scheduling_base_url.strip(),
                token=settings.scheduling_api_token.strip(),
                action="formal_schedule_batch",
                payload=action_payload,
                timeout=getattr(
                    settings,
                    "scheduling_write_timeout_seconds",
                    settings.scheduling_timeout_seconds,
                ),
            )
            await self._publish(
                "workflow.scheduling.action.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload=result,
            )
            widgets = self._scheduling_action_widgets(result)
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{result.get('action') or 'formal_schedule_batch'}",
                assistant_message=self._scheduling_action_message(result, structured=bool(widgets)),
                status=str(snapshot.state.get("status") or "created"),
                widgets=widgets,
            )
        if action_type == "scheduling.outsource.confirm":
            settings = get_settings()
            action_payload = {
                key: value
                for key, value in {
                    "order": payload.get("order"),
                    "part": payload.get("part"),
                    "operation": payload.get("operation"),
                    "supplier": payload.get("supplier") or payload.get("supplierName") or payload.get("supplier_name"),
                    "reason": payload.get("reason"),
                    "preplanSessionId": payload.get("preplanSessionId") or payload.get("preplan_session_id"),
                    "confirmed": payload.get("confirmed"),
                    "idempotencyKey": payload.get("idempotencyKey") or payload.get("idempotency_key"),
                    "actionType": action_type,
                }.items()
                if value not in (None, "")
            }
            result = await asyncio.to_thread(
                run_scheduling_action_skill,
                base_url=settings.scheduling_base_url.strip(),
                token=settings.scheduling_api_token.strip(),
                action="outsource_operation",
                payload=action_payload,
                timeout=getattr(
                    settings,
                    "scheduling_write_timeout_seconds",
                    settings.scheduling_timeout_seconds,
                ),
            )
            await self._publish(
                "workflow.scheduling.action.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload=result,
            )
            widgets = self._scheduling_action_widgets(result)
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{result.get('action') or 'outsource_operation'}",
                assistant_message=self._scheduling_action_message(result, structured=bool(widgets)),
                status=str(snapshot.state.get("status") or "created"),
                widgets=widgets,
            )
        if action_type != "scheduling.preplan.select":
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.interaction.unsupported",
                assistant_message=f"暂不支持的排产交互动作：{action_type or 'unknown'}。",
                status=str(snapshot.state.get("status") or "created"),
            )

        selected = str(
            payload.get("selectedValue")
            or payload.get("requestId")
            or payload.get("value")
            or payload.get("selection")
            or ""
        ).strip()
        preplan = snapshot.state.get("scheduling_preplan")
        preplan = preplan if isinstance(preplan, dict) else {}
        if selected == "view_outsource":
            suggestions = self._list_dicts(preplan.get("outsourceSuggestions"))
            widgets = [self._scheduling_outsource_suggestion_widget(suggestions)] if suggestions else []
            message = (
                f"当前预排产方案有 {len(suggestions)} 条委外建议，已在下方卡片展示。"
                if suggestions
                else "当前预排产方案没有返回委外建议。"
            )
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.preplan.view_outsource",
                assistant_message=message,
                status=str(snapshot.state.get("status") or "created"),
                widgets=widgets,
                interaction=(
                    {
                        "id": f"scheduling-outsource-select:{self._stable_hash(preplan)}",
                        "type": "select",
                        "title": "选择委外建议处理方式",
                        "message": "阶段4先记录人工选择意向，确认前不会执行委外写入。",
                        "actionType": "scheduling.outsource.select",
                        "riskLevel": "medium",
                        "options": [
                            {"label": "接受建议，进入确认", "value": "accept"},
                            {"label": "暂不委外", "value": "ignore"},
                            {"label": "查看候选供应商", "value": "view_suppliers"},
                        ],
                        "defaultValue": "view_suppliers",
                        "values": {
                            key: value
                            for key, value in {
                                "order": preplan.get("order"),
                                "part": preplan.get("part"),
                                "preplanSessionId": preplan.get("sessionId"),
                            }.items()
                            if value not in (None, "")
                        },
                        "submitLabel": "继续",
                    }
                    if suggestions
                    else None
                ),
            )
        if selected == "recalculate":
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.preplan.recalculate.pending",
                assistant_message="请补充新的预排产参数，例如开始时间、交期或指定零件；阶段二会重新生成预排产方案，不会触发正式排产。",
                status=str(snapshot.state.get("status") or "created"),
                interaction={
                    "id": f"scheduling-preplan-recalculate:{self._stable_hash(preplan)}",
                    "type": "form",
                    "title": "调整预排产参数",
                    "message": "填写后重新生成预排产方案。",
                    "actionType": "scheduling.preplan.preview",
                    "riskLevel": "medium",
                    "schema": [
                        {"name": "startDate", "label": "开始时间", "type": "date"},
                        {"name": "dueDate", "label": "交期", "type": "date"},
                    ],
                    "values": {
                        key: value
                        for key, value in {
                            "order": preplan.get("order"),
                            "part": preplan.get("part"),
                            "mold": preplan.get("mold"),
                        }.items()
                        if value not in (None, "")
                    },
                    "submitLabel": "重新预排产",
                },
            )
        if selected == "formal_schedule":
            values = self._scheduling_values_with_context(
                snapshot,
                self._scheduling_action_values(payload),
            )
            return await self._scheduling_action_confirmation(
                snapshot=snapshot,
                trace_id=trace_id,
                action_type="scheduling.formal_schedule.confirm",
                action="formal_schedule_part",
                values=values,
                reason="preplan_select_formal_schedule",
            )
        if selected == "__formal_schedule_phase2_blocked__":
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.preplan.formal_schedule.blocked_phase2",
                assistant_message="阶段二只生成和展示预排产方案，不会直接生成正式排产。正式排产需要你确认后才会执行。",
                status=str(snapshot.state.get("status") or "created"),
            )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.preplan.select.unknown",
            assistant_message="没有识别这一步排产选择，请重新选择“正式排产 / 查看委外 / 重算”。",
            status=str(snapshot.state.get("status") or "created"),
        )

    async def _handle_scheduling_action_interaction(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
        profile = self._active_role_profile(snapshot)
        if profile is None or not role_capability(profile, "schedulingAction", False):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.scheduling_action",
                assistant_message="当前会话没有排产操作权限，只有排产人员 production_planner 可以执行正式排产或委外处理。",
                status=str(snapshot.state.get("status") or "created"),
            )
        action = self._scheduling_action_for_action_type(action_type)
        if not action:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="scheduling.action.unsupported",
                assistant_message=f"暂不支持的排产确认动作：{action_type or 'unknown'}。",
                status=str(snapshot.state.get("status") or "created"),
            )
        values = self._scheduling_values_with_context(
            snapshot,
            self._scheduling_action_values(payload),
        )
        if payload.get("confirmed") is False:
            return await self._scheduling_action_confirmation(
                snapshot=snapshot,
                trace_id=trace_id,
                action_type=action_type,
                action=action,
                values=values,
                reason="confirm_action_without_confirmed_flag",
            )
        values["confirmed"] = True
        return await self._run_confirmed_scheduling_action(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
        )

    async def _scheduling_action_confirmation_from_text(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
    ) -> AgentMessageResponse:
        if self._scheduling_text_mentions_exception_action(content):
            action = "create_exception"
        else:
            action = "outsource_operation" if self._scheduling_text_mentions_outsource(content) else "formal_schedule_part"
        action_type = self._scheduling_action_type_for_skill(action)
        values = self._scheduling_values_with_context(
            snapshot,
            self._scheduling_filters_from_text(content, context=self._scheduling_context(snapshot)),
        )
        return await self._scheduling_action_confirmation(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
            reason="text_write_intent_requires_confirmation",
        )

    async def _run_scheduling_action_from_pending(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        pending: dict[str, Any],
        content: str,
    ) -> AgentMessageResponse:
        expires_at = str(pending.get("expiresAt") or "").strip()
        if expires_at:
            try:
                expires = datetime.fromisoformat(expires_at)
            except ValueError:
                expires = None
            if expires is not None and expires < datetime.now(UTC):
                await self.session_state.patch_state(str(snapshot.id), {"scheduling_pending_confirmation": {}})
                return await self._assistant_only(
                    snapshot=snapshot,
                    trace_id=trace_id,
                    decision="scheduling.action.confirmation_expired",
                    assistant_message="这次排产确认已过期，未执行。请重新从方案卡片发起确认。",
                    status=str(snapshot.state.get("status") or "created"),
                )
        action_type = str(pending.get("actionType") or "").strip()
        action = str(pending.get("action") or self._scheduling_action_for_action_type(action_type) or "").strip()
        values = pending.get("payload") if isinstance(pending.get("payload"), dict) else {}
        values = {**values, "confirmed": True, "confirmationText": content}
        return await self._run_confirmed_scheduling_action(
            snapshot=snapshot,
            trace_id=trace_id,
            action_type=action_type,
            action=action,
            values=values,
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
        profile = self._active_role_profile(snapshot)
        if profile is None or not role_capability(profile, "schedulingAction", False):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.scheduling_action",
                assistant_message="当前会话没有排产操作权限，未生成排产确认卡。",
                status=str(snapshot.state.get("status") or "created"),
            )
        values = self._scheduling_values_with_context(snapshot, values)
        if action in {"formal_schedule_part", "formal_schedule_batch"} and not (
            values.get("action") or values.get("operation") or values.get("scheduleAction")
        ):
            values["action"] = "run"
        settings = get_settings()
        enrichment_error = await self._scheduling_enrich_formal_action_values(action, values, settings)
        if enrichment_error:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{action}.missing_part",
                assistant_message=enrichment_error,
                status=str(snapshot.state.get("status") or "created"),
            )
        values["idempotencyKey"] = self._ensure_scheduling_idempotency_key(action, values, snapshot)
        missing = self._scheduling_missing_action_scope(action, values)
        if missing:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{action}.missing_scope",
                assistant_message=(
                    "排产操作缺少必要业务范围，未生成确认卡，也未执行。"
                    f"缺少字段：{', '.join(missing)}。请先从预排产结果或明确的订单/零件/工序卡片发起。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        pending = {
            "actionType": action_type,
            "action": action,
            "idempotencyKey": values["idempotencyKey"],
            "payload": values,
            "reason": reason,
            "expiresAt": (datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
        }
        await self.session_state.patch_state(str(snapshot.id), {"scheduling_pending_confirmation": pending})
        await self._publish(
            "workflow.scheduling.action.confirmation_required",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=pending,
        )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="scheduling.action.confirmation_required",
            assistant_message=self._scheduling_confirmation_message(action, values),
            status=str(snapshot.state.get("status") or "created"),
            interaction=self._scheduling_confirmation_interaction(action_type, action, values),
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
        profile = self._active_role_profile(snapshot)
        if profile is None or not role_capability(profile, "schedulingAction", False):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="permission.denied.scheduling_action",
                assistant_message="当前会话没有排产操作权限，未执行。",
                status=str(snapshot.state.get("status") or "created"),
            )
        values = self._scheduling_values_with_context(snapshot, values)
        values["confirmed"] = True
        if action in {"formal_schedule_part", "formal_schedule_batch"} and not (
            values.get("action") or values.get("operation") or values.get("scheduleAction")
        ):
            values["action"] = "run"
        settings = get_settings()
        enrichment_error = await self._scheduling_enrich_formal_action_values(action, values, settings)
        if enrichment_error:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{action}.missing_part",
                assistant_message=enrichment_error,
                status=str(snapshot.state.get("status") or "created"),
            )
        values["idempotencyKey"] = self._ensure_scheduling_idempotency_key(action, values, snapshot)
        missing = self._scheduling_missing_action_scope(action, values)
        if missing:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"scheduling.action.{action}.missing_scope",
                assistant_message=(
                    "排产操作缺少必要业务范围，未执行。"
                    f"缺少字段：{', '.join(missing)}。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )
        await self._publish(
            "workflow.scheduling.action.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"actionType": action_type, "action": action, "request": self._scheduling_request_summary(values)},
        )
        result = await asyncio.to_thread(
            run_scheduling_action_skill,
            action=action,
            base_url=settings.scheduling_base_url.strip(),
            token=settings.scheduling_api_token.strip(),
            payload={
                key: value
                for key, value in values.items()
                if key
                not in {
                    "confirmed",
                    "actionType",
                    "autoSelectedOrders",
                    "autoSelectedPart",
                    "batchScope",
                    "batch_scope",
                    "confirmationSource",
                    "query",
                    "selectedValue",
                    "status",
                }
            },
            confirmed=True,
            idempotency_key=values["idempotencyKey"],
            timeout=settings.scheduling_write_timeout_seconds,
        )
        await self._publish(
            "workflow.scheduling.action.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        state_patch = {
            "scheduling_pending_confirmation": {},
            "scheduling_last_action_result": {
                "actionType": action_type,
                "action": action,
                "status": result.get("status"),
                "idempotencyKey": result.get("idempotencyKey"),
                "updatedAt": datetime.now(UTC).isoformat(),
            },
        }
        await self.session_state.patch_state(str(snapshot.id), state_patch)
        widgets = self._scheduling_action_widgets(result) or [self._scheduling_action_result_widget(result)]
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"scheduling.action.{action}",
            assistant_message=self._scheduling_action_message(result),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._scheduling_action_ui_actions(result),
            widgets=widgets,
        )

    def _scheduling_filters_from_state(
        self,
        snapshot: SessionSnapshot,
        *,
        intent: str,
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        next_filters = dict(filters)
        if intent == "preplan_result" and not (
            next_filters.get("preplanSessionId") or next_filters.get("session_id")
        ):
            preplan = snapshot.state.get("scheduling_preplan")
            if isinstance(preplan, dict):
                session_id = preplan.get("sessionId") or preplan.get("session_id")
                if session_id:
                    next_filters["preplanSessionId"] = str(session_id)
        if intent == "outsource_suggestions" and not (
            next_filters.get("preplanSessionId") or next_filters.get("session_id")
        ):
            preplan = snapshot.state.get("scheduling_preplan")
            if isinstance(preplan, dict):
                session_id = preplan.get("sessionId") or preplan.get("session_id")
                if session_id:
                    next_filters["preplanSessionId"] = str(session_id)
        if intent == "preplan_preview" and not next_filters.get("order"):
            context = snapshot.state.get("scheduling_context")
            if isinstance(context, dict) and context.get("lastOrder"):
                next_filters["order"] = context.get("lastOrder")
        return next_filters

    async def _warehouse_query_response(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        decision: str,
        result: dict[str, Any],
    ) -> AgentMessageResponse:
        widgets = self._warehouse_query_widgets(result)
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=decision,
            assistant_message=self._warehouse_query_message(result),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._warehouse_query_ui_actions(result),
            interaction=self._warehouse_matched_warehouses_interaction(result),
            widgets=widgets,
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
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        if not workflow_token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="procurement.action.missing_token",
                assistant_message="采购写操作必须使用 ERP 当前登录 token，不能用 Agent 本地账号代替。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if not settings.procurement_base_url.strip():
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="procurement.action.missing_config",
                assistant_message="尚未配置 ERP 地址，不能执行采购写操作。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if not payload:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="procurement.action.missing_payload",
                assistant_message=(
                    "这个采购动作缺少必要业务参数。请从业务卡片发起，或补充 requestKey、"
                    "订单/派发/供应商等真实标识。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )

        context_result = await asyncio.to_thread(
            run_erp_context_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            timeout=min(float(settings.llm_timeout_seconds), 30.0),
        )
        await self._publish(
            "workflow.procurement.erp_context.loaded",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "status": context_result.get("status"),
                "context": context_result.get("context") or {},
                "errors": context_result.get("errors") or [],
            },
        )
        if context_result.get("status") not in {"ok"}:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="procurement.action.erp_context_failed",
                assistant_message=str(
                    context_result.get("message")
                    or "无法读取 ERP 当前用户上下文，已停止执行采购写操作。"
                ),
                status=str(snapshot.state.get("status") or "created"),
            )

        action_payload = {
            **payload,
            "question": content,
            "erpContext": context_result.get("context") or {},
            "activeRole": {
                "key": active_role_key,
                "source": "agent_role_profile",
            }
            if active_role_key
            else None,
        }
        await self._publish(
            "workflow.procurement.action.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"skillName": skill_name, "request": action_payload},
        )
        result = await asyncio.to_thread(
            run_procurement_action_skill,
            skill_name=skill_name,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            payload=action_payload,
            timeout=settings.llm_timeout_seconds,
        )
        await self._publish(
            "workflow.procurement.action.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        if skill_name == "followup_status" and result.get("status") == "ok":
            await self._notify_supplier_followup_request(
                action_payload=action_payload,
                result=result,
                trace_id=trace_id,
            )
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"procurement.action.{skill_name}",
            assistant_message=self._procurement_action_message(result),
            status=str(snapshot.state.get("status") or "created"),
            ui_actions=self._procurement_action_ui_actions(result),
        )

    def _resolve_procurement_followup_query(
        self,
        snapshot: SessionSnapshot,
        content: str,
        query: str,
    ) -> str:
        if PROCUREMENT_CODE_RE.search(query):
            return query
        if PROCUREMENT_CODE_RE.search(content):
            return query
        if self._is_procurement_order_list_request(content):
            return query
        if not self._is_procurement_followup_query(content, query):
            return query

        context = snapshot.state.get("procurement_query_context")
        if not isinstance(context, dict):
            return query
        order_no = str(context.get("orderNo") or "").strip()
        if not order_no:
            return query
        return order_no

    def _is_procurement_order_list_request(self, content: str) -> bool:
        normalized = content.strip().lower()
        if PROCUREMENT_CODE_RE.search(normalized):
            return False
        if not any(keyword in normalized for keyword in ("采购订单", "采购单", "订单")):
            return False
        list_scope_keywords = ("所有", "全部", "列表", "有哪些", "哪些", "我的", "当前", "最近")
        if any(keyword in normalized for keyword in list_scope_keywords):
            return True
        return self._extract_procurement_query(content) == ""

    def _is_procurement_followup_query(self, content: str, query: str) -> bool:
        normalized = f"{content} {query}".lower()
        reference_markers = (
            "这个",
            "这张",
            "上一",
            "上一个",
            "上一张",
            "刚刚",
            "前面",
            "上面",
        )
        topic_markers = (
            "发货",
            "送货",
            "交货",
            "到货",
            "入库",
            "状态",
            "进度",
        )
        return any(marker in normalized for marker in reference_markers) and any(
            marker in normalized for marker in topic_markers
        )

    def _procurement_detail_query_missing_explicit_order_no(
        self,
        content: str,
        query: str,
    ) -> bool:
        combined = f"{content} {query}".strip()
        if self._procurement_user_supplied_order_code(content, query):
            return False
        if not self._procurement_detail_content_requested(combined):
            return False
        return self._has_procurement_intent(combined) or self._has_procurement_query_action(combined)

    def _procurement_user_supplied_order_code(self, content: str, query: str) -> bool:
        if PROCUREMENT_ORDER_CODE_RE.search(content):
            return True
        query_match = PROCUREMENT_ORDER_CODE_RE.search(query)
        if not query_match:
            return False
        normalized_content = re.sub(r"[^A-Za-z0-9]", "", content).upper()
        normalized_query_code = re.sub(r"[^A-Za-z0-9]", "", query_match.group(0)).upper()
        return bool(normalized_query_code and normalized_query_code in normalized_content)

    def _has_procurement_query_action(self, content: str) -> bool:
        normalized = content.lower()
        return any(keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS)

    def _procurement_detail_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_DETAIL_CONTENT_KEYWORDS)

    def _procurement_delivery_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_DELIVERY_CONTENT_KEYWORDS)

    def _procurement_arrival_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS)

    def _procurement_inbound_content_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in PROCUREMENT_INBOUND_CONTENT_KEYWORDS)

    def _procurement_query_question(self, result: dict[str, Any]) -> str:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        return str(request.get("question") or result.get("query") or "")

    def _procurement_query_has_order_filter(self, result: dict[str, Any]) -> bool:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        order_no = filters.get("orderNo") or filters.get("purchaseOrderNo")
        return order_no not in (None, "")

    def _procurement_query_detail_content_allowed(self, result: dict[str, Any]) -> bool:
        question = self._procurement_query_question(result)
        return (
            self._procurement_detail_content_requested(question)
            and self._procurement_query_has_order_filter(result)
        )

    def _procurement_query_context_patch(self, result: dict[str, Any]) -> dict[str, Any]:
        orders = self._list_dicts(result.get("orders"))
        if not orders:
            return {}
        order_no = self._first_non_empty(orders[0], "orderNo", "purchaseOrderNo")
        if not order_no:
            return {}
        context = {
            "orderNo": str(order_no),
            "intent": result.get("intent"),
            "query": result.get("query"),
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        return {"procurement_query_context": context}

    def _outsource_query_context_patch(
        self,
        question: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        intent = str(result.get("intent") or "")
        if intent not in {
            "list_projects",
            "list_pending_projects",
            "list_active_orders",
            "list_orders",
            "list_mold_outsource",
            "list_project_quotations",
            "followup_progress",
        }:
            return {}
        context = {
            "question": question.strip(),
            "intent": intent,
            "query": str(result.get("query") or "").strip(),
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        orders = self._list_dicts(result.get("orders"))
        projects = self._list_dicts(result.get("projects"))
        if orders:
            context["orderNo"] = self._first_non_empty(orders[0], "orderNo", "order_no")
        if projects:
            context["projectNo"] = self._first_non_empty(projects[0], "projectNo", "project_no")
        return {"outsource_query_context": context}

    def _should_rerun_outsource_query(self, snapshot: SessionSnapshot, content: str) -> bool:
        if not is_outsource_query_repeat_request(content):
            return False
        if isinstance(snapshot.state.get("outsource_query_context"), dict):
            return True
        return self._last_user_outsource_query(snapshot) is not None

    def _resolve_outsource_repeat_question(self, snapshot: SessionSnapshot, content: str) -> str:
        context = snapshot.state.get("outsource_query_context")
        if isinstance(context, dict):
            saved_question = str(context.get("question") or "").strip()
            if saved_question and not is_outsource_query_repeat_request(saved_question):
                return saved_question
        last_question = self._last_user_outsource_query(snapshot)
        if last_question:
            return last_question
        return "查全部委外项目"

    def _last_user_outsource_query(self, snapshot: SessionSnapshot) -> str | None:
        from backend.app.agent.skills.outsource_l1_router import classify_outsource_l1

        for message in reversed(self._conversation_history(snapshot)):
            if message.get("role") != "user":
                continue
            text = str(message.get("content") or "").strip()
            if not text or is_outsource_query_repeat_request(text):
                continue
            if classify_outsource_l1(text) == "query":
                return text
        return None

    async def _route_skill_with_llm(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        active_role_key: str | None,
        actor_role: str | None = None,
    ) -> SkillRoutingDecision:
        explicit_action = self._explicit_procurement_followup_action_route(content)
        if explicit_action.skill_name:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": explicit_action.source,
                    "skillName": explicit_action.skill_name,
                    "query": explicit_action.query,
                },
            )
            return explicit_action

        preflight = self._role_scoped_preflight_route(
            content,
            active_role_key=active_role_key,
            reason="role_scoped_preflight",
            snapshot=snapshot,
        )
        if preflight.skill_name:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": preflight.source,
                    "skillName": preflight.skill_name,
                    "query": preflight.query,
                    "error": preflight.error,
                },
            )
            return preflight

        if self._can_use_warehouse_query(snapshot, actor_role):
            warehouse_preflight = self._fallback_warehouse_skill_route(
                content,
                reason="warehouse_preflight",
                snapshot=snapshot,
            )
            if warehouse_preflight.skill_name:
                await self._publish(
                    "workflow.skill.routing.completed",
                    snapshot=snapshot,
                    trace_id=trace_id,
                    payload={
                        "source": warehouse_preflight.source,
                        "skillName": warehouse_preflight.skill_name,
                        "query": warehouse_preflight.query,
                        "error": warehouse_preflight.error,
                    },
                )
                return warehouse_preflight

        if self.llm is None:
            return self._fallback_skill_route(content, reason="llm_not_configured", snapshot=snapshot)

        tools = available_skill_tools(active_role_key)
        request = LLMRequest(
            session_id=snapshot.id,
            user_id=snapshot.user_id,
            conversation_id=snapshot.id,
            turn_id=self._next_turn_id(snapshot),
            system=build_skill_router_system_prompt(active_role_key),
            messages=[{"role": "user", "content": content}],
            tools=tools,
            tool_choice="auto",
            temperature=0,
            max_tokens=256,
        )
        await self._publish(
            "workflow.skill.routing.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "activeRole": active_role_key,
                "tools": [tool["function"]["name"] for tool in tools],
            },
        )
        response = await self.llm.complete(request, trace_id=trace_id)
        decision = self._decision_from_tool_calls(response.tool_calls, content)
        if decision.skill_name:
            active_profile = role_profile_for_key(active_role_key or "")
            if not self._can_use_skill(active_profile, decision.skill_name):
                fallback = self._fallback_skill_route(
                    content,
                    reason=f"llm_disallowed_{decision.skill_name}",
                    snapshot=snapshot,
                )
                if fallback.skill_name and self._can_use_skill(active_profile, fallback.skill_name):
                    await self._publish(
                        "workflow.skill.routing.completed",
                        snapshot=snapshot,
                        trace_id=trace_id,
                        payload={
                            "source": fallback.source,
                            "skillName": fallback.skill_name,
                            "query": fallback.query,
                            "error": fallback.error,
                        },
                    )
                    return fallback
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": "llm",
                    "skillName": decision.skill_name,
                    "query": decision.query,
                    "finishReason": response.finish_reason,
                    "errorClass": response.error_class,
                },
            )
            return decision

        fallback = self._fallback_skill_route(
            content,
            reason=response.error_class or "llm_no_tool_call",
            snapshot=snapshot,
        )
        if fallback.skill_name:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": fallback.source,
                    "skillName": fallback.skill_name,
                    "query": fallback.query,
                    "error": fallback.error,
                },
            )
            return fallback

        if response.error_class:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": fallback.source,
                    "skillName": None,
                    "query": fallback.query,
                    "error": fallback.error,
                },
            )
            return fallback

        await self._publish(
            "workflow.skill.routing.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={
                "source": "llm",
                "skillName": None,
                "finishReason": response.finish_reason,
            },
        )
        return SkillRoutingDecision(source="llm")

    async def resume_procurement_with_receive_sites(
        self,
        *,
        snapshot: SessionSnapshot,
        assignments: list[dict[str, Any]],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        """用户选择收货点后，恢复暂停的采购流程。"""

        trace_id = trace_id or new_trace_id()
        state = await self._resume_workflow_state(
            snapshot=snapshot,
            expected_step="receive_site",
            bearer_token=bearer_token,
        )
        state["receive_site_assignments"] = assignments
        await self.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
        await self._publish(
            "workflow.procurement.receive_site_submitted",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"assignments": assignments},
        )
        try:
            result = await asyncio.to_thread(run_procurement_workflow_from_split, state)
        except ProcurementSupplierConfirmationRequired as exc:
            return await self._pause_for_supplier_confirmation(
                snapshot=await self.session_state.get_session(str(snapshot.id)),
                trace_id=trace_id,
                payload=exc.payload,
                resume_state=exc.resume_state,
            )
        except Exception as exc:
            return await self._fail_procurement_workflow(snapshot, trace_id, exc)
        return await self._complete_procurement_workflow(snapshot, trace_id, result)

    async def resume_procurement_with_supplier_response(
        self,
        *,
        snapshot: SessionSnapshot,
        response: dict[str, Any],
        trace_id: str | None = None,
        bearer_token: str | None = None,
    ) -> AgentMessageResponse:
        """用户确认供应商报价后，恢复暂停的采购流程。"""

        trace_id = trace_id or new_trace_id()
        state = await self._resume_workflow_state(
            snapshot=snapshot,
            expected_step="supplier_confirmation",
            bearer_token=bearer_token,
        )
        response = self._normalize_supplier_response_for_resume(snapshot, response)
        responses = self._list_dicts(state.get("supplier_responses"))
        state["supplier_responses"] = [*responses, response]
        await self.session_state.patch_state(str(snapshot.id), {"status": "procurement_running"})
        await self._publish(
            "workflow.procurement.supplier_response_submitted",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=response,
        )
        await self._append_message(
            snapshot=snapshot,
            role="assistant",
            content=self._supplier_reply_message(response),
            trace_id=trace_id,
            event_type="message.assistant.created",
        )
        try:
            result = await asyncio.to_thread(run_procurement_workflow_from_supplier, state)
        except ProcurementSupplierConfirmationRequired as exc:
            return await self._pause_for_supplier_confirmation(
                snapshot=await self.session_state.get_session(str(snapshot.id)),
                trace_id=trace_id,
                payload=exc.payload,
                resume_state=exc.resume_state,
            )
        except Exception as exc:
            return await self._fail_procurement_workflow(snapshot, trace_id, exc)
        return await self._complete_procurement_workflow(snapshot, trace_id, result)

    def _normalize_supplier_response_for_resume(
        self,
        snapshot: SessionSnapshot,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        if response.get("accepted") is not True:
            return response
        workflow = snapshot.state.get("procurement_workflow")
        inquiry = workflow.get("supplierInquiry") if isinstance(workflow, dict) else None
        inquiry = inquiry if isinstance(inquiry, dict) else {}
        requires_price = inquiry.get("requiresPrice") is not False
        normalized = dict(response)
        normalized.pop("deliveryDays", None)
        inherited_delivery = self._supplier_prompt_delivery_date(inquiry)
        if inherited_delivery not in (None, ""):
            normalized["deliveryDate"] = inherited_delivery
        else:
            normalized.pop("deliveryDate", None)
        response = normalized
        if (
            response.get("finalConfirmedPrice") in (None, "")
            and not requires_price
        ):
            inherited_price = inquiry.get("finalConfirmedPrice") or inquiry.get("suggestedPrice")
            if inherited_price not in (None, ""):
                return {**response, "finalConfirmedPrice": inherited_price}
        return response

    def _supplier_prompt_delivery_date(self, inquiry: dict[str, Any]) -> Any:
        current_supplier = inquiry.get("currentSupplier")
        current_supplier = current_supplier if isinstance(current_supplier, dict) else {}
        return (
            self._first_non_empty(inquiry, "deliveryDate", "delivery_date", "deliveryDueAt", "expectedDate")
            or self._first_non_empty(current_supplier, "deliveryDate", "delivery_date", "expectedDate")
        )

    async def _resume_workflow_state(
        self,
        *,
        snapshot: SessionSnapshot,
        expected_step: str,
        bearer_token: str | None,
    ) -> dict[str, Any]:
        workflow = snapshot.state.get("procurement_workflow")
        if not isinstance(workflow, dict) or workflow.get("step") != expected_step:
            raise ValueError("当前采购流程不在可恢复的等待状态。")
        resume_state = workflow.get("resume_state")
        if not isinstance(resume_state, dict):
            raise ValueError("当前采购流程缺少恢复状态。")
        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        if not workflow_token:
            raise ValueError("没有可用的采购系统 token，无法恢复采购流程。")
        return {
            **resume_state,
            "base_url": settings.procurement_base_url.strip(),
            "token": workflow_token,
            "sheet_type": settings.procurement_sheet_type,
            "receive_site_options": self._procurement_receive_site_options(
                settings.procurement_receive_site_options
            ),
        }

    async def _pause_for_receive_site(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        payload: dict[str, Any],
        resume_state: dict[str, Any],
    ) -> AgentMessageResponse:
        workflow = {
            "workflow": "procurement",
            "step": "receive_site",
            "requestId": payload.get("requestId"),
            "requestNo": payload.get("requestNo"),
            "receiveSiteSelection": payload,
            "resume_state": resume_state,
        }
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_waiting_receive_site",
                "procurement_workflow": workflow,
            },
        )
        await self._publish(
            "workflow.procurement.receive_site_required",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=payload,
        )
        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.receive_site_required",
            assistant_message="采购流程已到拆单阶段，需要为拆单分组选择收货点后继续。",
            status="procurement_waiting_receive_site",
        )

    async def _pause_for_supplier_confirmation(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        payload: dict[str, Any],
        resume_state: dict[str, Any],
    ) -> AgentMessageResponse:
        inquiry_service = ProcurementSupplierInquiryService(async_session_factory)
        inquiry = await inquiry_service.create(
            session_id=snapshot.id,
            trace_id=trace_id,
            payload=payload,
            resume_state=resume_state,
        )
        inquiry_payload = self._supplier_inquiry_payload(
            inquiry_id=str(inquiry.id),
            payload=payload,
        )
        workflow = {
            "workflow": "procurement",
            "step": "supplier_confirmation",
            "requestId": payload.get("requestId"),
            "requestNo": payload.get("requestNo"),
            "supplierInquiry": inquiry_payload,
            "supplierInquiryId": str(inquiry.id),
            "resume_state": resume_state,
        }
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_waiting_supplier",
                "procurement_workflow": workflow,
            },
        )
        send_error = await self._send_supplier_inquiry(
            inquiry_id=str(inquiry.id),
            payload=inquiry_payload,
        )
        if send_error:
            await inquiry_service.mark_send_failed(str(inquiry.id), error=send_error)
            inquiry_payload["sendError"] = send_error
        else:
            await inquiry_service.mark_sent(str(inquiry.id))
        await self._publish(
            "workflow.procurement.supplier_inquiry_sent",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=inquiry_payload,
        )
        supplier = payload.get("currentSupplier")
        supplier_name = supplier.get("supplierName") if isinstance(supplier, dict) else None
        if inquiry_payload.get("requiresPrice") is False:
            prompt_message = (
                f"已向供应商 {supplier_name or '当前候选供应商'} 发起接单确认，"
                "询价单已包含价格，等待供应商确认是否接单。"
            )
        else:
            prompt_message = (
                f"已向供应商 {supplier_name or '当前候选供应商'} 发起询价，"
                "等待供应商回复报价并确认是否接单，交期按订单要求执行。"
            )
        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.supplier_inquiry_sent",
            assistant_message=prompt_message,
            status="procurement_waiting_supplier",
        )

    async def _fail_procurement_workflow(
        self,
        snapshot: SessionSnapshot,
        trace_id: str,
        exc: Exception,
    ) -> AgentMessageResponse:
        failure_message = self._procurement_failure_message(exc)
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_failed",
                "procurement_error": str(exc),
            },
        )
        await self._publish(
            "workflow.procurement.failed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"workflow": "procurement", "error": str(exc)},
        )
        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement.failed",
            assistant_message=failure_message,
            status="procurement_failed",
        )

    async def _complete_procurement_workflow(
        self,
        snapshot: SessionSnapshot,
        trace_id: str,
        result: dict[str, Any],
    ) -> AgentMessageResponse:
        compact_result = self._compact_procurement_result(result)
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_completed",
                "procurement_workflow": compact_result,
            },
        )
        await self._publish(
            "workflow.procurement.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=compact_result,
        )
        return await self._assistant_only(
            snapshot=await self.session_state.get_session(str(snapshot.id)),
            trace_id=trace_id,
            decision="workflow.procurement",
            assistant_message=self._procurement_success_message(compact_result),
            status="procurement_completed",
        )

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
        settings = get_settings()
        token = self._procurement_token(bearer_token, settings.procurement_token)
        if not token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.missing_token",
                assistant_message="解析设计文件需要 ERP token，请重新登录 ERP 后再上传。",
                status=str(snapshot.state.get("status") or "created"),
            )
        normalized_sheet_type = sheet_type.strip()
        if Path(original_filename or file_path.name).suffix.lower() == ".dxf":
            normalized_sheet_type = "mold_repair"
        if normalized_sheet_type == "mold_repair":
            return await self._upload_procurement_mold_repair(
                snapshot=snapshot,
                trace_id=trace_id,
                base_url=settings.procurement_base_url.strip(),
                token=token,
                file_path=file_path,
                original_filename=original_filename,
                timeout=max(600.0, settings.llm_timeout_seconds),
            )
        try:
            parse_result, ai_check_result = await asyncio.to_thread(
                self._parse_and_check_design_import,
                base_url=settings.procurement_base_url.strip(),
                token=token,
                file_path=file_path,
                sheet_type=normalized_sheet_type or sheet_type,
            )
        except Exception as exc:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.parse_failed",
                assistant_message=self._procurement_failure_message(exc),
                status=str(snapshot.state.get("status") or "created"),
            )

        state = self._design_import_state(
            snapshot=snapshot,
            file_path=file_path,
            original_filename=original_filename,
            parse_result=parse_result,
            ai_check_result=ai_check_result,
            sheet_type=normalized_sheet_type or sheet_type,
        )
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_design_import_parsed",
                "procurement_design_import": state,
            },
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            "workflow.procurement.design_import_parsed",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=state,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.parsed",
            assistant_message=self._design_import_message(state),
            status="procurement_design_import_parsed",
            interaction=self._design_import_interaction(state) if state.get("canImport") else None,
        )

    async def _upload_procurement_mold_repair(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        base_url: str,
        token: str,
        file_path: Path,
        original_filename: str,
        timeout: float,
    ) -> AgentMessageResponse:
        try:
            result = await asyncio.to_thread(
                ProcurementApiClient(
                    base_url=base_url,
                    token=token,
                    timeout=timeout,
                ).upload_mold_repair_drawing,
                file_path,
                original_filename,
            )
        except Exception as exc:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_mold_repair.report_failed",
                assistant_message=self._procurement_failure_message(exc),
                status=str(snapshot.state.get("status") or "created"),
            )

        state = self._mold_repair_state(
            file_path=file_path,
            original_filename=original_filename,
            result=result,
        )
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": "procurement_design_mold_repair_reported",
                "procurement_design_mold_repair": state,
            },
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            "workflow.procurement.design_mold_repair_reported",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=state,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_mold_repair.reported",
            assistant_message=self._mold_repair_message(state),
            status="procurement_design_mold_repair_reported",
            widgets=[self._mold_repair_widget(state)],
        )

    async def confirm_procurement_design_import(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        current = snapshot.state.get("procurement_design_import")
        if not isinstance(current, dict):
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.missing_state",
                assistant_message="当前会话没有待确认的设计上传解析结果，请先上传并解析设计文件。",
                status=str(snapshot.state.get("status") or "created"),
            )
        if current.get("importStatus") == "imported" or current.get("status") == "imported":
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.already_imported",
                assistant_message=self._design_import_imported_message(current),
                status="procurement_design_imported",
            )
        if payload.get("accepted") is False:
            cancelled = {**current, "importStatus": "cancelled", "updatedAt": datetime.now(UTC).isoformat()}
            await self.session_state.patch_state(str(snapshot.id), {"procurement_design_import": cancelled})
            return await self._assistant_only(
                snapshot=await self.session_state.get_session(str(snapshot.id)),
                trace_id=trace_id,
                decision="workflow.procurement.design_import.cancelled",
                assistant_message="已取消导入设计文件，未生成采购申请。",
                status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
                widgets=[self._design_import_widget(cancelled)],
            )

        settings = get_settings()
        token = self._procurement_token(bearer_token, settings.procurement_token)
        if not token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.missing_token",
                assistant_message="确认导入设计文件需要 ERP token，请重新登录 ERP 后再提交。",
                status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
            )
        import_payload = self._design_import_confirm_payload(current, payload)
        try:
            result = await asyncio.to_thread(
                ProcurementApiClient(settings.procurement_base_url.strip(), token=token).confirm_import,
                import_payload,
            )
        except Exception as exc:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="workflow.procurement.design_import.import_failed",
                assistant_message=self._procurement_failure_message(exc),
                status=str(snapshot.state.get("status") or "procurement_design_import_parsed"),
            )
        imported = {
            **current,
            "status": "imported",
            "importStatus": "imported",
            "confirmPayload": import_payload,
            "importResult": result,
            "requestId": self._first_non_empty(result, "requestId", "id", "purchaseRequestId"),
            "requestNo": self._first_non_empty(result, "requestNo", "businessNo", "purchaseRequestNo"),
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        await self.session_state.patch_state(
            str(snapshot.id),
            {"status": "procurement_design_imported", "procurement_design_import": imported},
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            "workflow.procurement.design_imported",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=imported,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_import.imported",
            assistant_message=self._design_import_imported_message(imported),
            status="procurement_design_imported",
        )

    async def bootstrap_procurement_approval(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        profile = self._approval_profile_for_snapshot(snapshot)
        return await self._bootstrap_approval_flow(
            snapshot=snapshot,
            trace_id=trace_id,
            bearer_token=bearer_token,
            profile=profile,
        )

    async def open_procurement_approval_detail(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        profile = self._approval_profile_for_snapshot(snapshot)
        return await self._open_approval_detail(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            profile=profile,
        )

    async def submit_procurement_approval_action(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
    ) -> AgentMessageResponse:
        profile = self._approval_profile_for_snapshot(snapshot)
        return await self._submit_approval_action(
            snapshot=snapshot,
            payload=payload,
            trace_id=trace_id,
            bearer_token=bearer_token,
            profile=profile,
        )

    async def _bootstrap_approval_flow(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str | None,
        bearer_token: str | None,
        profile: str,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        settings = get_settings()
        token = self._procurement_token(bearer_token, settings.procurement_token)
        if not token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.missing_token",
                assistant_message="读取主管审批待办需要 ERP token，请重新登录 ERP 后再进入审批会话。",
                status=str(snapshot.state.get("status") or "created"),
            )
        context_result = await asyncio.to_thread(
            self._approval_context_reader(profile),
            base_url=settings.procurement_base_url.strip(),
            token=token,
            timeout=settings.llm_timeout_seconds,
        )
        if context_result.get("canApprove") is not True:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.permission_denied",
                assistant_message=self._approval_permission_message(profile),
                status=str(snapshot.state.get("status") or "created"),
            )
        rows_payload = await asyncio.to_thread(
            self._load_current_approval_todos,
            profile,
            settings.procurement_base_url.strip(),
            token,
        )
        rows = self._current_approval_rows(profile, self._approval_rows(rows_payload))
        state = {
            "status": "listed",
            "profile": profile,
            "context": context_result.get("context") or {},
            "rows": rows,
            "total": len(rows),
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": self._approval_status(profile, "listed"),
                self._approval_state_key(profile): state,
            },
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            f"{self._approval_event_prefix(profile)}.listed",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=state,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision=f"{self._approval_event_prefix(profile)}.listed",
            assistant_message=self._approval_list_message(profile, rows),
            status=self._approval_status(profile, "listed"),
        )

    async def _open_approval_detail(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
        profile: str,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        request_id = self._int_or_none(payload.get("requestId") or payload.get("request_id"))
        if request_id is None:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.detail_missing_request",
                assistant_message="请选择一条包含 requestId 的审批待办后再查看详情。",
                status=str(snapshot.state.get("status") or self._approval_status(profile, "listed")),
            )
        settings = get_settings()
        token = self._procurement_token(bearer_token, settings.procurement_token)
        if not token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.missing_token",
                assistant_message="读取审批详情需要 ERP token，请重新登录 ERP 后再试。",
                status=str(snapshot.state.get("status") or self._approval_status(profile, "listed")),
            )
        detail = await asyncio.to_thread(
            self._approval_query_runner(profile),
            base_url=settings.procurement_base_url.strip(),
            token=token,
            query_type="request_detail",
            request_id=request_id,
        )
        current = self._approval_state(snapshot, profile)
        selected = {**self._approval_selected_row(current, request_id), **payload}
        state = {
            **current,
            "status": "detail_loaded",
            "selectedRequestId": request_id,
            "selected": selected,
            "detail": detail,
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": self._approval_status(profile, "detail"),
                self._approval_state_key(profile): state,
            },
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            f"{self._approval_event_prefix(profile)}.detail_loaded",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=state,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision=f"{self._approval_event_prefix(profile)}.detail_loaded",
            assistant_message="",
            status=self._approval_status(profile, "detail"),
            widgets=[self._approval_detail_widget(profile, detail)],
            interaction=self._approval_action_interaction(profile, detail, selected),
        )

    async def _submit_approval_action(
        self,
        *,
        snapshot: SessionSnapshot,
        payload: dict[str, Any],
        trace_id: str | None,
        bearer_token: str | None,
        profile: str,
    ) -> AgentMessageResponse:
        trace_id = trace_id or new_trace_id()
        action = str(payload.get("action") or "").strip() or "approve"
        request_id = self._int_or_none(payload.get("requestId") or payload.get("request_id"))
        current_state = self._approval_state(snapshot, profile)
        detail = current_state.get("detail") if isinstance(current_state.get("detail"), dict) else {}
        selected = current_state.get("selected") if isinstance(current_state.get("selected"), dict) else {}
        request_info = self._approval_request_info(detail)
        task_info = self._approval_task_info(detail)
        if request_id is None:
            request_id = self._int_or_none(
                self._first_non_empty(request_info, "requestId", "id")
                or self._first_non_empty(detail, "requestId", "id")
                or self._first_non_empty(selected, "requestId", "id")
            )
        if request_id is None:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.action_missing_request",
                assistant_message="当前没有可提交审批动作的 requestId，请先打开审批详情。",
                status=str(snapshot.state.get("status") or self._approval_status(profile, "detail")),
            )
        settings = get_settings()
        token = self._procurement_token(bearer_token, settings.procurement_token)
        if not token:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.missing_token",
                assistant_message="提交审批需要 ERP token，请重新登录 ERP 后再试。",
                status=str(snapshot.state.get("status") or self._approval_status(profile, "detail")),
            )
        task_id = (
            payload.get("taskId")
            or payload.get("task_id")
            or self._first_non_empty(task_info, "taskId", "id")
            or self._first_non_empty(detail, "taskId")
            or self._first_non_empty(selected, "taskId")
        )
        source_mode = (
            payload.get("sourceMode")
            or payload.get("source_mode")
            or self._first_non_empty(task_info, "sourceMode")
            or self._first_non_empty(detail, "sourceMode")
            or self._first_non_empty(selected, "sourceMode")
        )
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE and task_id in (None, ""):
            try:
                refreshed_detail = await asyncio.to_thread(
                    self._approval_query_runner(profile),
                    base_url=settings.procurement_base_url.strip(),
                    token=token,
                    query_type="request_detail",
                    request_id=request_id,
                )
            except Exception:
                refreshed_detail = None
            if isinstance(refreshed_detail, dict):
                detail = refreshed_detail
                request_info = self._approval_request_info(detail)
                task_info = self._approval_task_info(detail)
                task_id = (
                    self._first_non_empty(task_info, "taskId", "id")
                    or self._first_non_empty(detail, "taskId")
                    or self._first_non_empty(selected, "taskId")
                )
                source_mode = (
                    source_mode
                    or self._first_non_empty(task_info, "sourceMode")
                    or self._first_non_empty(detail, "sourceMode")
                    or self._first_non_empty(selected, "sourceMode")
                )
                request_id = self._int_or_none(
                    self._first_non_empty(request_info, "requestId", "id")
                    or self._first_non_empty(detail, "requestId", "id")
                    or request_id
                )
        idempotency_key = str(
            payload.get("idempotencyKey")
            or self._stable_hash({"profile": profile, "requestId": request_id, "action": action})
        )
        erp_payload = {
            "requestId": request_id,
            "taskId": task_id,
            "sourceMode": source_mode,
            "expectedDate": payload.get("expectedDate") or payload.get("expected_date"),
            "comment": payload.get("comment") or ("同意" if action == "approve" else "驳回"),
            "idempotencyKey": idempotency_key,
        }
        erp_payload = {key: value for key, value in erp_payload.items() if value not in (None, "")}
        try:
            result = await asyncio.to_thread(
                self._approval_action_runner(profile),
                base_url=settings.procurement_base_url.strip(),
                token=token,
                action=action,
                payload=erp_payload,
            )
        except Exception as exc:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision=f"{self._approval_event_prefix(profile)}.action_failed",
                assistant_message=self._procurement_failure_message(exc),
                status=str(snapshot.state.get("status") or self._approval_status(profile, "detail")),
            )
        success = {
            "status": "success",
            "profile": profile,
            "action": action,
            "requestId": request_id,
            "requestNo": self._approval_request_no({"detail": detail, "result": result})
            or self._first_non_empty(selected, "requestNo", "businessNo", "orderNo"),
            "idempotencyKey": idempotency_key,
            "payload": erp_payload,
            "detail": detail,
            "result": result,
            "submittedAt": datetime.now(UTC).isoformat(),
        }
        buyer_projection: dict[str, Any] | None = None
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE and action == "approve":
            split_detail = await self._load_purchase_split_detail(
                base_url=settings.procurement_base_url.strip(),
                token=token,
                request_id=request_id,
            )
            if isinstance(split_detail, dict):
                success["splitDetail"] = split_detail
            buyer_projection = await self._project_purchase_approval_to_buyer_task(
                approval=success,
                trace_id=trace_id,
            )
            success["buyerProjection"] = self._buyer_projection_summary(buyer_projection)
        try:
            refreshed_rows_payload = await asyncio.to_thread(
                self._load_current_approval_todos,
                profile,
                settings.procurement_base_url.strip(),
                token,
            )
        except Exception as exc:
            fallback_rows = [
                row
                for row in self._list_dicts(current_state.get("rows"))
                if self._int_or_none(self._first_non_empty(row, "requestId", "id")) != request_id
            ]
            refreshed_rows_payload = {"rows": fallback_rows, "total": len(fallback_rows)}
            success["refreshError"] = str(exc)
        refreshed_rows = self._current_approval_rows(
            profile,
            self._approval_rows(refreshed_rows_payload),
        )
        refreshed_rows = [
            row
            for row in refreshed_rows
            if self._int_or_none(self._first_non_empty(row, "requestId", "id")) != request_id
        ]
        latest_action_for_state = self._json_snapshot(
            {
                key: value
                for key, value in success.items()
                if key not in {"approvalState", "detail"}
            }
        )
        refreshed_state = {
            **current_state,
            "status": "listed",
            "profile": profile,
            "rows": refreshed_rows,
            "total": len(refreshed_rows),
            "selectedRequestId": None,
            "selected": None,
            "detail": None,
            "latestAction": latest_action_for_state,
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        refreshed_state = self._json_snapshot(refreshed_state)
        success["approvalState"] = refreshed_state
        await self.session_state.patch_state(
            str(snapshot.id),
            {
                "status": self._approval_status(profile, "listed"),
                self._approval_state_key(profile): refreshed_state,
            },
        )
        fresh_snapshot = await self.session_state.get_session(str(snapshot.id))
        await self._publish(
            f"{self._approval_event_prefix(profile)}.submitted",
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            payload=success,
        )
        return await self._assistant_only(
            snapshot=fresh_snapshot,
            trace_id=trace_id,
            decision=f"{self._approval_event_prefix(profile)}.submitted",
            assistant_message=self._approval_result_message(profile, success),
            status=self._approval_status(profile, "submitted"),
        )

    async def _project_purchase_approval_to_buyer_task(
        self,
        *,
        approval: dict[str, Any],
        trace_id: str,
    ) -> dict[str, Any]:
        service = BuyerProcurementTaskService(
            async_session_factory,
            auth_session_factory,
            session_state=self.session_state,
            event_store=self.event_bus,  # type: ignore[arg-type]
            procurement_orders=ProcurementOrderService(async_session_factory),
        )
        detail = approval.get("detail") if isinstance(approval.get("detail"), dict) else {}
        result = approval.get("result") if isinstance(approval.get("result"), dict) else {}
        task_payload = self._buyer_task_payload_from_purchase_approval(approval, detail, result)
        projection = await service.create_from_external_payload(task_payload)
        await self._publish(
            "workflow.buyer.procurement_intake_projected",
            snapshot=SessionSnapshot(
                id=UUID(projection["session"]["session_id"]),
                user_id=UUID(projection["session"]["user_id"]),
                title=projection["session"].get("title"),
                state=projection["session"].get("state") or {},
            ),
            trace_id=trace_id,
            payload={
                "approval": self._json_snapshot(
                    {key: value for key, value in approval.items() if key != "detail"}
                ),
                "task": self._json_snapshot(projection.get("task")),
            },
        )
        return projection

    async def _load_purchase_split_detail(
        self,
        *,
        base_url: str,
        token: str,
        request_id: int | None,
    ) -> dict[str, Any] | None:
        if request_id is None or not base_url or not token:
            return None
        try:
            client = ProcurementApiClient(base_url=base_url, token=token)
            return await asyncio.to_thread(client.get_split_detail, request_id)
        except Exception:
            return None

    def _parse_and_check_design_import(
        self,
        *,
        base_url: str,
        token: str,
        file_path: Path,
        sheet_type: str,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        client = ProcurementApiClient(base_url=base_url, token=token)
        parse_result = client.parse_design_file(file_path, sheet_type)
        ai_check_result = client.ai_check(parse_result)
        return parse_result, ai_check_result

    def _design_import_state(
        self,
        *,
        snapshot: SessionSnapshot,
        file_path: Path,
        original_filename: str,
        parse_result: dict[str, Any],
        ai_check_result: dict[str, Any],
        sheet_type: str,
    ) -> dict[str, Any]:
        preview_rows = self._design_preview_rows(parse_result)
        errors = self._list_any(parse_result.get("errors")) + self._list_any(ai_check_result.get("errors"))
        missing = self._list_any(parse_result.get("missingItems")) + self._list_any(ai_check_result.get("missingItems"))
        can_import = bool(parse_result.get("canImport") is True and not errors and not missing)
        parse_session_id = parse_result.get("sessionId") or parse_result.get("parseSessionId")
        display_filename = self._design_import_display_filename(
            {
                "fileName": parse_result.get("fileName"),
                "originalFilename": original_filename,
            },
            fallback=file_path.name,
        )
        idempotency_key = self._stable_hash(
            {"sessionId": str(snapshot.id), "fileName": original_filename, "parseSessionId": parse_session_id}
        )
        return {
            "fileName": display_filename,
            "displayFileName": display_filename,
            "originalFilename": original_filename,
            "erpFileName": parse_result.get("fileName"),
            "filePath": str(file_path),
            "parseSessionId": parse_session_id,
            "sheetType": parse_result.get("sheetType") or sheet_type,
            "status": "parsed",
            "parseResult": parse_result,
            "aiCheckResult": ai_check_result,
            "previewRows": preview_rows,
            "errors": errors,
            "warnings": self._list_any(parse_result.get("warnings")) + self._list_any(ai_check_result.get("warnings")),
            "missingItems": missing,
            "canImport": can_import,
            "importStatus": "pending" if can_import else "needs_fix",
            "idempotencyKey": idempotency_key,
            "createdAt": datetime.now(UTC).isoformat(),
            "updatedAt": datetime.now(UTC).isoformat(),
        }

    def _mold_repair_state(
        self,
        *,
        file_path: Path,
        original_filename: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        exceptions = self._list_dicts(result.get("exceptions"))
        warnings = self._list_any(result.get("warnings"))
        total_exceptions = self._int_or_none(
            self._first_non_empty(result, "totalExceptions", "total_exceptions")
        )
        now = datetime.now(UTC).isoformat()
        original_display_name = self._mold_repair_display_filename(original_filename)
        result_display_name = self._mold_repair_display_filename(
            self._first_non_empty(result, "fileName", "file_name")
        )
        file_name = (
            original_display_name
            if original_display_name and original_display_name != "design_upload"
            else result_display_name or self._mold_repair_display_filename(file_path.name)
        )
        factory_model = (
            self._mold_repair_factory_model(file_name)
            or self._mold_repair_factory_model(
                self._first_non_empty(result, "factoryModel", "factory_model")
            )
            or ""
        )
        return self._json_snapshot(
            {
                "fileName": file_name,
                "filePath": str(file_path),
                "sheetType": "mold_repair",
                "status": "reported",
                "factoryModel": factory_model,
                "oldDxf": self._first_non_empty(result, "oldDxf", "old_dxf"),
                "summaryModify": self._int_or_none(
                    self._first_non_empty(result, "summaryModify", "summary_modify")
                ) or 0,
                "summaryAdd": self._int_or_none(
                    self._first_non_empty(result, "summaryAdd", "summary_add")
                ) or 0,
                "summaryDelete": self._int_or_none(
                    self._first_non_empty(result, "summaryDelete", "summary_delete")
                ) or 0,
                "totalExceptions": total_exceptions if total_exceptions is not None else len(exceptions),
                "exceptions": exceptions,
                "warnings": warnings,
                "message": str(result.get("message") or ""),
                "result": result,
                "createdAt": now,
                "updatedAt": now,
            }
        )

    def _mold_repair_display_filename(self, value: Any) -> str:
        name = re.split(r"[\\/]", str(value or ""))[-1].strip()
        while True:
            cleaned = re.sub(r"^[0-9a-fA-F]{32}_+", "", name)
            if cleaned == name:
                return cleaned
            name = cleaned

    def _mold_repair_factory_model(self, value: Any) -> str:
        text = self._mold_repair_display_filename(value)
        if not text:
            return ""
        stem = Path(text).stem
        match = re.search(r"[A-Za-z]\d+(?:[-_][A-Za-z0-9]+)*-P\d+", stem, re.IGNORECASE)
        if match:
            return match.group(0).replace("_", "-")
        return re.sub(r"[-_]*(?:修改|修模|改模)?[-_]*$", "", stem)

    def _mold_repair_message(self, state: dict[str, Any]) -> str:
        erp_message = str(state.get("message") or "").strip()
        total_exceptions = self._int_or_none(state.get("totalExceptions")) or 0
        if erp_message:
            return erp_message if erp_message.endswith(("。", ".", "！", "!", "？", "?")) else f"{erp_message}。"
        return f"修模改模异常已上报，已创建 {total_exceptions} 条异常。"

    def _mold_repair_widget(self, state: dict[str, Any]) -> dict[str, Any]:
        exceptions = self._list_dicts(state.get("exceptions"))
        return {
            "id": f"design-mold-repair:{self._stable_hash(state)}",
            "type": "procurement.design_mold_repair.report",
            "title": f"修模改模异常上报：{state.get('fileName') or '-'}",
            "subtitle": f"模号 {state.get('factoryModel') or '-'}",
            "badges": ["已上报异常"],
            "stats": [
                {"label": "异常", "value": self._int_or_none(state.get("totalExceptions")) or 0},
                {"label": "修改", "value": self._int_or_none(state.get("summaryModify")) or 0},
                {"label": "添加", "value": self._int_or_none(state.get("summaryAdd")) or 0},
                {"label": "删除", "value": self._int_or_none(state.get("summaryDelete")) or 0},
            ],
            "sections": [
                {
                    "title": "异常明细",
                    "columns": [
                        {"key": "partNo", "label": "零件号"},
                        {"key": "changeType", "label": "类型"},
                        {"key": "material", "label": "材质"},
                        {"key": "summary", "label": "说明"},
                    ],
                    "rows": exceptions[:12],
                    "total": len(exceptions),
                    "truncated": len(exceptions) > 12,
                    "emptyText": "ERP 未返回异常明细",
                }
            ],
        }

    def _design_import_message(self, state: dict[str, Any]) -> str:
        errors = self._list_any(state.get("errors"))
        file_name = self._design_import_display_filename(state)
        if state.get("canImport"):
            return f"设计文件 {file_name} 已解析完成，可提交采购申请。"
        duplicate_record = self._duplicate_design_upload_record(errors)
        if duplicate_record:
            duplicate_label, duplicate_no = duplicate_record
            duplicate_suffix = f"：{duplicate_no}" if duplicate_no else ""
            return (
                f"设计文件 {file_name} 检测到重复上传，"
                f"已存在{duplicate_label}{duplicate_suffix}，请勿重复提交。"
            )
        error_text = "；".join(str(error) for error in errors[:3])
        suffix = f"：{error_text}" if error_text else ""
        return f"设计文件 {file_name} 已解析，但存在 {len(errors)} 个异常{suffix}。请修正后再上传。"

    def _duplicate_design_upload_record(self, errors: list[Any]) -> tuple[str, str] | None:
        for error in errors:
            text = str(error)
            if "duplicate upload" not in text.lower():
                continue
            match = re.search(r"\bPR[A-Za-z0-9_.-]+\b", text)
            if match:
                return "采购申请", match.group(0)
            match = re.search(r"\bDOD[A-Za-z0-9_.-]+\b", text)
            if match:
                return "设计草稿", match.group(0)
            _, _, suffix = text.partition(":")
            duplicate_no = suffix.strip()
            if duplicate_no and duplicate_no.lower() not in {"none", "null", "-"}:
                return "上传记录", duplicate_no
            return "相同上传记录", ""
        return None

    def _design_import_imported_message(self, state: dict[str, Any]) -> str:
        request_no = state.get("requestNo") or "-"
        return f"已提交采购申请：{request_no}。"

    def _design_import_widget(self, state: dict[str, Any]) -> dict[str, Any]:
        rows = self._list_dicts(state.get("previewRows"))
        return {
            "id": f"design-import:{state.get('idempotencyKey') or self._stable_hash(state)}",
            "type": "procurement.design_import.parse",
            "title": f"设计文件解析：{self._design_import_display_filename(state)}",
            "subtitle": "设计上传解析和 AI 校验",
            "badges": [str(state.get("importStatus") or "parsed")],
            "stats": [
                {"label": "明细", "value": len(rows)},
                {"label": "异常", "value": len(self._list_any(state.get("errors")))},
                {"label": "警告", "value": len(self._list_any(state.get("warnings")))},
            ],
            "sections": [{
                "title": "明细预览",
                "columns": [
                    {"key": "materialNo", "label": "物料号"},
                    {"key": "materialName", "label": "名称"},
                    {"key": "specification", "label": "规格"},
                    {"key": "quantity", "label": "数量"},
                ],
                "rows": [self._design_import_preview_row(row, index) for index, row in enumerate(rows[:12])],
                "total": len(rows),
                "truncated": len(rows) > 12,
                "emptyText": "ERP 未返回解析明细",
            }],
        }

    def _design_import_interaction(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": f"design-import-confirm:{state.get('idempotencyKey') or self._stable_hash(state)}",
            "type": "form",
            "title": "提交采购申请",
            "message": "确认后会提交到 ERP。",
            "actionType": "procurement.design_import.confirm",
            "riskLevel": "medium",
            "schema": [],
            "values": {
                "accepted": True,
                "remark": "",
                "urgencyLevel": "normal",
                "importMode": "new_request",
                "designOrderType": "new_model",
                "idempotencyKey": state.get("idempotencyKey"),
            },
            "submitLabel": "提交申请",
        }

    def _design_import_confirm_payload(self, current: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        parse_result = current.get("parseResult") if isinstance(current.get("parseResult"), dict) else {}
        return {
            "sessionId": current.get("parseSessionId") or parse_result.get("sessionId") or parse_result.get("parseSessionId"),
            "parseSessionId": current.get("parseSessionId"),
            "fileName": self._design_import_display_filename(current),
            "sheetType": current.get("sheetType"),
            "moldCode": parse_result.get("moldCode") or parse_result.get("mold_code"),
            "previewRows": self._list_dicts(current.get("previewRows")),
            "remark": payload.get("remark"),
            "urgencyLevel": payload.get("urgencyLevel") or "normal",
            "importMode": self._normalize_design_import_mode(payload.get("importMode")),
            "designOrderType": self._normalize_design_order_type(payload.get("designOrderType")),
            "designOrderSubType": payload.get("designOrderSubType") or "",
            "hasExistingPurchaseContext": bool(parse_result.get("hasExistingPurchaseContext")),
            "idempotencyKey": current.get("idempotencyKey"),
        }

    def _normalize_design_import_mode(self, value: Any) -> str:
        return "append_request" if str(value or "").strip() == "append_request" else "new_request"

    def _normalize_design_order_type(self, value: Any) -> str:
        return "repair_other" if str(value or "").strip() in {"repair_other", "customer_change", "process_abnormal", "process_improve", "repair", "other"} else "new_model"

    def _design_preview_rows(self, parse_result: dict[str, Any]) -> list[dict[str, Any]]:
        for key in ("previewRows", "preview_rows", "rows", "items", "details"):
            rows = parse_result.get(key)
            if isinstance(rows, list):
                return self._list_dicts(rows)
        data = parse_result.get("data")
        return self._design_preview_rows(data) if isinstance(data, dict) else []

    def _design_import_preview_row(self, row: dict[str, Any], index: int) -> dict[str, Any]:
        return {
            "materialNo": self._first_non_empty(row, "materialNo", "material_no", "itemCode", "partNo") or f"#{index + 1}",
            "materialName": self._first_non_empty(row, "materialName", "material_name", "itemName", "partName") or "-",
            "specification": self._first_non_empty(row, "specification", "spec", "model") or "-",
            "quantity": self._first_non_empty(row, "quantity", "qty") or "-",
        }

    def _design_import_display_filename(
        self,
        state: dict[str, Any],
        *,
        fallback: str = "-",
    ) -> str:
        value = (
            self._first_non_empty(state, "displayFileName", "originalFilename", "original_filename")
            or self._first_non_empty(state, "fileName", "file_name")
            or fallback
        )
        return self._strip_generated_upload_prefix(str(value or fallback).strip()) or fallback

    def _strip_generated_upload_prefix(self, file_name: str) -> str:
        generated_prefix_pattern = (
            r"^(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_"
        )
        return re.sub(generated_prefix_pattern, "", file_name, flags=re.IGNORECASE)

    def _approval_profile_for_snapshot(self, snapshot: SessionSnapshot) -> str:
        active_profile = self._active_role_profile(snapshot)
        approval_profile = role_capability(active_profile, "approvalProfile")
        if approval_profile == "purchase_manager":
            return PURCHASE_MANAGER_APPROVAL_PROFILE
        if approval_profile == "design_manager":
            return DESIGN_MANAGER_APPROVAL_PROFILE
        role_key = str(
            snapshot.state.get("roleResidentKey")
            or snapshot.state.get("roleContextKey")
            or snapshot.state.get("agent_profile")
            or ""
        )
        title = str(snapshot.title or "")
        if role_key == "purchase_manager" or title in {PURCHASE_MANAGER_RESIDENT_TITLE, PURCHASE_MANAGER_PAGE_TITLE}:
            return PURCHASE_MANAGER_APPROVAL_PROFILE
        return DESIGN_MANAGER_APPROVAL_PROFILE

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
        if isinstance(payload, list):
            return self._list_dicts(payload)
        if not isinstance(payload, dict):
            return []
        for key in ("rows", "records", "items", "list"):
            rows = payload.get(key)
            if isinstance(rows, list):
                return self._list_dicts(rows)
        data = payload.get("data")
        return self._approval_rows(data) if isinstance(data, (dict, list)) else []

    def _current_approval_rows(self, profile: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if profile != DESIGN_MANAGER_APPROVAL_PROFILE:
            return rows
        return [row for row in rows if self._is_design_manager_todo_row(row)]

    def _is_design_manager_todo_row(self, row: dict[str, Any]) -> bool:
        can_approve = self._bool_or_none(row.get("canDesignApprove", row.get("can_design_approve")))
        if can_approve is False:
            return False
        if can_approve is True:
            return True
        approval_status = str(
            row.get("approvalStatus")
            or row.get("approval_status")
            or ""
        ).strip().lower()
        if approval_status in {"design_pending", "pending_design"}:
            return True
        if approval_status in {"pending", "approved", "rejected", "cancelled", "design_approved"}:
            return False
        status_text = " ".join(
            str(row.get(key) or "")
            for key in (
                "status",
                "statusLabel",
                "approvalStatus",
                "stageCode",
                "stageLabel",
                "currentStageCode",
                "currentStageLabel",
                "currentStatusLabel",
            )
        ).lower()
        if any(
            token in status_text
            for token in (
                "split_group",
                "supplier_decision",
                "receiving",
                "finish",
                "approved",
                "拆单分组",
                "供应商决策",
                "收货验收",
                "完工入库",
                "已审批",
                "已通过",
            )
        ):
            return False
        return any(token in status_text for token in ("design_pending", "pending_design", "设计待审"))

    def _bool_or_none(self, value: Any) -> bool | None:
        if isinstance(value, bool):
            return value
        text = str(value or "").strip().lower()
        if text in {"true", "1", "yes", "y"}:
            return True
        if text in {"false", "0", "no", "n"}:
            return False
        return None

    def _approval_total(self, payload: Any, rows: list[dict[str, Any]]) -> int:
        parsed = self._int_or_none(self._first_non_empty(payload, "total", "count")) if isinstance(payload, dict) else None
        return parsed if parsed is not None else len(rows)

    def _approval_selected_row(self, state: dict[str, Any], request_id: int) -> dict[str, Any]:
        for row in self._list_dicts(state.get("rows")):
            if self._int_or_none(self._first_non_empty(row, "requestId", "id")) == request_id:
                return row
        return {}

    def _approval_permission_message(self, profile: str) -> str:
        return "当前 ERP 用户没有采购主管审批权限。" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "当前 ERP 用户没有设计主管审批权限。"

    def _approval_list_message(self, profile: str, rows: list[dict[str, Any]]) -> str:
        label = "采购主管审批" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计主管审批"
        return "" if rows else f"当前没有待处理的{label}待办。"

    def _approval_detail_message(self, profile: str, detail: dict[str, Any]) -> str:
        label = "采购主管审批" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计主管审批"
        request_no = self._approval_request_no(detail) or "当前申请"
        return f"已打开{label}详情：{request_no}。"

    def _approval_result_message(self, profile: str, result: dict[str, Any]) -> str:
        action = str(result.get("action") or "approve")
        request_no = self._approval_request_no(result) or str(result.get("requestId") or "当前申请")
        if profile == PURCHASE_MANAGER_APPROVAL_PROFILE:
            return f"采购主管已{'驳回' if action == 'reject' else '通过'}：{request_no}。"
        if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
            if action == "reject":
                return f"设计主管已驳回：{request_no}。"
            return f"设计主管已通过：{request_no}。"
        return f"审批动作已提交：{request_no}。"

    def _approval_list_widget(self, profile: str, rows: list[dict[str, Any]], total: int) -> dict[str, Any]:
        label = "采购主管审批" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计主管审批"
        return {
            "id": f"approval-list:{profile}:{self._stable_hash(rows)}",
            "type": f"procurement.{profile}.list",
            "title": f"{label}待办",
            "badges": [label],
            "stats": [{"label": "待办", "value": total}],
            "sections": [{
                "title": "审批列表",
                "columns": [{"key": "requestId", "label": "ID"}, {"key": "requestNo", "label": "单号"}, {"key": "title", "label": "标题"}],
                "rows": [self._approval_row(row) for row in rows[:20]],
                "total": total,
                "truncated": len(rows) > 20,
            }],
        }

    def _approval_detail_widget(self, profile: str, detail: dict[str, Any]) -> dict[str, Any]:
        rows = self._approval_detail_rows(detail)
        label = "采购审批详情" if profile == PURCHASE_MANAGER_APPROVAL_PROFILE else "设计审批详情"
        request_no = self._approval_request_no(detail) or "-"
        return {
            "id": f"approval-detail:{profile}:{self._stable_hash(detail)}",
            "type": f"procurement.{profile}.detail",
            "title": f"{label}：{request_no}",
            "badges": [label],
            "stats": [{"label": "明细", "value": len(rows)}],
            "sections": [{
                "title": "明细预览",
                "columns": [
                    {"key": "materialNo", "label": "编号"},
                    {"key": "materialName", "label": "名称"},
                    {"key": "materialMark", "label": "材质"},
                    {"key": "specification", "label": "规格"},
                    {"key": "quantity", "label": "数量"},
                ],
                "rows": rows,
                "total": len(rows),
                "truncated": False,
                "emptyText": "ERP 未返回明细",
            }],
        }

    def _approval_result_widget(self, profile: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": f"approval-result:{profile}:{result.get('idempotencyKey') or self._stable_hash(result)}",
            "type": f"procurement.{profile}.result",
            "title": "审批结果",
            "badges": [str(result.get("action") or "approve"), "已提交"],
            "stats": [{"label": "requestId", "value": result.get("requestId") or "-"}],
            "sections": [{
                "title": "流转结果",
                "columns": [{"key": "label", "label": "字段"}, {"key": "value", "label": "内容"}],
                "rows": [
                    {"label": "审批", "value": result.get("status")},
                    {"label": "采购员任务", "value": "已生成" if result.get("buyerProjection") else "未生成"},
                ],
            }],
        }

    def _approval_action_interaction(self, profile: str, detail: dict[str, Any], selected: dict[str, Any]) -> dict[str, Any]:
        request_info = self._approval_request_info(detail)
        task_info = self._approval_task_info(detail)
        request_id = (
            self._first_non_empty(request_info, "requestId", "id")
            or self._first_non_empty(detail, "requestId", "id")
            or self._first_non_empty(selected, "requestId", "id")
        )
        task_id = (
            self._first_non_empty(task_info, "taskId", "id")
            or self._first_non_empty(detail, "taskId")
            or self._first_non_empty(selected, "taskId")
        )
        source_mode = (
            self._first_non_empty(task_info, "sourceMode")
            or self._first_non_empty(detail, "sourceMode")
            or self._first_non_empty(selected, "sourceMode")
        )
        if profile == DESIGN_MANAGER_APPROVAL_PROFILE:
            return {
                "id": f"approval-action:{profile}:{request_id or self._stable_hash(detail)}",
                "type": "form",
                "title": "通过设计审批",
                "message": "通过后会流转到采购主管审批。",
                "actionType": "procurement.approval.action",
                "riskLevel": "medium",
                "schema": [],
                "values": {"action": "approve", "requestId": request_id, "comment": "同意", "rejectSupported": True},
                "submitLabel": "通过审批",
            }
        values = {"action": "approve", "requestId": request_id, "comment": "同意"}
        if task_id not in (None, ""):
            values["taskId"] = task_id
        if source_mode not in (None, ""):
            values["sourceMode"] = source_mode
        return {
            "id": f"approval-action:{profile}:{request_id or self._stable_hash(detail)}",
            "type": "form",
            "title": "提交审批",
            "message": "审批动作会提交 ERP。采购主管审批通过后会自动生成采购员拆单任务。",
            "actionType": "procurement.approval.action",
            "riskLevel": "medium",
            "schema": [
                {"name": "action", "label": "动作", "type": "select", "options": [{"label": "通过", "value": "approve"}, {"label": "驳回", "value": "reject"}]},
                {"name": "comment", "label": "审批意见", "type": "textarea"},
                {"name": "expectedDate", "label": "期望日期", "type": "date"},
            ],
            "values": values,
            "submitLabel": "提交审批",
        }

    def _approval_list_interaction(self, profile: str, rows: list[dict[str, Any]]) -> dict[str, Any] | None:
        options = []
        for index, row in enumerate(rows[:20]):
            request_id = self._first_non_empty(row, "requestId", "id")
            if request_id in (None, ""):
                continue
            value = {
                "requestId": request_id,
                "requestNo": self._first_non_empty(row, "requestNo", "businessNo", "orderNo"),
                "taskId": self._first_non_empty(row, "taskId", "id"),
                "sourceMode": self._first_non_empty(row, "sourceMode"),
            }
            options.append({
                "label": str(value.get("requestNo") or f"审批 {index + 1}"),
                "value": json.dumps({key: item for key, item in value.items() if item not in (None, "")}, ensure_ascii=False),
            })
        if not options:
            return None
        return {
            "id": f"approval-detail-open:{profile}:{self._stable_hash(options)}",
            "type": "select",
            "title": "查看审批详情",
            "message": "选择一条待办后查看详情。",
            "actionType": "procurement.approval.detail.open",
            "riskLevel": "low",
            "options": options,
            "defaultValue": options[0]["value"],
            "submitLabel": "查看详情",
        }

    def _approval_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "requestId": self._first_non_empty(row, "requestId", "id") or "-",
            "requestNo": self._first_non_empty(row, "requestNo", "businessNo", "orderNo") or "-",
            "title": self._first_non_empty(row, "title", "moldCode", "moldNo", "applyUserName") or "-",
            "taskId": self._first_non_empty(row, "taskId"),
            "sourceMode": self._first_non_empty(row, "sourceMode"),
        }

    def _approval_request_info(self, detail: dict[str, Any]) -> dict[str, Any]:
        request = detail.get("request")
        if isinstance(request, dict):
            return request
        data = detail.get("data")
        if isinstance(data, dict):
            nested = data.get("request")
            if isinstance(nested, dict):
                return nested
        return {}

    def _approval_task_info(self, detail: dict[str, Any]) -> dict[str, Any]:
        task = detail.get("task")
        if isinstance(task, dict):
            return task
        data = detail.get("data")
        if isinstance(data, dict):
            nested = data.get("task")
            if isinstance(nested, dict):
                return nested
        return {}

    def _approval_request_no(self, payload: dict[str, Any]) -> Any:
        request = self._approval_request_info(payload)
        detail = payload.get("detail") if isinstance(payload.get("detail"), dict) else {}
        result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
        return (
            self._first_non_empty(payload, "requestNo", "businessNo", "orderNo")
            or self._first_non_empty(request, "requestNo", "businessNo", "orderNo")
            or (self._approval_request_no(detail) if detail else None)
            or self._first_non_empty(result, "requestNo", "businessNo", "orderNo")
        )

    def _approval_detail_rows(self, detail: dict[str, Any]) -> list[dict[str, Any]]:
        for key in ("details", "items", "rows", "materialRows", "previewRows", "pendingDetails"):
            rows = self._list_dicts(detail.get(key))
            if rows:
                return [self._approval_detail_row(row) for row in rows]
        data = detail.get("data")
        return self._approval_detail_rows(data) if isinstance(data, dict) else []

    def _approval_detail_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            **row,
            "materialNo": self._first_non_empty(
                row,
                "materialNo",
                "material_no",
                "itemCodeFull",
                "item_code_full",
                "itemCode",
                "item_code",
                "partNo",
                "part_no",
                "code",
                "编号",
                "编码",
            )
            or "-",
            "materialName": self._first_non_empty(
                row,
                "materialName",
                "material_name",
                "itemName",
                "item_name",
                "partName",
                "part_name",
                "name",
                "名称",
            )
            or "-",
            "materialMark": self._first_non_empty(
                row,
                "materialMark",
                "material_mark",
                "material",
                "mark",
                "steelMark",
                "steel_mark",
                "材质",
                "材料",
            )
            or "-",
            "specification": self._first_non_empty(
                row,
                "specification",
                "specRaw",
                "spec_raw",
                "spec",
                "model",
                "size",
                "规格",
                "尺寸",
            )
            or "-",
            "quantity": self._first_non_empty(row, "quantity", "qty", "数量") or "-",
        }

    def _buyer_task_payload_from_purchase_approval(
        self,
        approval: dict[str, Any],
        detail: dict[str, Any],
        result: dict[str, Any],
    ) -> dict[str, Any]:
        request_id = approval.get("requestId")
        request_no = (
            self._first_non_empty(approval, "requestNo", "businessNo", "orderNo")
            or self._first_non_empty(detail, "requestNo", "businessNo", "orderNo")
            or self._first_non_empty(result, "requestNo", "businessNo", "orderNo")
        )
        split_detail = approval.get("splitDetail") if isinstance(approval.get("splitDetail"), dict) else {}
        details = (
            self._approval_detail_rows(split_detail)
            or self._approval_detail_rows(detail)
            or self._approval_detail_rows(result)
        )
        suppliers = self._first_list_dicts(detail, "suppliers", "candidateSuppliers", "supplierList") or self._first_list_dicts(result, "suppliers", "candidateSuppliers", "supplierList")
        split_groups = (
            self._first_list_dicts(split_detail, "splitGroups", "groups", "dispatchGroups")
            or self._first_list_dicts(detail, "splitGroups", "groups", "dispatchGroups")
            or self._first_list_dicts(result, "splitGroups", "groups", "dispatchGroups")
        )
        return {
            "requestKey": str(self._first_non_empty(result, "requestKey", "businessKey") or f"purchase-approval:{request_id}"),
            "source": "agent_purchase_manager_approved",
            "externalRequestId": str(request_id) if request_id is not None else None,
            "externalOrderId": self._first_non_empty(result, "externalOrderId", "orderId"),
            "orderNo": self._first_non_empty(result, "orderNo", "businessNo") or request_no,
            "requestNo": request_no,
            "orderType": "quote",
            "priceStatus": "requires_quote",
            "buyerErpUserId": self._first_non_empty(result, "buyerErpUserId", "buyerUserId"),
            "details": details,
            "suppliers": suppliers,
            "splitGroups": split_groups,
            "approvalResult": self._json_snapshot(
                {key: value for key, value in approval.items() if key != "detail"}
            ),
            "purchaseApproval": self._json_snapshot(detail),
            "splitDetail": self._json_snapshot(split_detail),
            "payload": self._json_snapshot(result),
        }

    def _buyer_projection_summary(self, projection: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(projection, dict):
            return None
        task = projection.get("task") if isinstance(projection.get("task"), dict) else {}
        session = projection.get("session") if isinstance(projection.get("session"), dict) else {}
        return self._json_snapshot(
            {
                "task": {
                    "id": self._first_non_empty(task, "id", "taskId"),
                    "status": self._first_non_empty(task, "status"),
                    "orderNo": self._first_non_empty(task, "orderNo", "purchaseOrderNo"),
                    "requestNo": self._first_non_empty(task, "requestNo", "businessNo"),
                    "externalRequestId": self._first_non_empty(task, "externalRequestId"),
                },
                "session": {
                    "sessionId": self._first_non_empty(session, "session_id", "id"),
                    "title": self._first_non_empty(session, "title"),
                },
            }
        )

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
        if any(self._is_procurement_attachment(attachment) for attachment in attachments):
            return True
        latest_file = snapshot.state.get("latest_file")
        if isinstance(latest_file, dict):
            filename = str(
                latest_file.get("original_filename")
                or latest_file.get("stored_filename")
                or ""
            )
            return Path(filename).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
        return False

    def _procurement_token(
        self,
        primary_token: str | None,
        fallback_token: str | None,
    ) -> str | None:
        token = (primary_token or "").strip() or (fallback_token or "").strip()
        if not token:
            return None
        scheme, _, value = token.partition(" ")
        if scheme.lower() == "bearer" and value.strip():
            return value.strip()
        return token

    def _has_procurement_intent(self, content: str) -> bool:
        normalized = content.lower()
        return any(keyword.lower() in normalized for keyword in PROCUREMENT_KEYWORDS)

    def _decision_from_tool_calls(
        self,
        tool_calls: list[dict[str, Any]],
        content: str,
    ) -> SkillRoutingDecision:
        for tool_call in tool_calls:
            function = tool_call.get("function") if isinstance(tool_call, dict) else None
            function = function if isinstance(function, dict) else {}
            name = function.get("name") or tool_call.get("name")
            arguments = self._parse_tool_arguments(
                function.get("arguments") or tool_call.get("arguments")
            )
            if name == "procurement_query":
                query = str(arguments.get("query") or "").strip() if "query" in arguments else content
                filters = arguments.get("filters")
                return SkillRoutingDecision(
                    skill_name="procurement_query",
                    query=query,
                    payload={
                        "intent": str(arguments.get("intent") or "").strip(),
                        "filters": filters if isinstance(filters, dict) else {},
                    },
                    source="llm",
                )
            if name == "outsource_query":
                query = str(arguments.get("query") or "").strip() if "query" in arguments else content
                return SkillRoutingDecision(
                    skill_name="outsource_query",
                    query=query,
                    source="llm",
                )
            if name == "outsource_followup":
                query = str(arguments.get("query") or "").strip() if "query" in arguments else content
                return SkillRoutingDecision(
                    skill_name="outsource_followup",
                    query=query,
                    source="llm",
                )
            if name == "outsource_exception":
                query = str(arguments.get("query") or "").strip() if "query" in arguments else content
                return SkillRoutingDecision(
                    skill_name="outsource_exception",
                    query=query,
                    source="llm",
                )
            if name == "outsource_action":
                skill_name = str(arguments.get("skillName") or arguments.get("skill_name") or "")
                payload = arguments.get("payload")
                return SkillRoutingDecision(
                    skill_name=f"outsource_action.{skill_name}" if skill_name else None,
                    payload=payload if isinstance(payload, dict) else {},
                    source="llm",
                )
            if name == "scheduling_query":
                query = str(arguments.get("query") or "").strip() if "query" in arguments else content
                filters = arguments.get("filters")
                return SkillRoutingDecision(
                    skill_name="scheduling_query",
                    query=query,
                    payload={
                        "intent": str(arguments.get("intent") or "").strip(),
                        "filters": filters if isinstance(filters, dict) else {},
                    },
                    source="llm",
                )
            if name == "part_status_query":
                return SkillRoutingDecision(
                    skill_name="part_status_query",
                    query=" ".join(
                        part
                        for part in (
                            str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip(),
                            str(arguments.get("partNo") or arguments.get("part_no") or "").strip(),
                        )
                        if part
                    ),
                    payload={
                        "moldNo": str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip(),
                        "partNo": str(arguments.get("partNo") or arguments.get("part_no") or "").strip(),
                        "projectNo": str(
                            arguments.get("projectNo") or arguments.get("project_no") or ""
                        ).strip(),
                    },
                )
            if name == "scheduling_action":
                action = str(arguments.get("action") or "").strip()
                payload = arguments.get("payload")
                return SkillRoutingDecision(
                    skill_name=f"scheduling_action.{action}" if action else None,
                    payload=payload if isinstance(payload, dict) else {},
                    source="llm",
                )
            if name == "procurement_action":
                skill_name = str(arguments.get("skillName") or arguments.get("skill_name") or "")
                payload = arguments.get("payload")
                return SkillRoutingDecision(
                    skill_name=f"procurement_action.{skill_name}" if skill_name else None,
                    payload=payload if isinstance(payload, dict) else {},
                    source="llm",
                )
            if name == "warehouse_query":
                intent = str(arguments.get("intent") or "").strip()
                mold_no = str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip()
                mold_no = mold_no or self._extract_warehouse_mold_no(content)
                warehouse_name = self._normalize_warehouse_name(
                    arguments.get("warehouseName") or arguments.get("warehouse_name")
                )
                if not intent:
                    if self._is_warehouse_list_question(content):
                        intent = "list_warehouses"
                    elif warehouse_name and self._warehouse_generic_mold_list_requested(
                        content,
                        warehouse_name=warehouse_name,
                        mold_no=mold_no,
                    ):
                        intent = "list_molds"
                    elif mold_no and not warehouse_name:
                        intent = "find_mold_warehouses"
                    else:
                        intent = "list_parts"
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=" ".join(part for part in (warehouse_name, mold_no) if part),
                    payload={
                        "intent": intent,
                        "warehouseName": warehouse_name,
                        "moldNo": mold_no,
                    },
                    source="llm",
                )
            if name == "account_permission_query":
                intent = str(arguments.get("intent") or "diagnose").strip() or "diagnose"
                return SkillRoutingDecision(
                    skill_name="account_permission_query",
                    query=str(arguments.get("question") or content).strip(),
                    payload={
                        "intent": intent,
                        "targetUserId": arguments.get("targetUserId") or arguments.get("target_user_id"),
                        "roleIds": arguments.get("roleIds") or arguments.get("role_ids"),
                        "roleId": arguments.get("roleId") or arguments.get("role_id"),
                        "menuIds": arguments.get("menuIds") or arguments.get("menu_ids"),
                        "question": str(arguments.get("question") or content).strip(),
                    },
                    source="llm",
                )
        return SkillRoutingDecision(source="llm")

    def _fallback_skill_route(
        self,
        content: str,
        *,
        reason: str,
        snapshot: SessionSnapshot | None = None,
    ) -> SkillRoutingDecision:
        explicit_action = self._explicit_procurement_followup_action_route(content)
        if explicit_action.skill_name:
            explicit_action.error = reason
            return explicit_action
        warehouse_context_decision = self._fallback_warehouse_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
            context_only=True,
        )
        if warehouse_context_decision.skill_name:
            return warehouse_context_decision
        part_status_decision = self._fallback_part_status_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
        )
        if part_status_decision.skill_name:
            return part_status_decision
        warehouse_decision = self._fallback_warehouse_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
        )
        if warehouse_decision.skill_name:
            return warehouse_decision
        account_permission_decision = self._fallback_account_permission_skill_route(
            content,
            reason=reason,
        )
        if account_permission_decision.skill_name:
            return account_permission_decision
        if self._fallback_has_procurement_query_intent(content):
            return SkillRoutingDecision(
                skill_name="procurement_query",
                query=self._extract_procurement_query(content),
                source="fallback",
                error=reason,
            )
        if self._fallback_has_scheduling_query_intent(content):
            return SkillRoutingDecision(
                skill_name="scheduling_query",
                query=content,
                payload={"intent": self._infer_scheduling_query_intent(content), "filters": {}},
                source="fallback",
                error=reason,
            )
        mold_no = self._extract_warehouse_mold_no(content)
        if mold_no and self._is_bare_warehouse_mold_no(content, mold_no):
            return SkillRoutingDecision(source="fallback", error=reason)
        outsource_route = route_outsource_manager_message(
            content,
            extract_query=lambda: self._extract_outsource_query(content),
            extract_project_no=lambda: extract_project_no(content),
        )
        if outsource_route.category != "chat" and outsource_route.skill_name:
            return SkillRoutingDecision(
                skill_name=outsource_route.skill_name,
                query=outsource_route.query,
                payload=outsource_route.payload,
                source="fallback",
                error=reason,
            )
        return SkillRoutingDecision(source="fallback", error=reason)

    def _role_scoped_preflight_route(
        self,
        content: str,
        *,
        active_role_key: str | None,
        reason: str,
        snapshot: SessionSnapshot | None = None,
    ) -> SkillRoutingDecision:
        part_status_decision = self._fallback_part_status_skill_route(
            content,
            reason=reason,
            snapshot=snapshot,
        )
        if part_status_decision.skill_name:
            return part_status_decision
        active_profile = role_profile_for_key(active_role_key or "")
        if role_capability(active_profile, "warehouseQuery", False):
            warehouse_decision = self._fallback_warehouse_skill_route(
                content,
                reason=reason,
                snapshot=snapshot,
            )
            if warehouse_decision.skill_name:
                return warehouse_decision
            mold_no = self._extract_warehouse_mold_no(content)
            if mold_no and self._is_bare_warehouse_mold_no(content, mold_no):
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=mold_no,
                    payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
                    source="fallback",
                    error=reason,
                )
        if active_role_key == "outsource_manager":
            outsource_route = route_outsource_manager_message(
                content,
                extract_query=lambda: self._extract_outsource_query(content),
                extract_project_no=lambda: extract_project_no(content),
            )
            if outsource_route.category != "chat" and outsource_route.skill_name:
                return SkillRoutingDecision(
                    skill_name=outsource_route.skill_name,
                    query=outsource_route.query,
                    payload=outsource_route.payload,
                    source="fallback",
                    error=reason,
                )
        if active_role_key == "production_planner" and self._production_planner_should_query_scheduling(content):
            return SkillRoutingDecision(
                skill_name="scheduling_query",
                query=content,
                payload={"intent": self._infer_scheduling_query_intent(content), "filters": {}},
                source="fallback",
                error=reason,
            )
        return SkillRoutingDecision(source="fallback", error=reason)

    def _fallback_account_permission_skill_route(
        self,
        content: str,
        *,
        reason: str,
    ) -> SkillRoutingDecision:
        normalized = content.lower()
        if not any(keyword.lower() in normalized for keyword in ACCOUNT_PERMISSION_QUERY_KEYWORDS):
            return SkillRoutingDecision(source="fallback", error=reason)
        return SkillRoutingDecision(
            skill_name="account_permission_query",
            query=content,
            payload={"intent": "diagnose", "question": content},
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
        if not self._part_status_query_requested(content, snapshot):
            return SkillRoutingDecision(source="fallback", error=reason)
        payload = self._part_status_payload_from_context(snapshot, content, {})
        mold_no = str(payload.get("moldNo") or "").strip()
        part_no = str(payload.get("partNo") or "").strip()
        return SkillRoutingDecision(
            skill_name="part_status_query",
            query=" ".join(part for part in (mold_no, part_no) if part),
            payload=payload,
            source="context" if self._part_status_has_pending(snapshot) else "fallback",
            error=reason,
        )

    def _part_status_query_requested(
        self,
        content: str,
        snapshot: SessionSnapshot | None = None,
    ) -> bool:
        if self._part_status_has_pending(snapshot):
            return True
        if any(keyword in content for keyword in ("零件状态", "零件进度")):
            return True
        has_part_code = bool(self._extract_part_status_part_no(content))
        has_mold_no = bool(self._extract_part_status_mold_no(content))
        has_part_context = "零件" in content or has_part_code or has_mold_no
        if any(keyword in content for keyword in PART_STATUS_QUERY_KEYWORDS) and has_part_context:
            return True
        return (
            ("状态" in content or "进度" in content)
            and has_part_context
        )

    def _part_status_payload_from_context(
        self,
        snapshot: SessionSnapshot | None,
        content: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        context = self._part_status_context(snapshot)
        pending = context.get("pendingQuery") if isinstance(context.get("pendingQuery"), dict) else {}
        mold_no = str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
        part_no = str(payload.get("partNo") or payload.get("part_no") or "").strip()
        project_no = str(payload.get("projectNo") or payload.get("project_no") or "").strip()
        mold_no = mold_no or self._extract_part_status_mold_no(content) or str(pending.get("moldNo") or "").strip()
        part_no = part_no or self._extract_part_status_part_no(content) or str(pending.get("partNo") or "").strip()
        project_no = (
            project_no
            or self._extract_part_status_project_no(content)
            or str(pending.get("projectNo") or "").strip()
        )
        return {
            "moldNo": mold_no,
            "partNo": part_no,
            "projectNo": project_no,
        }

    def _part_status_context(self, snapshot: SessionSnapshot | None) -> dict[str, Any]:
        if snapshot is None:
            return {}
        context = snapshot.state.get(PART_STATUS_CONTEXT_STATE_KEY)
        return context if isinstance(context, dict) else {}

    def _part_status_has_pending(self, snapshot: SessionSnapshot | None) -> bool:
        context = self._part_status_context(snapshot)
        pending = context.get("pendingQuery")
        return isinstance(pending, dict) and pending.get("type") == "part_status_query"

    def _extract_part_status_mold_no(self, content: str) -> str:
        match = PART_STATUS_MOLD_CODE_RE.search(content)
        return match.group(0) if match else ""

    def _extract_part_status_part_no(self, content: str) -> str:
        candidates = self._extract_part_status_part_candidates(content)
        return candidates[0] if len(candidates) == 1 else ""

    def _extract_part_status_part_candidates(self, content: str) -> list[str]:
        masked = self._mask_part_status_mold_no(content)
        candidates: list[str] = []
        for pattern, group_index in (
            (PART_STATUS_EXPLICIT_PART_RE, 1),
            (PART_STATUS_TRAILING_PART_RE, 1),
            (PART_STATUS_PART_CODE_RE, 0),
        ):
            for match in pattern.finditer(masked):
                candidate = match.group(group_index).strip()
                if self._is_part_status_part_candidate(candidate):
                    normalized = self._normalize_part_status_part_candidate(candidate)
                    if normalized and normalized not in candidates:
                        candidates.append(normalized)
        return candidates

    def _mask_part_status_mold_no(self, content: str) -> str:
        return PART_STATUS_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)

    def _extract_part_status_project_no(self, content: str) -> str:
        match = PART_STATUS_PROJECT_RE.search(content)
        return match.group(1).strip() if match else ""

    def _part_status_incomplete_code_parts(
        self,
        content: str,
        mold_no: str,
        part_no: str,
    ) -> list[str]:
        missing: list[str] = []
        if (mold_no and not self._is_complete_mold_no(mold_no)) or (
            not mold_no and self._extract_incomplete_mold_no(content)
        ):
            missing.append("模具号")
        if (part_no and not self._is_complete_part_no(part_no)) or (
            not part_no and self._extract_incomplete_part_no(content)
        ):
            missing.append("零件号")
        return missing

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
        code = self._normalize_part_status_part_candidate(value)
        if not code:
            return False
        if PART_STATUS_MOLD_CODE_RE.fullmatch(code):
            return False
        if "-" in code or "_" in code:
            prefix, suffix = re.split(r"[-_]", code, maxsplit=1)
            return bool(prefix and re.search(r"\d", suffix or ""))
        return bool(len(code) >= 4 and re.search(r"[A-Z]", code.upper()) and re.search(r"\d", code))

    def _extract_incomplete_mold_no(self, content: str) -> str:
        masked = WAREHOUSE_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)
        match = INCOMPLETE_MOLD_CODE_RE.search(masked)
        return match.group(0).strip() if match else ""

    def _extract_incomplete_part_no(self, content: str) -> str:
        masked = self._mask_part_status_mold_no(content)
        for match in INCOMPLETE_PART_CODE_RE.finditer(masked):
            candidate = self._normalize_part_status_part_candidate(match.group(0))
            upper = candidate.upper()
            if not candidate or upper in PART_STATUS_PART_CODE_EXCLUSIONS:
                continue
            if len(candidate) < 2:
                continue
            if self._is_complete_part_no(candidate):
                continue
            if re.fullmatch(r"[A-Z]{1,3}", upper) and not any(keyword in content for keyword in ("零件", "零件号", "part")):
                continue
            return candidate
        return ""

    def _incomplete_code_message(self, fields: list[str], *, query_type: str) -> str:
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
        if query_type == "warehouse":
            return f"识别到{field_text}可能不完整，请补全后再查库{example_text}。"
        return f"识别到{field_text}可能不完整，请补全后再查询零件状态{example_text}。"

    def _is_part_status_part_candidate(self, value: str) -> bool:
        candidate = self._normalize_part_status_part_candidate(value)
        upper = candidate.upper()
        if not candidate or upper in PART_STATUS_PART_CODE_EXCLUSIONS:
            return False
        if PART_STATUS_MOLD_CODE_RE.fullmatch(candidate):
            return False
        if upper.startswith(("WO", "PO", "PR")):
            return False
        return bool(re.search(r"[A-Z]", upper) and re.search(r"\d", upper))

    def _normalize_part_status_part_candidate(self, value: str) -> str:
        return value.strip().strip("，,。；;：:()（）[]【】")

    def _part_status_missing_message(
        self,
        mold_no: str,
        part_no: str,
        missing: list[str],
    ) -> str:
        if "moldNo" in missing and "partNo" in missing:
            return "查询零件状态需要先提供模具号和零件号，请补充这两个信息。"
        if "moldNo" in missing:
            return f"查询零件 {part_no or ''} 的状态还需要模具号，请补充模具号。"
        return f"查询模具 {mold_no or ''} 的零件状态还需要零件号，请补充零件号。"

    async def _patch_part_status_query_context(
        self,
        snapshot: SessionSnapshot,
        context: dict[str, Any],
    ) -> SessionSnapshot:
        patched_snapshot = await self.session_state.patch_state(
            str(snapshot.id),
            {PART_STATUS_CONTEXT_STATE_KEY: context},
        )
        if isinstance(patched_snapshot, SessionSnapshot):
            return patched_snapshot
        return SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, PART_STATUS_CONTEXT_STATE_KEY: context},
        )

    def _production_planner_should_query_scheduling(self, content: str) -> bool:
        normalized = content.strip().lower()
        if not normalized:
            return False
        if normalized in PRODUCTION_PLANNER_SMALLTALK:
            return False
        if self._production_planner_should_write_scheduling(content):
            return False
        explicit_query_markers = (
            "排产",
            "预排",
            "排程",
            "工序",
            "工时",
            "机台",
            "设备",
            "甘特",
            "风险",
            "延期",
            "负载",
            "异常",
            "插单",
            "急单",
            "项目进度",
            "模具进度",
            "工艺调整",
            "路线调整",
            "委外建议",
            "委外供应商",
            "产能",
            "生产计划",
            "aps",
            "schedule",
            "scheduling",
        )
        return any(marker in normalized for marker in explicit_query_markers)

    def _production_planner_should_continue_scheduling(self, snapshot: SessionSnapshot, content: str) -> bool:
        context = self._scheduling_context(snapshot)
        return (
            str(context.get("pendingIntent") or "") == "part_operations"
            and bool(context.get("lastMold"))
            and bool(self._extract_scheduling_part_no(content, context=context))
        )

    def _scheduling_context(self, snapshot: SessionSnapshot) -> dict[str, Any]:
        context = snapshot.state.get("scheduling_context")
        return context if isinstance(context, dict) else {}

    def _scheduling_filters_from_text(
        self,
        content: str,
        *,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        filters: dict[str, Any] = {}
        order_match = SCHEDULING_ORDER_CODE_RE.search(content)
        if order_match:
            filters["order"] = order_match.group(0).upper()
        preplan_match = SCHEDULING_PREPLAN_SESSION_RE.search(content)
        if preplan_match:
            filters["preplanSessionId"] = preplan_match.group(0).upper()

        full_part_match = SCHEDULING_FULL_PART_CODE_RE.search(content)
        if full_part_match:
            full_part = full_part_match.group(1).upper()
            filters["part"] = full_part
            mold_match = SCHEDULING_MOLD_CODE_RE.search(full_part)
            if mold_match:
                filters["mold"] = mold_match.group(1).upper()
            return filters

        mold_match = SCHEDULING_MOLD_CODE_RE.search(content)
        mold = mold_match.group(1).upper() if mold_match else ""

        part = self._extract_scheduling_part_no(content, context=context)
        if not mold and part and context:
            mold = str(context.get("lastMold") or "").strip().upper()
        if mold:
            filters["mold"] = mold
        if part:
            filters["part"] = self._scheduling_part_item(mold, part)
        return filters

    def _extract_scheduling_part_no(
        self,
        content: str,
        *,
        context: dict[str, Any] | None = None,
    ) -> str:
        full_part_match = SCHEDULING_FULL_PART_CODE_RE.search(content)
        if full_part_match:
            return full_part_match.group(1).upper()

        for label in ("零件号", "零件", "钢料号", "钢料", "part"):
            match = re.search(
                rf"{label}\s*[:：=是为]?\s*([A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+){{0,4}})",
                content,
                re.I,
            )
            if match:
                return match.group(1).upper()

        if context and str(context.get("pendingIntent") or "") == "part_operations":
            token = content.strip().upper()
            if (
                SCHEDULING_PART_TOKEN_RE.fullmatch(token)
                and not SCHEDULING_ORDER_CODE_RE.fullmatch(token)
                and not SCHEDULING_MOLD_CODE_RE.fullmatch(token)
            ):
                return token
        return ""

    def _scheduling_part_item(self, mold: str, part: str) -> str:
        normalized_part = str(part or "").strip().upper()
        normalized_mold = str(mold or "").strip().upper()
        if not normalized_part:
            return ""
        if normalized_mold and not normalized_part.startswith(f"{normalized_mold}-"):
            return f"{normalized_mold}-{normalized_part}"
        return normalized_part

    def _production_planner_should_write_scheduling(self, content: str) -> bool:
        normalized = content.strip().lower()
        if not normalized:
            return False
        if self._scheduling_text_mentions_exception_action(content):
            return True
        if re.search(r"(正式|APS|批量).{0,8}排[产程]|排[产程].{0,8}(正式|APS|批量)", content, re.I):
            return True
        if re.search(r"(重排|重新排产|取消排产|退回排产|落库)", content, re.I):
            return True
        if re.search(
            r"(下达|确认|执行|提交|接受|选择|同意).{0,8}(委外|外协|outsource)"
            r"|"
            r"(委外|外协|outsource).{0,8}(下达|确认|执行|提交|接受|选择|同意)",
            content,
            re.I,
        ):
            return True
        return any(keyword.lower() in normalized for keyword in SCHEDULING_WRITE_KEYWORDS)

    def _is_scheduling_text_confirmation(self, content: str) -> bool:
        normalized = content.strip().lower()
        if not normalized:
            return False
        return any(keyword.lower() in normalized for keyword in SCHEDULING_TEXT_CONFIRM_KEYWORDS)

    def _scheduling_text_mentions_outsource(self, content: str) -> bool:
        normalized = content.lower()
        return any(keyword in normalized for keyword in ("委外", "外协", "outsource"))

    def _scheduling_text_mentions_exception_action(self, content: str) -> bool:
        normalized = content.strip().lower()
        if not normalized:
            return False
        if any(keyword in normalized for keyword in ("查看", "查询", "列表", "详情", "有哪些", "多少", "list", "query")):
            return False
        return any(
            keyword in normalized
            for keyword in (
                "异常处理",
                "处理异常",
                "异常上报",
                "上报异常",
                "报异常",
                "登记异常",
                "提交异常",
                "新增异常",
                "create exception",
                "report exception",
            )
        )

    def _scheduling_action_values(self, payload: dict[str, Any]) -> dict[str, Any]:
        values: dict[str, Any] = {}
        nested_payload = payload.get("payload")
        if isinstance(nested_payload, dict):
            values.update(nested_payload)
        nested_values = payload.get("values")
        if isinstance(nested_values, dict):
            values.update(nested_values)
        for key, value in payload.items():
            if key in {"payload", "values", "actionType", "action_type", "selectedValue", "requestId", "selection", "value"}:
                continue
            if value not in (None, ""):
                values[key] = value
        return values

    def _scheduling_values_with_context(
        self,
        snapshot: SessionSnapshot,
        values: dict[str, Any],
    ) -> dict[str, Any]:
        merged = dict(values)
        context = self._scheduling_context(snapshot)
        preplan = snapshot.state.get("scheduling_preplan")
        preplan = preplan if isinstance(preplan, dict) else {}
        defaults = {
            "order": preplan.get("order") or context.get("lastOrder"),
            "part": preplan.get("part") or context.get("lastPart"),
            "mold": preplan.get("mold") or context.get("lastMold"),
            "preplanSessionId": preplan.get("sessionId") or preplan.get("preplanSessionId"),
        }
        for key, value in defaults.items():
            if merged.get(key) in (None, "") and value not in (None, ""):
                merged[key] = value
        preplan_rows = self._list_dicts(merged.get("preplanRows"))
        if preplan_rows and (merged.get("mold") in (None, "") or merged.get("part") in (None, "")):
            order = str(merged.get("order") or "").strip()
            matching_row = next(
                (
                    row
                    for row in preplan_rows
                    if not order or str(self._first_non_empty(row, "order", "orderNo", "workOrderNo") or "").strip() == order
                ),
                preplan_rows[0],
            )
            if merged.get("mold") in (None, ""):
                mold = self._first_non_empty(matching_row, "mold", "mold_code", "moldNo")
                if mold not in (None, ""):
                    merged["mold"] = mold
            if merged.get("part") in (None, ""):
                part = self._first_non_empty(matching_row, "part", "partNo", "part_no", "item", "item_id")
                if part not in (None, ""):
                    merged["part"] = part
        if merged.get("mold") and merged.get("part"):
            merged["part"] = self._scheduling_part_item(str(merged.get("mold")), str(merged.get("part")))
        return {key: value for key, value in merged.items() if value not in (None, "")}

    async def _scheduling_enrich_formal_action_values(
        self,
        action: str,
        values: dict[str, Any],
        settings: Any,
    ) -> str | None:
        if action == "formal_schedule_batch":
            return await self._scheduling_enrich_batch_action_values(values, settings)
        if action != "formal_schedule_part" or self._scheduling_has_part(values):
            return None
        order = self._scheduling_order_value(values)
        if not order:
            return None
        base_url = str(getattr(settings, "scheduling_base_url", "") or "").strip()
        if not base_url:
            return "已识别为正式排产，但尚未配置排产系统地址，无法自动读取工单零件。"
        try:
            response = await asyncio.to_thread(
                self._scheduling_fetch_order_parts,
                base_url,
                str(getattr(settings, "scheduling_api_token", "") or "").strip(),
                float(getattr(settings, "scheduling_timeout_seconds", 60.0) or 60.0),
                order,
            )
        except SchedulingApiError as exc:
            return f"未能读取工单 {order} 的零件列表，正式排产未执行。排产系统返回：{exc.message}"
        except httpx.HTTPError as exc:
            return f"未能连接排产系统读取工单 {order} 的零件列表，正式排产未执行。原因：{exc}"

        parts = self._scheduling_parts_from_response(response)
        part = self._scheduling_preferred_part(parts)
        if not part:
            return f"工单 {order} 没有返回可排产零件，正式排产未执行。请先在排产工作台确认该工单的零件列表。"
        values["part"] = part
        values["autoSelectedPart"] = part
        return None

    async def _scheduling_enrich_batch_action_values(
        self,
        values: dict[str, Any],
        settings: Any,
    ) -> str | None:
        if self._scheduling_has_orders(values):
            return None
        batch_scope = str(values.get("batchScope") or values.get("batch_scope") or "").strip()
        if batch_scope != "pending_orders":
            return None
        base_url = str(getattr(settings, "scheduling_base_url", "") or "").strip()
        if not base_url:
            return "已识别为批量正式排产，但尚未配置排产系统地址，无法读取待排产工单。"
        try:
            response = await asyncio.to_thread(
                self._scheduling_fetch_orders,
                base_url,
                str(getattr(settings, "scheduling_api_token", "") or "").strip(),
                float(getattr(settings, "scheduling_timeout_seconds", 60.0) or 60.0),
                "pending",
            )
        except SchedulingApiError as exc:
            return f"未能读取待排产工单列表，批量正式排产未执行。排产系统返回：{exc.message}"
        except httpx.HTTPError as exc:
            return f"未能连接排产系统读取待排产工单列表，批量正式排产未执行。原因：{exc}"
        orders = self._scheduling_order_names_from_response(response)
        if not orders:
            return "排产系统没有返回待排产工单，批量正式排产未执行。"
        values["orders"] = orders
        values["autoSelectedOrders"] = orders
        return None

    def _scheduling_fetch_order_parts(
        self,
        base_url: str,
        token: str,
        timeout: float,
        order: str,
    ) -> dict[str, Any]:
        client = SchedulingApiClient(base_url, token=token, timeout=timeout)
        return client.list_parts(order=order)

    def _scheduling_fetch_orders(
        self,
        base_url: str,
        token: str,
        timeout: float,
        status: str,
    ) -> dict[str, Any]:
        client = SchedulingApiClient(base_url, token=token, timeout=timeout)
        return client.list_orders(status=status)

    def _scheduling_has_part(self, values: dict[str, Any]) -> bool:
        return any(values.get(key) not in (None, "") for key in ("part", "item", "item_id", "partNo", "partName", "steelMaterial"))

    def _scheduling_has_orders(self, values: dict[str, Any]) -> bool:
        orders = values.get("orders")
        if isinstance(orders, list) and any(item not in (None, "") for item in orders):
            return True
        return any(values.get(key) not in (None, "") for key in ("items", "selectedItems", "selected_parts"))

    def _scheduling_order_value(self, values: dict[str, Any]) -> str:
        return str(
            values.get("order")
            or values.get("orderNo")
            or values.get("workOrderNo")
            or values.get("gongdan_id")
            or values.get("mo_ref")
            or ""
        ).strip()

    def _scheduling_parts_from_response(self, response: dict[str, Any]) -> list[dict[str, Any]]:
        candidates: list[Any] = [response]
        data = response.get("data") if isinstance(response, dict) else None
        if isinstance(data, dict):
            candidates.append(data)
        elif isinstance(data, list):
            return self._list_dicts(data)
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            for key in ("parts", "rows", "items", "data"):
                rows = candidate.get(key)
                if isinstance(rows, list):
                    return self._list_dicts(rows)
        return []

    def _scheduling_order_names_from_response(self, response: dict[str, Any]) -> list[str]:
        candidates: list[Any] = [response]
        data = response.get("data") if isinstance(response, dict) else None
        if isinstance(data, dict):
            candidates.append(data)
        elif isinstance(data, list):
            rows = self._list_dicts(data)
            return self._scheduling_order_names_from_rows(rows)
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            for key in ("orders", "rows", "items", "data"):
                rows = candidate.get(key)
                if isinstance(rows, list):
                    return self._scheduling_order_names_from_rows(self._list_dicts(rows))
        return []

    def _scheduling_order_names_from_rows(self, rows: list[dict[str, Any]]) -> list[str]:
        names: list[str] = []
        for row in rows:
            name = str(self._first_non_empty(row, "name", "gongdan_id", "order", "orderNo", "workOrderNo") or "").strip()
            if name and name not in names:
                names.append(name)
        return names

    def _scheduling_preferred_part(self, parts: list[dict[str, Any]]) -> str:
        def part_name(row: dict[str, Any]) -> str:
            return str(
                self._first_non_empty(row, "name", "item_id", "part", "part_code", "partNo", "steel_material", "steelMaterial")
                or ""
            ).strip()

        def status_priority(row: dict[str, Any]) -> int:
            status = str(row.get("scheduling_status") or row.get("status") or "").strip().lower()
            priorities = {
                "pending": 0,
                "partial": 1,
                "sendback": 2,
                "delayed": 3,
                "scheduled": 4,
                "running": 5,
                "paused": 6,
                "completed": 7,
                "canceled": 8,
            }
            return priorities.get(status, 99)

        def unscheduled_count(row: dict[str, Any]) -> float:
            try:
                return float(row.get("unscheduled_count") or 0)
            except (TypeError, ValueError):
                return 0.0

        ordered = sorted(parts, key=lambda row: (-unscheduled_count(row), status_priority(row), part_name(row)))
        return part_name(ordered[0]) if ordered else ""

    def _scheduling_missing_action_scope(self, action: str, values: dict[str, Any]) -> list[str]:
        def has_any(*keys: str) -> bool:
            for key in keys:
                value = values.get(key)
                if isinstance(value, list) and value:
                    return True
                if isinstance(value, dict) and value:
                    return True
                if value not in (None, ""):
                    return True
            return False

        missing: list[str] = []
        if action == "formal_schedule_batch":
            if not has_any("orders", "parts", "items", "selectedItems", "selected_parts"):
                missing.append("orders/parts/items")
            if not has_any("action", "operation", "scheduleAction"):
                missing.append("action")
            return missing
        if action == "create_exception":
            if not has_any("machine", "resource", "machineId", "device"):
                missing.append("machine")
            return missing
        if action == "schedule_urgent_order":
            if not has_any("order", "orderNo", "workOrderNo"):
                missing.append("order")
            return missing
        if action == "move_gantt_item":
            if not has_any("ganttItemId", "gantt_item_id", "taskId", "task_id", "operationId", "operation_id"):
                missing.append("ganttItemId/taskId/operationId")
            if not has_any("targetStart", "target_start", "start", "startTime", "start_time"):
                missing.append("targetStart")
            return missing
        order_scope_keys = ("order", "orderNo", "workOrderNo")
        if action == "apply_route_adjustment":
            order_scope_keys = (
                "work_id",
                "workId",
                "order",
                "orderNo",
                "workOrderNo",
                "gongdan_id",
                "mo_ref",
            )
        if not has_any(*order_scope_keys):
            missing.append("order")
        if not has_any("part", "item", "item_id"):
            missing.append("part")
        if action == "outsource_operation":
            if not has_any("operation", "operationId", "operation_id", "taskId"):
                missing.append("operation")
            if not has_any("supplier", "supplierId", "supplier_id", "processorId", "processor_id"):
                missing.append("supplier")
        elif action == "apply_route_adjustment":
            if not has_any("operation", "operationId", "operation_id", "process", "taskId", "task_id"):
                missing.append("operation")
            if not has_any("targetResource", "target_resource", "resource", "machine", "machine_id"):
                missing.append("targetResource")
        elif not has_any("action", "operation", "scheduleAction"):
            missing.append("action")
        return missing

    def _ensure_scheduling_idempotency_key(
        self,
        action: str,
        values: dict[str, Any],
        snapshot: SessionSnapshot,
    ) -> str:
        existing = str(values.get("idempotencyKey") or values.get("idempotency_key") or "").strip()
        if existing:
            return existing
        scope = {
            key: value
            for key, value in values.items()
            if key
            in {
                "order",
                "orderNo",
                "part",
                "item",
                "orders",
                "parts",
                "action",
                "operation",
                "operationId",
                "supplier",
                "supplierId",
                "machine",
                "resource",
                "reason",
                "preplanSessionId",
                "reference",
                "referenceId",
                "targetResource",
                "target_resource",
                "resource",
                "machine",
                "ganttItemId",
                "gantt_item_id",
                "taskId",
                "task_id",
                "targetStart",
                "target_start",
                "start",
                "startTime",
                "start_time",
            }
        }
        return f"scheduling:{action}:{snapshot.id}:{self._stable_hash(scope)}"

    def _scheduling_action_for_action_type(self, action_type: str) -> str:
        return {
            "scheduling.formal_schedule.confirm": "formal_schedule_part",
            "scheduling.batch_schedule.confirm": "formal_schedule_batch",
            "scheduling.outsource.confirm": "outsource_operation",
            "scheduling.urgent.schedule.confirm": "schedule_urgent_order",
            "scheduling.exception.create.confirm": "create_exception",
            "scheduling.route_adjustment.apply": "apply_route_adjustment",
            "scheduling.gantt.move.confirm": "move_gantt_item",
        }.get(action_type, "")

    def _scheduling_action_type_for_skill(self, action: str) -> str:
        return {
            "formal_schedule_part": "scheduling.formal_schedule.confirm",
            "formal_schedule_batch": "scheduling.batch_schedule.confirm",
            "outsource_operation": "scheduling.outsource.confirm",
            "schedule_urgent_order": "scheduling.urgent.schedule.confirm",
            "create_exception": "scheduling.exception.create.confirm",
            "apply_route_adjustment": "scheduling.route_adjustment.apply",
            "move_gantt_item": "scheduling.gantt.move.confirm",
        }.get(action, "scheduling.formal_schedule.confirm")

    def _scheduling_action_label(self, action: str) -> str:
        return {
            "formal_schedule_part": "正式排产",
            "formal_schedule_batch": "批量正式排产",
            "outsource_operation": "工序委外",
            "schedule_urgent_order": "紧急插单",
            "create_exception": "异常上报",
            "apply_route_adjustment": "工艺调整应用",
            "move_gantt_item": "甘特排程移动",
        }.get(action, action or "排产操作")

    def _scheduling_business_scope_text(self, values: dict[str, Any]) -> str:
        def first_text(*keys: str) -> str:
            for key in keys:
                value = values.get(key)
                if value not in (None, ""):
                    return str(value).strip()
            return ""

        scope_items: list[str] = []
        order = first_text("order", "orderNo", "workOrderNo", "work_order_no")
        part = first_text("part", "partNo", "part_no", "item", "item_id")
        operation = first_text("operation", "operationId", "operation_id")
        supplier = first_text("supplier", "supplierId", "supplier_id")
        machine = first_text("machine", "resource", "machineId", "device")
        reason = first_text("reason", "exceptionReason")
        target_resource = first_text("targetResource", "target_resource", "resource", "machine")
        gantt_item = first_text("ganttItemId", "gantt_item_id", "taskId", "task_id", "operationId", "operation_id")
        target_start = first_text("targetStart", "target_start", "start", "startTime", "start_time")
        if order:
            scope_items.append(f"工单 {order}")
        if part:
            scope_items.append(f"零件 {part}")
        if operation:
            scope_items.append(f"工序 {operation}")
        if supplier:
            scope_items.append(f"供应商 {supplier}")
        if machine:
            scope_items.append(f"设备 {machine}")
        if reason:
            scope_items.append(f"原因 {reason}")
        if target_resource:
            scope_items.append(f"目标资源 {target_resource}")
        if gantt_item:
            scope_items.append(f"排程项 {gantt_item}")
        if target_start:
            scope_items.append(f"目标开始 {target_start}")
        for key, label in (
            ("orders", "工单"),
            ("parts", "零件"),
            ("items", "项目"),
            ("selectedItems", "已选项目"),
            ("selected_parts", "已选零件"),
        ):
            value = values.get(key)
            if isinstance(value, list) and value:
                scope_items.append(f"{label} {len(value)} 条")
        if scope_items:
            return f"请核对：{' / '.join(scope_items)}。"
        return "请核对下方排产信息。"

    def _scheduling_confirmation_message(self, action: str, values: dict[str, Any]) -> str:
        return (
            f"请确认是否执行{self._scheduling_action_label(action)}。"
            f"{self._scheduling_business_scope_text(values)}"
            "确认前不会写入排产结果。"
        )

    def _scheduling_confirmation_interaction(
        self,
        action_type: str,
        action: str,
        values: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "id": f"{action_type}:{values.get('idempotencyKey') or self._stable_hash(values)}",
            "type": "approval",
            "title": f"确认{self._scheduling_action_label(action)}",
            "message": f"确认后会提交到排产系统；未确认前不会写入排产结果。{self._scheduling_business_scope_text(values)}",
            "actionType": action_type,
            "riskLevel": "high",
            "values": values,
            "submitLabel": f"确认{self._scheduling_action_label(action)}",
        }

    def _scheduling_request_summary(self, values: dict[str, Any]) -> dict[str, Any]:
        keep = {
            "order",
            "orderNo",
            "workOrderNo",
            "part",
            "item",
            "item_id",
            "action",
            "operation",
            "operationId",
            "supplier",
            "supplierId",
            "preplanSessionId",
            "reference",
            "referenceId",
            "idempotencyKey",
        }
        summary = {key: value for key, value in values.items() if key in keep and value not in (None, "")}
        for key in ("orders", "parts", "items", "selectedItems", "selected_parts"):
            value = values.get(key)
            if isinstance(value, list):
                summary[key] = {"count": len(value), "hash": self._stable_hash(value)}
        return summary

    def _scheduling_action_message(self, result: dict[str, Any]) -> str:
        action = str(result.get("action") or "")
        status = str(result.get("status") or "")
        if status == "ok":
            total = result.get("total") if isinstance(result.get("total"), int) else len(self._list_dicts(result.get("rows")))
            return (
                f"{self._scheduling_action_label(action)}已提交，排产系统返回 {total} 条结果。"
                "请查看下方结果卡片。"
            )
        reason = self._scheduling_action_error_reason(result)
        return (
            f"{self._scheduling_action_label(action)}未完成。"
            f"排产系统返回：{reason}"
        )

    def _scheduling_action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "id": f"scheduling-action-{result.get('action') or 'write'}",
                "title": self._scheduling_action_label(str(result.get("action") or "")),
                "description": f"处理状态：{result.get('status') or result.get('statusCode') or '-'}",
                "actionType": f"scheduling.action.{result.get('action') or 'write'}",
                "riskLevel": "high",
            }
        ]

    def _scheduling_action_result_widget(self, result: dict[str, Any]) -> dict[str, Any]:
        rows = self._list_dicts(result.get("rows"))
        raw = result.get("raw") if isinstance(result.get("raw"), dict) else {}
        if not rows:
            payload = raw.get("data") if isinstance(raw.get("data"), dict) else raw
            rows = [payload] if isinstance(payload, dict) and payload else []
        display_rows = [self._scheduling_action_result_row(row) for row in rows[:20]]
        columns = self._scheduling_action_result_columns(display_rows)
        status = str(result.get("status") or "")
        return {
            "id": f"scheduling-action-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
            "type": "scheduling.formal.result",
            "title": f"{self._scheduling_action_label(str(result.get('action') or ''))}结果",
            "subtitle": "排产系统已返回处理结果" if status == "ok" else "排产系统未完成，请查看失败原因",
            "badges": ["已提交" if status == "ok" else "未完成", "排产"],
            "stats": [
                {"label": "处理状态", "value": "成功" if status == "ok" else status or "-"},
                {"label": "结果条数", "value": len(rows)},
            ],
            "sections": [
                {
                    "title": "返回结果",
                    "columns": columns,
                    "rows": display_rows,
                    "total": len(rows),
                    "unit": "条",
                    "truncated": len(rows) > len(display_rows),
                    "emptyText": self._scheduling_action_error_reason(result) if status != "ok" else "排产系统未返回明细",
                }
            ],
        }

    def _scheduling_action_error_reason(self, result: dict[str, Any]) -> str:
        errors = self._list_dicts(result.get("errors"))
        if errors:
            reason = str(errors[0].get("error") or "").strip()
            if reason:
                return reason
        message = str(result.get("message") or "排产操作失败").strip()
        match = re.search(r"原因[:：]\s*(.+)$", message)
        if match:
            return match.group(1).strip()
        message = re.sub(r"接口[:：][^；。]+[；。]?", "", message).strip()
        message = re.sub(r"状态[:：][^；。]+[；。]?", "", message).strip()
        return message or "排产操作失败"

    def _scheduling_action_result_columns(self, rows: list[dict[str, Any]]) -> list[dict[str, str]]:
        if not rows:
            return [{"key": "message", "label": "消息"}]
        keys: list[str] = []
        for row in rows:
            for key in row:
                if key not in keys:
                    keys.append(key)
                if len(keys) >= 6:
                    break
            if len(keys) >= 6:
                break
        return [{"key": key, "label": self._scheduling_action_result_column_label(key)} for key in keys]

    def _scheduling_action_result_column_label(self, key: str) -> str:
        return {
            "order": "工单号",
            "orderNo": "工单号",
            "workOrderNo": "工单号",
            "success": "结果",
            "message": "返回信息",
            "created": "新增",
            "updated": "更新",
            "reused": "沿用",
            "action": "动作",
            "status": "状态",
            "part": "零件",
            "operation": "工序",
            "operation_key": "工序标识",
            "sequence": "序号",
            "reference": "任务单号",
            "resource": "设备",
            "startdate": "计划开始",
            "enddate": "计划结束",
        }.get(key, key)

    def _scheduling_action_result_row(self, row: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (dict, list)):
                result[key] = json.dumps(value, ensure_ascii=False, default=str)
            elif key == "success" and isinstance(value, bool):
                result[key] = "成功" if value else "失败"
            elif value in (None, ""):
                result[key] = "-"
            else:
                result[key] = value
            if len(result) >= 6:
                break
        return result or {"message": "-"}
    def _explicit_procurement_followup_action_route(self, content: str) -> SkillRoutingDecision:
        payload = self._extract_procurement_followup_payload(content)
        if not payload:
            return SkillRoutingDecision(source="explicit")
        return SkillRoutingDecision(
            skill_name="procurement_action.followup_status",
            payload=payload,
            source="explicit",
        )

    def _extract_procurement_followup_payload(self, content: str) -> dict[str, Any] | None:
        marker = "采购跟单payload："
        marker_index = content.find(marker)
        if marker_index < 0:
            return None
        payload_start = marker_index + len(marker)
        line = content[payload_start:].splitlines()[0].strip()
        if not line:
            return None
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            return None
        if not isinstance(parsed, dict):
            return None
        action = str(parsed.get("action") or "").strip()
        event_type = str(parsed.get("eventType") or parsed.get("event_type") or "").strip()
        if (
            action not in {"send_inquiry", "report_exception"}
            and event_type not in {"followup_inquiry_sent", "followup_exception"}
        ):
            return None
        has_action_target = any(
            str(parsed.get(key) or "").strip()
            for key in (
                "dispatchId",
                "dispatch_id",
                "taskId",
                "task_id",
                "orderSupplierId",
                "order_supplier_id",
            )
        )
        if not has_action_target:
            return None
        return parsed

    def _fallback_warehouse_skill_route(
        self,
        content: str,
        *,
        reason: str,
        snapshot: SessionSnapshot | None = None,
        context_only: bool = False,
    ) -> SkillRoutingDecision:
        if snapshot is not None:
            context_decision = self._warehouse_decision_from_context(
                snapshot,
                content,
                fallback_skill_name=None,
                fallback_payload={},
            )
            if context_decision.skill_name:
                context_decision.source = "context"
                context_decision.error = reason
                return context_decision
        if context_only:
            return SkillRoutingDecision(source="fallback", error=reason)
        warehouse_name = self._extract_warehouse_name(content)
        mold_no = self._extract_warehouse_mold_no(content)
        if not warehouse_name and mold_no and (
            self._warehouse_part_detail_requested(content)
            or self._warehouse_location_query_requested(content)
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=mold_no,
                payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
                source="fallback",
                error=reason,
            )
        if self._is_warehouse_list_question(content):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                payload={"intent": "list_warehouses", "warehouseName": "", "moldNo": ""},
                source="fallback",
                error=reason,
            )
        if not warehouse_name:
            return SkillRoutingDecision(source="fallback", error=reason)
        if self._is_bare_warehouse_name(content, warehouse_name):
            intent = "list_parts" if warehouse_name == "闲置库" else "list_molds"
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=warehouse_name,
                payload={"intent": intent, "warehouseName": warehouse_name, "moldNo": ""},
                source="fallback",
                error=reason,
            )
        if self._warehouse_generic_mold_list_requested(
            content,
            warehouse_name=warehouse_name,
            mold_no=mold_no,
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=warehouse_name,
                payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
                source="fallback",
                error=reason,
            )
        if warehouse_name == "闲置库" or self._warehouse_part_detail_requested(content) or mold_no:
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (warehouse_name, mold_no) if part),
                payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no},
                source="fallback",
                error=reason,
            )
        return SkillRoutingDecision(source="fallback", error=reason)

    def _warehouse_context(self, snapshot: SessionSnapshot | None) -> dict[str, Any]:
        if snapshot is None:
            return {}
        context = snapshot.state.get(WAREHOUSE_CONTEXT_STATE_KEY)
        return context if isinstance(context, dict) else {}

    def _warehouse_result_matches(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        rows = self._list_dicts(result.get("rows"))
        warehouses = result.get("warehouses") if isinstance(result.get("warehouses"), list) else []
        candidates: list[dict[str, Any]] = []
        for item in warehouses:
            if isinstance(item, dict):
                candidates.append(item)
            elif item not in (None, ""):
                candidates.append({"warehouseName": str(item), "total": None})
        if not candidates:
            candidates = rows

        normalized: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in candidates:
            warehouse_name = str(item.get("warehouseName") or item.get("warehouse_name") or "").strip()
            if not warehouse_name or warehouse_name in seen:
                continue
            seen.add(warehouse_name)
            normalized.append(
                {
                    "warehouseName": warehouse_name,
                    "total": item.get("total") if isinstance(item.get("total"), int) else item.get("count"),
                }
            )
        return normalized

    async def _patch_warehouse_query_context(
        self,
        snapshot: SessionSnapshot,
        result: dict[str, Any],
    ) -> SessionSnapshot:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return snapshot
        intent = str(result.get("intent") or "")
        if intent not in {"find_mold_warehouses", "list_molds", "list_parts", "list_warehouses"}:
            return snapshot

        previous = self._warehouse_context(snapshot)
        warehouse_name = str(result.get("warehouseName") or previous.get("lastWarehouseName") or "").strip()
        mold_no = str(result.get("moldNo") or previous.get("lastMoldNo") or "").strip()
        matches = self._warehouse_result_matches(result)
        next_context: dict[str, Any] = {
            **previous,
            "lastIntent": intent,
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        if warehouse_name:
            next_context["lastWarehouseName"] = warehouse_name
        if mold_no:
            next_context["lastMoldNo"] = mold_no
        if intent == "find_mold_warehouses":
            next_context["matchedWarehouses"] = matches
            if matches and mold_no:
                next_context["pendingSelection"] = {
                    "type": "warehouse_for_mold",
                    "moldNo": mold_no,
                }
            else:
                next_context.pop("pendingSelection", None)
        elif intent == "list_parts":
            next_context.pop("pendingSelection", None)
            if warehouse_name:
                next_context["matchedWarehouses"] = [
                    {"warehouseName": warehouse_name, "total": result.get("total") or 0}
                ]
        elif intent == "list_molds":
            next_context.pop("pendingSelection", None)

        patched_snapshot = await self.session_state.patch_state(
            str(snapshot.id),
            {WAREHOUSE_CONTEXT_STATE_KEY: next_context},
        )
        if isinstance(patched_snapshot, SessionSnapshot):
            return patched_snapshot
        return SessionSnapshot(
            id=snapshot.id,
            user_id=snapshot.user_id,
            title=snapshot.title,
            state={**snapshot.state, WAREHOUSE_CONTEXT_STATE_KEY: next_context},
        )

    def _warehouse_decision_from_context(
        self,
        snapshot: SessionSnapshot,
        content: str,
        *,
        fallback_skill_name: str | None,
        fallback_payload: dict[str, Any],
    ) -> SkillRoutingDecision:
        context = self._warehouse_context(snapshot)
        warehouse_name = self._normalize_warehouse_name(
            fallback_payload.get("warehouseName") or fallback_payload.get("warehouse_name")
        ) or self._extract_warehouse_name(content)
        mold_no = str(fallback_payload.get("moldNo") or fallback_payload.get("mold_no") or "").strip()
        mold_no = mold_no or self._extract_warehouse_mold_no(content)
        pending = context.get("pendingSelection") if isinstance(context.get("pendingSelection"), dict) else {}
        context_mold_no = str(pending.get("moldNo") or context.get("lastMoldNo") or "").strip()
        context_warehouse = str(context.get("lastWarehouseName") or "").strip()
        selected_warehouse = self._warehouse_from_context_selection(content, context)
        location_query_requested = self._warehouse_location_query_requested(content)

        if warehouse_name and (
            self._warehouse_generic_mold_list_requested(
                content,
                warehouse_name=warehouse_name,
                mold_no=mold_no,
            )
            or (
                str(fallback_payload.get("intent") or "") == "list_parts"
                and not mold_no
                and warehouse_name != "闲置库"
                and not self._warehouse_strict_part_detail_requested(content)
            )
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=warehouse_name,
                payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
                source="context",
            )
        if pending.get("type") == "warehouse_for_mold" and context_mold_no:
            warehouse_name = selected_warehouse or warehouse_name
            if warehouse_name:
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=" ".join(part for part in (warehouse_name, context_mold_no) if part),
                    payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": context_mold_no},
                    source="context",
                )
            if self._looks_like_warehouse_selection_attempt(content, context):
                return SkillRoutingDecision(
                    skill_name="warehouse_selection_invalid",
                    payload={"moldNo": context_mold_no},
                    source="context",
                )
        if not mold_no and self._mentions_previous_mold(content) and context_mold_no:
            mold_no = context_mold_no
            if (
                not warehouse_name
                and context_warehouse
                and self._warehouse_part_detail_requested(content)
                and not location_query_requested
            ):
                warehouse_name = context_warehouse
        if not warehouse_name and self._mentions_previous_warehouse(content) and context_warehouse:
            warehouse_name = context_warehouse
            if self._warehouse_mold_list_requested(content):
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=warehouse_name,
                    payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
                    source="context",
                )
        if (
            not warehouse_name
            and mold_no
            and context_warehouse
            and not pending
            and str(context.get("lastIntent") or "") == "list_molds"
            and self._is_bare_warehouse_mold_no(content, mold_no)
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (context_warehouse, mold_no) if part),
                payload={"intent": "list_parts", "warehouseName": context_warehouse, "moldNo": mold_no},
                source="context",
            )
        if warehouse_name and mold_no and (
            str(fallback_payload.get("intent") or "") == "list_parts"
            or self._warehouse_part_detail_requested(content)
            or self._mentions_previous_mold(content)
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (warehouse_name, mold_no) if part),
                payload={"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no},
                source="context",
            )
        if mold_no and not warehouse_name and (
            str(fallback_payload.get("intent") or "") == "find_mold_warehouses"
            or location_query_requested
            or self._warehouse_part_detail_requested(content)
        ):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=mold_no,
                payload={"intent": "find_mold_warehouses", "warehouseName": "", "moldNo": mold_no},
                source="context",
            )
        return SkillRoutingDecision(
            skill_name=fallback_skill_name,
            payload={**fallback_payload, "warehouseName": warehouse_name, "moldNo": mold_no},
            source="context" if fallback_skill_name else "none",
        )

    def _warehouse_from_context_selection(self, content: str, context: dict[str, Any]) -> str:
        explicit = self._extract_warehouse_name(content)
        if explicit:
            return explicit
        matches = self._list_dicts(context.get("matchedWarehouses"))
        if not matches:
            return ""
        index = self._warehouse_selection_index(content)
        if index is not None and 0 <= index < len(matches):
            return self._normalize_warehouse_name(matches[index].get("warehouseName")) or str(
                matches[index].get("warehouseName") or ""
            ).strip()
        if any(keyword in content for keyword in ("这个", "这个仓库", "就查这个", "查这个")) and len(matches) == 1:
            return str(matches[0].get("warehouseName") or "").strip()
        return ""

    def _warehouse_selection_index(self, content: str) -> int | None:
        normalized = content.strip()
        digit_match = re.search(
            r"(?<![A-Za-z0-9_.-])(?:第\s*)?([1-9]\d*)\s*(?:个|项|条)?(?![A-Za-z0-9_.-])",
            normalized,
        )
        if digit_match:
            return int(digit_match.group(1)) - 1
        ordinal_map = {
            "第一个": 0,
            "第一": 0,
            "一个": 0,
            "第二个": 1,
            "第二": 1,
            "二": 1,
            "第三个": 2,
            "第三": 2,
            "三": 2,
            "第四个": 3,
            "第四": 3,
            "四": 3,
            "第五个": 4,
            "第五": 4,
            "五": 4,
        }
        for keyword, index in ordinal_map.items():
            if keyword in normalized:
                return index
        return None

    def _looks_like_warehouse_selection_attempt(
        self,
        content: str,
        context: dict[str, Any],
    ) -> bool:
        pending = context.get("pendingSelection") if isinstance(context.get("pendingSelection"), dict) else {}
        if pending.get("type") != "warehouse_for_mold":
            return False
        normalized = content.strip()
        if not normalized:
            return False
        if self._warehouse_selection_index(normalized) is not None:
            return True
        if any(keyword in normalized for keyword in ("仓库", "库", "第", "选", "查这个", "就这个")):
            return True
        return bool(re.fullmatch(r"[1-9]\d*", normalized))

    def _fallback_has_scheduling_query_intent(self, content: str) -> bool:
        if self._fallback_has_procurement_query_intent(content):
            return False
        normalized = content.lower()
        if any(keyword.lower() in normalized for keyword in SCHEDULING_QUERY_KEYWORDS):
            return True
        if SCHEDULING_ORDER_CODE_RE.search(content) or SCHEDULING_FULL_PART_CODE_RE.search(content):
            return True
        if any(keyword in normalized for keyword in ("零件", "物料", "钢料", "工单", "清单")):
            return True
        return False

    def _looks_like_scheduling_preplan_request(self, content: str) -> bool:
        if any(keyword in content for keyword in ("正式排产", "批量排产", "重排", "退回", "取消排产")):
            return False
        if any(keyword in content for keyword in ("待排产", "已排产", "排产工单", "排产列表", "查询排产", "查看排产", "排产状态")):
            return False
        if any(keyword in content for keyword in ("进行排产", "开始排产", "安排排产", "做排产", "排一下", "排产一下")):
            return True
        return bool(
            SCHEDULING_ORDER_CODE_RE.search(content)
            and "排产" in content
            and any(keyword in content for keyword in ("给", "帮", "这个工单", "该工单", "此工单", "这个订单", "该订单"))
        )

    def _infer_scheduling_query_intent(self, content: str) -> str:
        normalized = content.lower()
        if any(keyword in content for keyword in ("风险", "延期", "负载最高", "运营情况", "优先处理")):
            return "risk_summary"
        if any(keyword in content for keyword in ("插单影响", "评估插单", "插单后", "紧急插单影响")):
            return "urgent_impact"
        if any(keyword in content for keyword in ("生产异常", "异常列表", "异常详情", "当前有哪些异常")):
            return "exception_list"
        if any(keyword in content for keyword in ("项目进度", "模具进度", "卡在哪里", "没加工完", "进度怎么样")):
            return "project_progress"
        if any(keyword in content for keyword in ("现在在加工", "当前任务", "设备状态", "空闲", "故障", "停机")):
            return "machine_status"
        if any(keyword in content for keyword in ("工艺调整预览", "预览工艺调整", "工艺调整", "路线调整预览", "路线调整")):
            return "route_adjustment_preview"
        if "route adjustment" in normalized:
            return "route_adjustment_preview"
        if any(keyword in content for keyword in ("候选供应商", "可选供应商", "委外供应商", "供应商候选")):
            return "outsource_suppliers"
        if any(keyword in content for keyword in ("委外建议", "建议委外", "哪些工序建议委外", "委外判断")):
            return "outsource_suggestions"
        if any(keyword in content for keyword in ("预排产结果", "预排产会话", "刚才预排产", "预排结果", "预案结果", "查看预案")):
            return "preplan_result"
        if "preplan result" in normalized:
            return "preplan_result"
        if any(keyword in content for keyword in ("预排产", "预排", "排产方案", "预案", "试排")) or "preplan" in normalized:
            return "preplan_preview"
        if self._looks_like_scheduling_preplan_request(content):
            return "preplan_preview"
        if any(keyword in content for keyword in ("机台", "设备", "资源", "甘特", "排程")) or "machine" in normalized:
            return "machine_schedule"
        if any(keyword in content for keyword in ("工序", "工时", "工艺")):
            return "part_operations"
        if any(keyword in content for keyword in ("零件", "钢料", "物料", "清单")):
            return "order_parts"
        return "list_orders"

    def _parse_tool_arguments(self, arguments: Any) -> dict[str, Any]:
        if isinstance(arguments, dict):
            return arguments
        if isinstance(arguments, str) and arguments.strip():
            try:
                parsed = json.loads(arguments)
            except json.JSONDecodeError:
                return {}
            return parsed if isinstance(parsed, dict) else {}
        return {}

    def _fallback_has_procurement_query_intent(self, content: str) -> bool:
        if SCHEDULING_ORDER_CODE_RE.search(content):
            return False
        normalized = content.lower()
        has_action = any(
            keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS
        )
        has_object = any(
            keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_OBJECT_KEYWORDS
        )
        has_order_like_code = bool(PROCUREMENT_CODE_RE.search(normalized))
        return has_action and (has_object or has_order_like_code)

    def _fallback_has_outsource_query_intent(self, content: str) -> bool:
        normalized = content.lower()
        has_action = any(
            keyword.lower() in normalized for keyword in OUTSOURCE_QUERY_ACTION_KEYWORDS
        )
        has_object = any(
            keyword.lower() in normalized for keyword in OUTSOURCE_QUERY_OBJECT_KEYWORDS
        )
        return has_action and has_object

    def _is_warehouse_list_question(self, content: str) -> bool:
        normalized = content.strip().lower()
        return any(keyword in normalized for keyword in WAREHOUSE_LIST_KEYWORDS)

    def _extract_warehouse_name(self, content: str) -> str:
        for name in sorted(WAREHOUSE_NAMES, key=len, reverse=True):
            if name in content:
                return name
        for alias, name in WAREHOUSE_ALIASES.items():
            if alias in content:
                return name
        return ""

    def _normalize_warehouse_name(self, value: Any) -> str:
        text = str(value or "").strip()
        if text in WAREHOUSE_NAMES:
            return text
        return WAREHOUSE_ALIASES.get(text, "")

    def _extract_warehouse_mold_no(self, content: str) -> str:
        match = WAREHOUSE_MOLD_CODE_RE.search(content)
        return match.group(0) if match else ""

    def _is_bare_warehouse_mold_no(self, content: str, mold_no: str) -> bool:
        normalized = content.strip().strip("。.!！?？")
        return bool(mold_no) and normalized.upper() == mold_no.upper()

    def _is_bare_warehouse_name(self, content: str, warehouse_name: str) -> bool:
        normalized = content.strip().strip("。.!！?？")
        return bool(warehouse_name) and normalized == warehouse_name

    def _warehouse_mold_list_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_MOLD_LIST_KEYWORDS)

    def _warehouse_generic_mold_list_requested(self, content: str, *, warehouse_name: str, mold_no: str = "") -> bool:
        if not warehouse_name or warehouse_name == "闲置库" or mold_no:
            return False
        if self._warehouse_mold_list_requested(content):
            return True
        if self._warehouse_strict_part_detail_requested(content):
            return False
        return any(keyword in content for keyword in WAREHOUSE_GENERIC_MOLD_LIST_KEYWORDS)

    def _warehouse_strict_part_detail_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_STRICT_PART_DETAIL_KEYWORDS)

    def _warehouse_part_detail_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_PART_DETAIL_KEYWORDS)

    def _extract_warehouse_item_code(self, content: str) -> str:
        mold_no = self._extract_warehouse_mold_no(content).upper()
        candidates: list[str] = []
        for match in WAREHOUSE_ITEM_CODE_RE.finditer(content):
            candidate = match.group(0).strip().strip("，,。；;：:()（）[]【】").upper()
            if not candidate or candidate == mold_no:
                continue
            if candidate in WAREHOUSE_ITEM_CODE_EXCLUSIONS or candidate.startswith(("PO", "PR", "WO")):
                continue
            if WAREHOUSE_MOLD_CODE_RE.fullmatch(candidate):
                continue
            if candidate not in candidates:
                candidates.append(candidate)
        return candidates[0] if len(candidates) == 1 else ""

    def _warehouse_location_query_requested(self, content: str) -> bool:
        return any(
            keyword in content
            for keyword in ("哪个仓库", "哪些仓库", "在哪个库", "在哪些库", "在哪个仓库", "在哪些仓库", "在哪里")
        )

    def _mentions_previous_mold(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_CONTEXT_MOLD_REFERENCES)

    def _mentions_previous_warehouse(self, content: str) -> bool:
        return any(keyword in content for keyword in ("这个仓库", "该仓库", "刚才那个仓库", "上一个仓库"))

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
        code_candidates = PROCUREMENT_CODE_RE.findall(content)
        if code_candidates:
            return code_candidates[0]

        query = content.strip()
        for keyword in PROCUREMENT_QUERY_STOPWORDS:
            query = query.replace(keyword, " ")
        query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
        query = " ".join(query.split())
        return query[:80]

    def _extract_outsource_query(self, content: str) -> str:
        query = content.strip()
        for keyword in OUTSOURCE_QUERY_STOPWORDS:
            query = query.replace(keyword, " ")
        query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
        query = " ".join(query.split())
        return query[:80]

    def _is_procurement_attachment(self, attachment: AttachmentRef) -> bool:
        candidates = [
            attachment.original_filename,
            attachment.relative_path,
        ]
        return any(
            Path(candidate).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
            for candidate in candidates
            if candidate
        )

    def _resolve_procurement_attachment(
        self,
        snapshot: SessionSnapshot,
        attachments: list[AttachmentRef],
    ) -> tuple[AttachmentRef, Path]:
        for attachment in attachments:
            resolved = self._resolve_attachment_path(snapshot, attachment)
            if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
                return attachment, resolved

        latest_file = snapshot.state.get("latest_file")
        if isinstance(latest_file, dict):
            fallback = AttachmentRef(
                file_id=str(latest_file.get("file_id")) if latest_file.get("file_id") else None,
                relative_path=str(
                    latest_file.get("effective_relative_path")
                    or latest_file.get("relative_path")
                    or ""
                ),
                original_filename=str(latest_file.get("original_filename") or ""),
            )
            resolved = self._resolve_attachment_path(snapshot, fallback)
            if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
                return fallback, resolved

        raise ValueError("已识别为采购流程，但没有找到可用于采购解析的 Excel/CSV 附件。")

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
        orders = [
            {
                "orderId": order.get("orderId") or order.get("id"),
                "orderNo": order.get("orderNo") or order.get("purchaseOrderNo"),
                "supplierId": order.get("supplierId") or order.get("partnerId"),
                "supplierName": order.get("supplierName") or order.get("partnerName"),
            }
            for order in self._list_dicts(result.get("orders"))
        ]
        latest_order = orders[0] if orders else None
        return {
            "workflow": "procurement",
            "requestId": result.get("request_id"),
            "requestNo": result.get("request_no"),
            "orders": orders,
            "latestOrder": latest_order,
            "decisionGroupCount": len(self._list_dicts(result.get("decision_groups"))),
            "completed_at": datetime.now(UTC).isoformat(),
        }

    def _procurement_success_message(self, result: dict[str, Any]) -> str:
        request_no = result.get("requestNo") or "未返回"
        orders = self._list_dicts(result.get("orders"))
        order_numbers = [
            str(order.get("orderNo"))
            for order in orders
            if order.get("orderNo")
        ]
        order_text = "、".join(order_numbers) if order_numbers else "未返回"
        return f"下单成功。采购申请号：{request_no}；采购订单号：{order_text}。"

    def _procurement_failure_message(self, exc: Exception) -> str:
        error = str(exc)
        if "langgraph is required" in error or "No module named 'langgraph'" in error:
            return (
                "已识别为采购流程，但执行失败：运行环境未安装 langgraph。"
                "请安装依赖并重启后端。"
            )
        if "404" in error or "Not Found" in error:
            return (
                "已识别为采购流程，但采购接口不存在或地址配置错误。"
                "请确认 PROCUREMENT_BASE_URL 指向真实采购系统后端，而不是当前聊天主系统；"
                "该后端必须提供 /design/upload/parse、/purchase/*、/material/* 接口。"
            )
        if "401" in error or "403" in error:
            return (
                "已识别为采购流程，但采购系统鉴权失败。"
                "请确认当前登录 token 能被采购系统识别，或改为配置采购系统专用 token。"
            )
        return f"已识别为采购流程，但执行失败：{error}"

    def _local_purchase_order_message(self, result: dict[str, Any]) -> str:
        order = result.get("order")
        order = order if isinstance(order, dict) else {}
        assignments = self._list_dicts(result.get("assignments"))
        supplier_names = [
            str(item.get("supplierName"))
            for item in assignments[:5]
            if item.get("supplierName")
        ]
        payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        has_price = payload.get("hasPrice") is True
        mode = "接单确认" if has_price else "询价+接单确认"
        return (
            f"采购单 {order.get('orderNo') or '未返回单号'} 已发布给 "
            f"{len(assignments)} 家供应商，模式：{mode}。"
            f"供应商：{'、'.join(supplier_names) if supplier_names else '未返回'}。"
        )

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
        supplier = payload.get("currentSupplier")
        supplier = supplier if isinstance(supplier, dict) else {}
        requires_price = payload.get("requiresPrice") is not False
        suggested_price = payload.get("suggestedPrice")
        final_price = payload.get("finalConfirmedPrice") or suggested_price
        question = (
            "询价单已包含价格，请核对订单交期后确认是否接单。"
            if not requires_price
            else "请补充报价并确认是否接单，交期按订单要求执行。"
        )
        delivery_date = (
            self._first_non_empty(payload, "deliveryDate", "delivery_date", "deliveryDueAt", "expectedDate")
            or self._first_non_empty(supplier, "deliveryDate", "delivery_date", "expectedDate")
        )
        return {
            "inquiryId": inquiry_id,
            "requestId": payload.get("requestId"),
            "requestNo": payload.get("requestNo"),
            "groupId": payload.get("groupId"),
            "groupName": payload.get("groupName"),
            "supplierId": supplier.get("supplierId"),
            "supplierName": supplier.get("supplierName"),
            "details": self._list_dicts(payload.get("groupDetails")),
            "replyApi": SUPPLIER_INQUIRY_REPLY_PATH.format(inquiry_id=inquiry_id),
            "question": question,
            "requiresPrice": requires_price,
            "inquiryMode": payload.get("inquiryMode")
            or ("quote_required" if requires_price else "acceptance_only"),
            "suggestedPrice": suggested_price,
            "finalConfirmedPrice": final_price,
            "deliveryDate": delivery_date,
            "priceDetection": payload.get("priceDetection"),
            "message": payload.get("message"),
        }

    async def _send_supplier_inquiry(
        self,
        *,
        inquiry_id: str,
        payload: dict[str, Any],
    ) -> str | None:
        settings = get_settings()
        url = settings.procurement_supplier_inquiry_webhook_url.strip()
        if not url:
            return None
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
        except Exception as exc:
            return str(exc)
        return None

    def _supplier_reply_message(self, response: dict[str, Any]) -> str:
        supplier_name = response.get("supplierName") or response.get("supplierId") or "当前供应商"
        if response.get("accepted") is True:
            delivery = response.get("deliveryDate")
            return f"{supplier_name} 已接单，订单交期：{delivery or '未返回'}。"
        return f"{supplier_name} 拒绝接单，系统将询问下一家供应商。"

    def _scheduling_query_context_patch(self, result: dict[str, Any]) -> dict[str, Any]:
        if str(result.get("status") or "") not in {"ok", "partial"}:
            return {}
        intent = str(result.get("intent") or "")
        if intent in {"preplan_preview", "preplan_result"}:
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            session = result.get("session") if isinstance(result.get("session"), dict) else {}
            rows = self._list_dicts(result.get("rows"))
            if not rows:
                rows = self._list_dicts(result.get("tasks"))
            outsource_suggestions = self._list_dicts(result.get("outsourceSuggestions"))
            machine_assignments = self._list_dicts(result.get("machineAssignments"))
            session_id = (
                result.get("preplanSessionId")
                or result.get("sessionId")
                or self._first_non_empty(session, "session_id", "sessionId", "session_code", "id")
            )
            summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
            if not summary and isinstance(result.get("riskSummary"), dict):
                summary = result.get("riskSummary") or {}
            first_resource = (
                self._first_non_empty(rows[0], "resource", "machine", "resource_id", "workcenter")
                if rows
                else None
            )
            if not first_resource and outsource_suggestions:
                first_resource = self._first_non_empty(
                    outsource_suggestions[0],
                    "resource",
                    "machine",
                    "resource_id",
                    "workcenter",
                )
            if not first_resource and machine_assignments:
                first_resource = self._first_non_empty(
                    machine_assignments[0],
                    "resource",
                    "machine",
                    "resource_id",
                    "workcenter",
                )
            return {
                "scheduling_context": {
                    **self._scheduling_context_from_result_filters(filters),
                    "lastIntent": intent,
                    "lastMachine": filters.get("machine") or filters.get("resource") or first_resource,
                    "updatedAt": datetime.now(UTC).isoformat(),
                },
                "scheduling_preplan": {
                    "sessionId": session_id,
                    "order": filters.get("order")
                    or self._first_non_empty(session, "order", "order_name", "gongdan_id"),
                    "part": filters.get("part")
                    or self._first_non_empty(session, "part", "item", "item_id", "part_code"),
                    "mold": filters.get("mold")
                    or self._first_non_empty(session, "mold", "mold_code"),
                    "resource": filters.get("machine") or filters.get("resource") or first_resource,
                    "summary": summary,
                    "tasks": rows[:50],
                    "outsourceSuggestions": outsource_suggestions[:50],
                    "machineAssignments": machine_assignments[:50],
                    "updatedAt": datetime.now(UTC).isoformat(),
                },
            }
        rows = self._list_dicts(result.get("rows"))
        if not rows:
            return {}
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        first = rows[0]
        return {
            "scheduling_context": {
                "lastIntent": result.get("intent"),
                "lastOrder": filters.get("order") or self._first_non_empty(first, "name", "gongdan_id", "order"),
                "lastPart": filters.get("part") or self._first_non_empty(first, "item_id", "name", "part_code"),
                "lastMold": filters.get("mold") or self._first_non_empty(first, "mold_code", "mold"),
                "lastMachine": filters.get("machine") or self._first_non_empty(first, "resource", "machine"),
                "pendingIntent": "",
                "updatedAt": datetime.now(UTC).isoformat(),
            }
        }

    def _scheduling_action_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        status = str(result.get("status") or "")
        if status != "ok":
            return str(result.get("message") or "排产写操作失败，未确认写入成功。")
        action = str(result.get("action") or "")
        result_payload = result.get("result") if isinstance(result.get("result"), dict) else {}
        operation_count = (
            result_payload.get("scheduled_operations")
            or result_payload.get("scheduledOperations")
            or result_payload.get("operation_count")
            or result_payload.get("operationCount")
        )
        suffix = "，已在下方卡片展示。" if structured else "。"
        if action == "formal_schedule_part":
            order = result_payload.get("order") or result.get("request", {}).get("order")
            part = result_payload.get("part") or result.get("request", {}).get("part")
            count_text = f"，生成 {operation_count} 道工序安排" if operation_count not in (None, "") else ""
            return f"已正式排产 {order or '-'} / {part or '-'}{count_text}{suffix}"
        if action == "formal_schedule_batch":
            scheduled_count = (
                result_payload.get("scheduled_count")
                or result_payload.get("scheduledCount")
                or result_payload.get("success_count")
                or result_payload.get("successCount")
            )
            if scheduled_count in (None, ""):
                rows = self._list_dicts(result.get("rows"))
                total = result.get("total")
                scheduled_count = total if isinstance(total, int) else len(rows) or None
            count_text = f"，成功 {scheduled_count} 项" if scheduled_count not in (None, "") else ""
            return f"批量正式排产已提交{count_text}{suffix}"
        if action == "outsource_operation":
            operation = result_payload.get("operation") or result.get("request", {}).get("operation")
            supplier = result_payload.get("supplier") or result.get("request", {}).get("supplier")
            return f"已提交工序委外：{operation or '-'} -> {supplier or '-'}{suffix}"
        if action == "apply_route_adjustment":
            operation = result_payload.get("operation") or result.get("request", {}).get("operation")
            target = result_payload.get("targetResource") or result.get("request", {}).get("targetResource")
            return f"已应用工艺调整：{operation or '-'} -> {target or '-'}{suffix}"
        if action == "move_gantt_item":
            item_id = result_payload.get("ganttItemId") or result.get("request", {}).get("ganttItemId")
            target_start = result_payload.get("targetStart") or result.get("request", {}).get("targetStart")
            return f"已提交甘特移动：{item_id or '-'} -> {target_start or '-'}{suffix}"
        return f"排产写操作已提交{suffix}"

    def _scheduling_action_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        if str(result.get("status") or "") != "ok":
            return []
        action = str(result.get("action") or "")
        result_payload = result.get("result") if isinstance(result.get("result"), dict) else {}
        if action == "formal_schedule_batch":
            result_rows = self._list_dicts(result.get("rows"))
            result_total = result.get("total")
            scheduled_count = (
                result_payload.get("scheduled_count")
                or result_payload.get("scheduledCount")
                or result_payload.get("success_count")
                or result_payload.get("successCount")
            )
            if scheduled_count in (None, ""):
                scheduled_count = result_total if isinstance(result_total, int) else len(result_rows)
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            orders_value = request_payload.get("orders")
            parts_value = request_payload.get("parts")
            orders = orders_value if isinstance(orders_value, list) else []
            parts = parts_value if isinstance(parts_value, list) else []
            order_count = (
                len(orders)
                if orders
                else int(orders_value.get("count", 0))
                if isinstance(orders_value, dict) and isinstance(orders_value.get("count"), int)
                else len([row for row in result_rows if self._first_non_empty(row, "order", "orderNo", "workOrderNo")])
            )
            part_count = (
                len(parts)
                if parts
                else int(parts_value.get("count", 0))
                if isinstance(parts_value, dict) and isinstance(parts_value.get("count"), int)
                else len([row for row in result_rows if self._first_non_empty(row, "part", "partNo", "item", "item_id")])
            )
            if result_rows:
                rows = [
                    {
                        "target": str(
                            self._first_non_empty(
                                row,
                                "target",
                                "order",
                                "orderNo",
                                "workOrderNo",
                                "part",
                                "partNo",
                                "item",
                                "item_id",
                            )
                            or "-"
                        ),
                        "type": str(row.get("type") or ("工单" if self._first_non_empty(row, "order", "orderNo", "workOrderNo") else "零件")),
                        **({"status": str(row.get("status"))} if row.get("status") not in (None, "") else {}),
                    }
                    for row in result_rows[:20]
                ]
            else:
                rows = [
                    {"target": str(item), "type": "工单"}
                    for item in orders[:20]
                ] + [
                    {"target": str(item), "type": "零件"}
                    for item in parts[:20]
                ]
            return [
                {
                    "id": f"scheduling-batch-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.formal.result",
                    "title": "批量正式排产结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["批量排产", "已确认"],
                    "stats": [
                        {"label": "成功项", "value": scheduled_count},
                        {"label": "工单数", "value": order_count},
                        {"label": "零件数", "value": part_count},
                    ],
                    "sections": [
                        {
                            "title": "批量范围",
                            "columns": [
                                {"key": "type", "label": "类型"},
                                {"key": "target", "label": "对象"},
                            ],
                            "rows": rows,
                            "total": len(rows),
                            "unit": "项",
                            "truncated": max(len(result_rows), len(orders) + len(parts)) > len(rows),
                            "emptyText": "排产系统未返回批量范围明细",
                        }
                    ],
                }
            ]
        if action == "outsource_operation":
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            return [
                {
                    "id": f"scheduling-outsource-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.outsource.result",
                    "title": "委外写入结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["委外", "已确认"],
                    "stats": [
                        {"label": "工单", "value": result_payload.get("order") or request_payload.get("order") or "-"},
                        {"label": "零件", "value": result_payload.get("part") or request_payload.get("part") or "-"},
                        {"label": "供应商", "value": result_payload.get("supplier") or request_payload.get("supplier") or "-"},
                    ],
                    "sections": [
                        {
                            "title": "委外范围",
                            "columns": [
                                {"key": "operation", "label": "工序"},
                                {"key": "supplier", "label": "供应商"},
                                {"key": "reason", "label": "原因"},
                            ],
                            "rows": [
                                {
                                    "operation": result_payload.get("operation") or request_payload.get("operation") or "-",
                                    "supplier": result_payload.get("supplier") or request_payload.get("supplier") or "-",
                                    "reason": result_payload.get("reason") or request_payload.get("reason") or "-",
                                }
                            ],
                            "total": 1,
                            "unit": "项",
                            "truncated": False,
                            "emptyText": "排产系统未返回委外范围明细",
                        }
                    ],
                }
            ]
        if action == "schedule_urgent_order":
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            rows = self._list_dicts(result_payload.get("rows") or result.get("rows"))
            if not rows:
                rows = [request_payload]
            return [
                {
                    "id": f"scheduling-urgent-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.urgent.result",
                    "title": "紧急插单结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["紧急插单", "已确认"],
                    "stats": [
                        {"label": "工单", "value": result_payload.get("order") or request_payload.get("order") or "-"},
                        {"label": "结果条数", "value": len(rows)},
                    ],
                    "sections": [
                        {
                            "title": "插单范围",
                            "columns": [
                                {"key": "order", "label": "工单"},
                                {"key": "status", "label": "状态"},
                                {"key": "message", "label": "结果"},
                            ],
                            "rows": [
                                {
                                    "order": self._first_non_empty(row, "order", "orderNo", "workOrderNo") or "-",
                                    "status": self._translate_status(self._first_non_empty(row, "status")),
                                    "message": self._first_non_empty(row, "message", "result", "reason") or "-",
                                }
                                for row in rows[:20]
                            ],
                            "total": len(rows),
                            "unit": "项",
                            "truncated": len(rows) > 20,
                            "emptyText": "排产系统未返回插单明细",
                        }
                    ],
                }
            ]
        if action == "create_exception":
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            rows = self._list_dicts(result_payload.get("rows") or result.get("rows"))
            if not rows:
                rows = [request_payload]
            return [
                {
                    "id": f"scheduling-exception-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.exception.result",
                    "title": "异常上报结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["异常上报", "已确认"],
                    "stats": [
                        {"label": "设备", "value": result_payload.get("machine") or request_payload.get("machine") or "-"},
                        {"label": "结果条数", "value": len(rows)},
                    ],
                    "sections": [
                        {
                            "title": "异常范围",
                            "columns": [
                                {"key": "machine", "label": "设备"},
                                {"key": "status", "label": "状态"},
                                {"key": "reason", "label": "原因"},
                            ],
                            "rows": [
                                {
                                    "machine": self._first_non_empty(row, "machine", "resource", "device") or "-",
                                    "status": self._translate_status(self._first_non_empty(row, "status")),
                                    "reason": self._first_non_empty(row, "reason", "exceptionReason", "message") or "-",
                                }
                                for row in rows[:20]
                            ],
                            "total": len(rows),
                            "unit": "项",
                            "truncated": len(rows) > 20,
                            "emptyText": "排产系统未返回异常明细",
                        }
                    ],
                }
            ]
        if action == "apply_route_adjustment":
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            return [
                {
                    "id": f"scheduling-route-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.route_adjustment.result",
                    "title": "工艺调整应用结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["工艺调整", "已确认"],
                    "stats": [
                        {"label": "工序", "value": result_payload.get("operation") or request_payload.get("operation") or "-"},
                        {"label": "目标资源", "value": result_payload.get("targetResource") or request_payload.get("targetResource") or "-"},
                    ],
                    "sections": [
                        {
                            "title": "调整范围",
                            "columns": [
                                {"key": "operation", "label": "工序"},
                                {"key": "targetResource", "label": "目标资源"},
                                {"key": "reason", "label": "原因"},
                            ],
                            "rows": [
                                {
                                    "operation": result_payload.get("operation") or request_payload.get("operation") or "-",
                                    "targetResource": result_payload.get("targetResource") or request_payload.get("targetResource") or "-",
                                    "reason": result_payload.get("reason") or request_payload.get("reason") or "-",
                                }
                            ],
                            "total": 1,
                            "unit": "项",
                            "truncated": False,
                            "emptyText": "排产系统未返回工艺调整明细",
                        }
                    ],
                }
            ]
        if action == "move_gantt_item":
            request_payload = result.get("request") if isinstance(result.get("request"), dict) else {}
            return [
                {
                    "id": f"scheduling-gantt-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                    "type": "scheduling.gantt.result",
                    "title": "甘特移动结果",
                    "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                    "badges": ["甘特", "已确认"],
                    "stats": [
                        {"label": "排程项", "value": result_payload.get("ganttItemId") or request_payload.get("ganttItemId") or "-"},
                        {"label": "目标开始", "value": result_payload.get("targetStart") or request_payload.get("targetStart") or "-"},
                    ],
                    "sections": [
                        {
                            "title": "移动范围",
                            "columns": [
                                {"key": "ganttItemId", "label": "排程项"},
                                {"key": "targetStart", "label": "目标开始"},
                                {"key": "targetEnd", "label": "目标结束"},
                            ],
                            "rows": [
                                {
                                    "ganttItemId": result_payload.get("ganttItemId") or request_payload.get("ganttItemId") or "-",
                                    "targetStart": result_payload.get("targetStart") or request_payload.get("targetStart") or "-",
                                    "targetEnd": result_payload.get("targetEnd") or request_payload.get("targetEnd") or "-",
                                }
                            ],
                            "total": 1,
                            "unit": "项",
                            "truncated": False,
                            "emptyText": "排产系统未返回甘特移动明细",
                        }
                    ],
                }
            ]
        if action != "formal_schedule_part":
            return []
        operation_count = (
            result_payload.get("scheduled_operations")
            or result_payload.get("scheduledOperations")
            or result_payload.get("operation_count")
            or result_payload.get("operationCount")
            or 0
        )
        rows = self._list_dicts(
            result_payload.get("operations") or result_payload.get("rows") or result.get("rows")
        )
        return [
            {
                "id": f"scheduling-formal-result-{result.get('idempotencyKey') or self._stable_hash(result)}",
                "type": "scheduling.formal.result",
                "title": "正式排产结果",
                "subtitle": f"幂等键：{result.get('idempotencyKey') or '-'}",
                "badges": ["正式排产", "已确认"],
                "stats": [
                    {"label": "工序数", "value": operation_count},
                    {"label": "工单", "value": result_payload.get("order") or result.get("request", {}).get("order") or "-"},
                    {"label": "零件", "value": result_payload.get("part") or result.get("request", {}).get("part") or "-"},
                ],
                "sections": [
                    {
                        "title": "排产明细",
                        "columns": self._scheduling_query_columns("preplan_preview"),
                        "rows": [self._scheduling_query_row("preplan_preview", row) for row in rows[:20]],
                        "total": len(rows),
                        "unit": "道",
                        "truncated": len(rows) > 20,
                        "emptyText": "排产系统未返回明细行",
                    }
                ],
            }
        ]

    def _scheduling_context_from_result_filters(self, filters: dict[str, Any]) -> dict[str, Any]:
        return {
            "lastOrder": filters.get("order") or "",
            "lastPart": filters.get("part") or "",
            "lastMold": filters.get("mold") or "",
            "lastMachine": filters.get("machine") or "",
            "pendingIntent": "",
        }

    def _scheduling_preplan_summary_message(self, result: dict[str, Any]) -> str:
        risk_summary = (
            result.get("riskSummary") if isinstance(result.get("riskSummary"), dict) else {}
        )
        tasks = self._list_dicts(result.get("tasks"))
        outsource_suggestions = self._list_dicts(result.get("outsourceSuggestions"))
        estimated_completion = self._first_non_empty(
            risk_summary,
            "estimated_completion_time",
            "estimatedCompletionTime",
            "completion_time",
        )
        parts: list[str] = []
        if tasks:
            parts.append(f"共 {len(tasks)} 道工序")
        if estimated_completion:
            parts.append(f"预计完成 {estimated_completion}")
        risk_level = str(risk_summary.get("risk_level") or "").strip()
        if risk_level:
            parts.append(f"风险等级 {risk_level}")
        if outsource_suggestions:
            parts.append(f"委外建议 {len(outsource_suggestions)} 条")
        delayed_count = risk_summary.get("delayed_count")
        if delayed_count not in (None, ""):
            parts.append(f"延期项 {delayed_count}")
        if parts:
            return "，".join(parts) + "。"

        summary = self._repair_common_mojibake(str(result.get("summary") or "").strip())
        if summary and not self._looks_like_mojibake(summary):
            return summary
        return "预排产方案已生成。"

    @staticmethod
    def _repair_common_mojibake(value: str) -> str:
        if not value:
            return value
        best = value
        best_score = AgentService._mojibake_score(value)
        for encoding in ("gbk", "gb18030"):
            try:
                candidate = value.encode(encoding).decode("utf-8")
            except UnicodeError:
                continue
            score = AgentService._mojibake_score(candidate)
            if score < best_score:
                best = candidate
                best_score = score
        return best

    @staticmethod
    def _looks_like_mojibake(value: str) -> bool:
        return AgentService._mojibake_score(value) >= 2

    @staticmethod
    def _mojibake_score(value: str) -> int:
        markers = (
            "路鸠",
            "浣输",
            "鲤规",
            "锛",
            "銆",
            "鐨",
            "璇",
            "棰",
            "勬",
            "瀹",
            "屾",
            "垚",
        )
        return sum(value.count(marker) for marker in markers)

    def _scheduling_query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return str(result.get("message") or "排产查询失败。")
        intent = str(result.get("intent") or "list_orders")
        if intent in {"preplan_preview", "preplan_result"}:
            summary = self._scheduling_preplan_summary_message(result)
            session_id = str(result.get("sessionId") or "").strip()
            prefix = f"已生成预排产方案{f'（{session_id}）' if session_id else ''}"
            if summary:
                return f"{prefix}：{summary}"
            return f"{prefix}，请在下方选择下一步。"
        if intent == "outsource_suggestions":
            suggestions = self._list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
            suffix = "，已在下方卡片展示。" if structured else "。"
            if suggestions:
                return f"查询到 {len(suggestions)} 条委外建议{suffix}"
            return "这个预排产方案暂时没有返回委外建议。"
        if intent == "outsource_suppliers":
            rows = self._list_dicts(result.get("rows"))
            suffix = "，已在下方卡片展示。" if structured else "。"
            if rows:
                return f"查询到 {len(rows)} 个候选委外供应商{suffix}"
            return "没有查到符合条件的委外候选供应商。"
        rows = self._list_dicts(result.get("rows"))
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(rows)
        if total_count <= 0:
            if intent == "machine_schedule":
                resources = result.get("resources") if isinstance(result.get("resources"), list) else []
                if resources:
                    return f"当前窗口没有查到已排程任务；排产系统返回 {len(resources)} 台可用设备，已在下方卡片展示。"
            if intent in {"preplan_preview", "preplan_result"}:
                return "预排产服务已返回结果，但没有可展示的工序明细。"
            return "没有查到符合条件的排产记录。"
        if intent in {"preplan_preview", "preplan_result"}:
            session_id = str(result.get("preplanSessionId") or "").strip()
            summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
            outsource_count = len(self._list_dicts(result.get("outsourceSuggestions")))
            suffix = "，已在下方卡片展示。" if structured else "。"
            if summary.get("batch") is True:
                success_count = summary.get("success_count")
                failure_count = summary.get("failure_count")
                order_count = summary.get("order_count")
                if not isinstance(success_count, int):
                    success_count = 0
                if not isinstance(failure_count, int):
                    failure_count = 0
                if not isinstance(order_count, int):
                    order_count = success_count + failure_count
                return (
                    f"已按全部工单生成预排产方案：成功 {success_count}/{order_count} 个工单，"
                    f"失败 {failure_count} 个，共 {total_count} 道工序"
                    f"{f'，委外建议 {outsource_count} 条' if outsource_count else ''}{suffix}"
                )
            session_text = f"会话 {session_id}，" if session_id else ""
            outsource_text = f"，委外建议 {outsource_count} 条" if outsource_count else ""
            return f"已生成预排产方案：{session_text}共 {total_count} 道工序{outsource_text}{suffix}"
        label = {
            "list_orders": "排产工单",
            "order_parts": "订单零件",
            "part_operations": "工序",
            "preplan_preview": "预排产方案",
            "preplan_result": "预排产方案",
            "machine_schedule": "机台排程",
            "outsource_suggestions": "委外建议",
            "outsource_suppliers": "委外候选供应商",
        }.get(intent, "排产记录")
        suffix = "，已在下方卡片展示。" if structured else "。"
        return f"查询到 {total_count} 条{label}{suffix}"

    def _scheduling_next_question_action(
        self,
        *,
        title: str,
        prompt: str,
        risk_level: str = "low",
    ) -> dict[str, Any]:
        return {
            "id": f"scheduling-next:{self._stable_hash({'title': title, 'prompt': prompt})}",
            "title": title,
            "description": prompt,
            "actionType": "chat.suggested_question.send",
            "riskLevel": risk_level,
            "prompt": prompt,
        }

    def _scheduling_result_value(self, result: dict[str, Any], *keys: str) -> str:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        session = result.get("session") if isinstance(result.get("session"), dict) else {}
        sources = [filters, result, session]
        rows = self._list_dicts(result.get("rows"))
        if not rows:
            rows = self._list_dicts(result.get("tasks"))
        if not rows:
            rows = self._list_dicts(result.get("operations"))
        if not rows:
            rows = self._list_dicts(result.get("outsourceSuggestions"))
        if not rows:
            rows = self._list_dicts(result.get("machineAssignments"))
        if rows:
            sources.append(rows[0])
        for source in sources:
            value = self._first_non_empty(source, *keys)
            text = str(value or "").strip()
            if text and text != "-":
                return text
        return ""

    def _scheduling_preplan_session_id(self, result: dict[str, Any]) -> str:
        session = result.get("session") if isinstance(result.get("session"), dict) else {}
        return str(
            result.get("preplanSessionId")
            or result.get("sessionId")
            or self._first_non_empty(session, "session_id", "sessionId", "session_code", "sessionCode", "id")
            or ""
        ).strip()

    def _scheduling_next_question_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return []
        intent = str(result.get("intent") or "read")
        order = self._scheduling_result_value(
            result,
            "order",
            "orderNo",
            "workOrderNo",
            "gongdan_id",
            "mo_ref",
            "name",
        )
        resource = self._scheduling_result_value(result, "resource", "machine", "resource_id", "workcenter")
        preplan_session_id = self._scheduling_preplan_session_id(result)
        actions: list[dict[str, Any]] = []
        seen: set[str] = set()

        def add(title: str, prompt: str, risk_level: str = "low") -> None:
            if not prompt or prompt in seen:
                return
            seen.add(prompt)
            actions.append(
                self._scheduling_next_question_action(
                    title=title,
                    prompt=prompt,
                    risk_level=risk_level,
                )
            )

        if intent == "list_orders":
            if order:
                add("查看工单零件", f"查看 {order} 的零件")
                add("查看工序工时", f"查看 {order} 的工序工时")
                add("正排预排产", f"给 {order} 做正排预排产", "medium")
                add("倒排预排产", f"给 {order} 做倒排预排产", "medium")
        elif intent == "order_parts":
            if order:
                add("查看工序工时", f"查看 {order} 的工序工时")
                add("正排预排产", f"给 {order} 做正排预排产", "medium")
                add("倒排预排产", f"给 {order} 做倒排预排产", "medium")
            add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
        elif intent in {"part_operations", "part_processing_status"}:
            add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
            if order:
                add("正排预排产", f"给 {order} 做正排预排产", "medium")
            add("查看甘特图", "查看甘特图")
        elif intent in {"preplan_preview", "preplan_result"}:
            if order:
                add("正式排产确认", f"进入 {order} 的正式排产确认", "high")
            else:
                add("批量排产确认", "进入当前预排产方案的批量正式排产确认", "high")
            if preplan_session_id:
                add("查看委外建议", f"查看预排产会话 {preplan_session_id} 的委外建议")
                add("发起工序委外", "发起工序委外", "high")
                add("发起零件委外", "发起零件委外", "high")
                if intent == "preplan_preview":
                    add("读取预排结果", f"查看预排产会话 {preplan_session_id} 的预排产结果")
            else:
                add("查看委外建议", "查看刚才预排产方案里的委外建议")
                add("发起工序委外", "发起工序委外", "high")
                add("发起零件委外", "发起零件委外", "high")
            add("查看甘特图", "查看甘特图")
            add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
        elif intent in {"outsource_suggestions", "outsource_suppliers"}:
            add("发起工序委外", "发起工序委外", "high")
            add("发起零件委外", "发起零件委外", "high")
            add("发起整套委外", "发起模具整套委外", "high")
            if preplan_session_id:
                add("读取预排结果", f"查看预排产会话 {preplan_session_id} 的预排产结果")
            add("查看甘特图", "查看甘特图")
            add("查看机台排程", f"查看 {resource} 的机台排程" if resource else "查看机台排程")
            if order:
                add("查看工序工时", f"查看 {order} 的工序工时")
        elif intent == "machine_schedule":
            add("查看甘特图", "查看甘特图")
            add("查看待排产", "看看现在有哪些工单待排产")
            if order:
                add("查看工序工时", f"查看 {order} 的工序工时")
        else:
            add("查看待排产", "看看现在有哪些工单待排产")

        return actions[:5]

    def _scheduling_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return []
        intent = str(result.get("intent") or "read")
        if intent in {"outsource_suggestions", "outsource_suppliers"}:
            total = result.get("total") if isinstance(result.get("total"), int) else len(self._list_dicts(result.get("rows")))
            return [
                {
                    "id": f"scheduling-query-{intent}",
                    "title": "读取委外建议",
                    "description": f"查询类型：{intent}；结果 {total} 条。",
                    "actionType": f"scheduling.query.{intent}",
                    "riskLevel": "low",
                }
            ] + self._scheduling_next_question_ui_actions(result)
        if intent in {"preplan_preview", "preplan_result"}:
            session_id = self._scheduling_preplan_session_id(result)
            return [
                {
                    "id": f"scheduling-preplan-{session_id or 'preview'}",
                    "title": "读取预排产方案",
                    "description": f"预排产会话：{session_id or '-'}。",
                    "actionType": f"scheduling.query.{intent}",
                    "riskLevel": "medium",
                }
            ] + self._scheduling_next_question_ui_actions(result)
        total = result.get("total") if isinstance(result.get("total"), int) else len(self._list_dicts(result.get("rows")))
        if intent == "preplan_preview":
            risk_level = "medium"
            title = "生成预排产方案"
        elif intent == "preplan_result":
            risk_level = "low"
            title = "读取预排产结果"
        else:
            risk_level = "low"
            title = "读取排产系统数据"
        return [
            {
                "id": f"scheduling-query-{intent}",
                "title": title,
                "description": f"查询类型：{intent}；结果 {total} 条。",
                "actionType": f"scheduling.query.{intent}",
                "riskLevel": risk_level,
            }
        ] + self._scheduling_next_question_ui_actions(result)

    def _scheduling_query_interaction(self, result: dict[str, Any]) -> dict[str, Any] | None:
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return None
        intent = str(result.get("intent") or "")
        if intent == "outsource_suggestions":
            suggestions = self._list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
            if not suggestions:
                return None
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            values = {
                "order": filters.get("order"),
                "part": filters.get("part"),
                "preplanSessionId": result.get("sessionId") or result.get("preplanSessionId") or filters.get("preplanSessionId"),
            }
            values = {key: value for key, value in values.items() if value not in (None, "")}
            return {
                "id": f"scheduling-outsource-select:{self._stable_hash(values)}",
                "type": "select",
                "title": "选择委外建议处理方式",
                "message": "阶段4先记录人工选择意向，确认前不会执行委外写入。",
                "actionType": "scheduling.outsource.select",
                "riskLevel": "medium",
                "options": [
                    {"label": "接受建议，进入确认", "value": "accept"},
                    {"label": "暂不委外", "value": "ignore"},
                    {"label": "查看候选供应商", "value": "view_suppliers"},
                ],
                "defaultValue": "view_suppliers",
                "values": values,
                "submitLabel": "继续",
            }
        if intent == "urgent_impact":
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            values = {
                "order": filters.get("order"),
                "reason": filters.get("reason") or "紧急插单影响分析后确认执行",
                "confirmed": True,
                "idempotencyKey": f"scheduling:urgent:{self._stable_hash({'filters': filters, 'rows': self._list_dicts(result.get('rows'))[:5]})}",
            }
            values = {key: value for key, value in values.items() if value not in (None, "")}
            if not values.get("order"):
                return None
            return {
                "id": f"scheduling-urgent-confirm:{values['idempotencyKey']}",
                "type": "approval",
                "title": "确认紧急插单",
                "message": "确认后会按当前影响分析结果提交紧急插单；未确认前不会写入排产系统。",
                "actionType": "scheduling.urgent.schedule.confirm",
                "riskLevel": "high",
                "values": values,
                "submitLabel": "确认插单",
            }
        if intent != "preplan_preview":
            return None
        session_id = str(result.get("preplanSessionId") or "").strip()
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        if not session_id and not filters.get("order"):
            return None
        values = {
            "order": filters.get("order"),
            "part": filters.get("part"),
            "mold": filters.get("mold"),
            "preplanSessionId": session_id,
        }
        values = {key: value for key, value in values.items() if value not in (None, "")}
        return {
            "id": f"scheduling-preplan-select:{session_id or self._stable_hash(values)}",
            "type": "select",
            "title": "选择下一步排产动作",
            "message": "已生成预排产方案，请选择下一步。阶段二不会直接执行正式排产。",
            "actionType": "scheduling.preplan.select",
            "riskLevel": "medium",
            "options": [
                {"label": "按推荐方案正式排产", "value": "formal_schedule"},
                {"label": "查看委外建议", "value": "view_outsource"},
                {"label": "调整参数后重算", "value": "recalculate"},
            ],
            "defaultValue": "view_outsource",
            "values": values,
            "submitLabel": "继续",
        }

    def _scheduling_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        intent = str(result.get("intent") or "list_orders")
        if intent in {"preplan_preview", "preplan_result"}:
            return [self._scheduling_preplan_widget(result)]
        if intent == "outsource_suggestions":
            return [
                self._scheduling_outsource_suggestion_widget(
                    self._list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
                )
            ]
        if intent == "route_adjustment_preview":
            rows = self._list_dicts(result.get("rows"))
            display_rows = [self._scheduling_query_row(intent, row) for row in rows[:20]]
            return [
                {
                    "id": f"scheduling-route-preview-{self._stable_hash(result)}",
                    "type": "scheduling.route_adjustment_preview",
                    "title": "工艺调整预览",
                    "subtitle": "应用前预览，不写入排产系统",
                    "badges": ["预览", "工艺调整"],
                    "stats": [{"label": "影响项", "value": len(rows)}],
                    "sections": [
                        {
                            "title": "影响明细",
                            "columns": self._scheduling_query_columns(intent),
                            "rows": display_rows,
                            "total": len(rows),
                            "unit": "项",
                            "truncated": len(rows) > len(display_rows),
                            "emptyText": "暂无工艺调整影响明细",
                        }
                    ],
                }
            ]
        rows = self._list_dicts(result.get("rows"))
        resources = result.get("resources") if isinstance(result.get("resources"), list) else []
        columns = self._scheduling_query_columns(intent)
        display_rows = [self._scheduling_query_row(intent, row) for row in rows[:20]]
        if intent == "machine_schedule" and not display_rows and resources:
            columns = [{"key": "resource", "label": "设备"}]
            display_rows = [{"resource": str(item)} for item in resources[:30]]
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(rows)
        if intent == "machine_schedule" and total_count == 0 and resources:
            total_count = len(resources)
        title = {
            "list_orders": "排产工单",
            "order_parts": "订单零件",
            "part_operations": "工序工时",
            "machine_schedule": "机台排程",
            "machine_status": "设备状态",
            "risk_summary": "排产风险总结",
            "exception_list": "生产异常",
            "urgent_impact": "紧急插单影响",
            "project_progress": "项目/模具进度",
        }.get(intent, "排产查询")
        section_title = {
            "list_orders": "工单列表",
            "order_parts": "零件清单",
            "part_operations": "工序明细",
            "machine_schedule": "排程明细",
            "machine_status": "当前和后续任务",
            "risk_summary": "风险明细",
            "exception_list": "异常明细",
            "urgent_impact": "受影响范围",
            "project_progress": "进度明细",
            "preplan_preview": "预排工序",
            "preplan_result": "预排工序",
            "outsource_suppliers": "候选供应商",
        }.get(intent, "查询结果")
        if intent in {"preplan_preview", "preplan_result"}:
            return [self._scheduling_preplan_widget(result, display_rows, total_count)]
        return [
            {
                "id": f"scheduling-{intent}",
                "type": "scheduling.urgent.impact" if intent == "urgent_impact" else f"scheduling.{intent}",
                "title": title,
                "subtitle": "排产系统实时只读查询",
                "badges": ["只读", "排产"],
                "stats": [{"label": "记录", "value": total_count}],
                "sections": [
                    {
                        "title": section_title,
                        "columns": columns,
                        "rows": display_rows,
                        "total": total_count,
                        "unit": "条",
                        "truncated": total_count > len(display_rows),
                        "emptyText": "暂无数据",
                    }
                ],
            }
        ]

    def _scheduling_preplan_widget(
        self,
        result: dict[str, Any],
        display_rows: list[dict[str, Any]],
        total_count: int,
    ) -> dict[str, Any]:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
        session = result.get("session") if isinstance(result.get("session"), dict) else {}
        session_id = str(
            result.get("preplanSessionId")
            or self._first_non_empty(session, "session_id", "sessionId", "session_code", "id")
            or ""
        ).strip()
        outsource_count = len(self._list_dicts(result.get("outsourceSuggestions")))
        expected_finish = (
            self._first_non_empty(summary, "expected_finish", "expectedFinish", "finish_time", "enddate")
            or self._first_non_empty(session, "expected_finish", "expectedFinish", "finish_time", "enddate")
            or "-"
        )
        title_order = filters.get("order") or self._first_non_empty(session, "order", "order_name", "gongdan_id")
        title = f"{title_order} 预排产方案" if title_order else "预排产方案"
        stats = [
            {"label": "工序数", "value": total_count},
            {"label": "预计完成", "value": expected_finish},
            {"label": "委外建议", "value": outsource_count},
        ]
        if summary.get("batch") is True:
            title = "全部工单预排产方案"
            success_count = summary.get("success_count")
            failure_count = summary.get("failure_count")
            order_count = summary.get("order_count")
            stats.insert(0, {"label": "成功工单", "value": success_count if isinstance(success_count, int) else 0})
            stats.insert(1, {"label": "失败工单", "value": failure_count if isinstance(failure_count, int) else 0})
            if isinstance(order_count, int):
                stats.insert(2, {"label": "工单总数", "value": order_count})
        if session_id:
            stats.insert(0, {"label": "会话", "value": session_id})
        return {
            "id": f"scheduling-preplan-{session_id or self._stable_hash(result)}",
            "type": "scheduling.preplan.preview",
            "title": title,
            "subtitle": "排产系统返回的预排产结果",
            "badges": ["预排产", "方案"],
            "stats": stats,
            "sections": [
                {
                    "title": "工序安排",
                    "columns": self._scheduling_query_columns("preplan_preview"),
                    "rows": display_rows,
                    "total": total_count,
                    "unit": "道",
                    "truncated": total_count > len(display_rows),
                    "emptyText": "暂无预排工序",
                }
            ],
        }

    def _scheduling_outsource_suggestion_widget(self, suggestions: list[dict[str, Any]]) -> dict[str, Any]:
        rows = [
            {
                "operation": self._first_non_empty(row, "operation", "operation_name", "process", "name") or "-",
                "resource": self._first_non_empty(row, "resource", "machine", "resource_id") or "-",
                "reason": self._first_non_empty(row, "reason", "suggestion_reason", "message") or "-",
                "impact": self._first_non_empty(row, "impact", "delay", "risk") or "-",
                "status": self._first_non_empty(row, "status", "decision") or "待选择",
            }
            for row in suggestions[:20]
        ]
        return {
            "id": f"scheduling-outsource-suggestion-{self._stable_hash(rows)}",
            "type": "scheduling.outsource.suggestion",
            "title": "委外建议",
            "subtitle": "来自预排产方案的建议，仅展示，不落库",
            "badges": ["委外建议", "预览"],
            "stats": [{"label": "建议", "value": len(suggestions)}],
            "sections": [
                {
                    "title": "建议明细",
                    "columns": [
                        {"key": "operation", "label": "工序"},
                        {"key": "resource", "label": "设备"},
                        {"key": "reason", "label": "原因"},
                        {"key": "impact", "label": "影响"},
                        {"key": "status", "label": "状态"},
                    ],
                    "rows": rows,
                    "total": len(suggestions),
                    "unit": "条",
                    "truncated": len(suggestions) > len(rows),
                    "emptyText": "暂无委外建议",
                }
            ],
        }

    def _scheduling_query_interaction(self, result: dict[str, Any]) -> dict[str, Any] | None:
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return None
        intent = str(result.get("intent") or "")
        if intent == "outsource_suggestions":
            suggestions = self._list_dicts(result.get("outsourceSuggestions") or result.get("rows"))
            if not suggestions:
                return None
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            values = {
                "order": filters.get("order"),
                "part": filters.get("part"),
                "preplanSessionId": result.get("sessionId")
                or result.get("preplanSessionId")
                or filters.get("preplanSessionId"),
            }
            values = {key: value for key, value in values.items() if value not in (None, "")}
            return {
                "type": "select",
                "title": "选择委外建议处理方式",
                "message": "阶段4先记录人工选择意向，确认前不会执行委外写入。",
                "actionType": "scheduling.outsource.select",
                "riskLevel": "medium",
                "options": [
                    {"label": "接受建议，进入确认", "value": "accept"},
                    {"label": "暂不委外", "value": "ignore"},
                    {"label": "查看候选供应商", "value": "view_suppliers"},
                ],
                "values": values,
            }
        if intent == "route_adjustment_preview":
            rows = self._list_dicts(result.get("rows"))
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            first = rows[0] if rows else {}
            values = {
                "order": filters.get("order"),
                "part": filters.get("part"),
                "operation": filters.get("operation") or self._first_non_empty(first, "operation", "operation_name"),
                "targetResource": filters.get("targetResource")
                or filters.get("target_resource")
                or self._first_non_empty(first, "after_resource", "targetResource", "target_resource"),
                "confirmed": True,
                "idempotencyKey": f"scheduling:route:{self._stable_hash({'filters': filters, 'rows': rows[:3]})}",
            }
            values = {key: value for key, value in values.items() if value not in (None, "")}
            return {
                "type": "approval",
                "title": "确认应用工艺调整",
                "message": "确认后会把预览中的工艺调整写入排产系统。",
                "actionType": "scheduling.route_adjustment.apply",
                "riskLevel": "high",
                "submitLabel": "确认应用",
                "values": values,
            }
        if intent == "urgent_impact":
            rows = self._list_dicts(result.get("rows"))
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
            values = {
                "order": filters.get("order"),
                "reason": filters.get("reason") or "紧急插单影响分析后确认执行",
                "confirmed": True,
                "idempotencyKey": f"scheduling:urgent:{self._stable_hash({'filters': filters, 'rows': rows[:5]})}",
            }
            values = {key: value for key, value in values.items() if value not in (None, "")}
            if not values.get("order"):
                return None
            return {
                "type": "approval",
                "title": "确认紧急插单",
                "message": "确认后会按当前影响分析结果提交紧急插单；未确认前不会写入排产系统。",
                "actionType": "scheduling.urgent.schedule.confirm",
                "riskLevel": "high",
                "submitLabel": "确认插单",
                "values": values,
            }
        if intent not in {"preplan_preview", "preplan_result"}:
            return None
        session_id = str(result.get("sessionId") or "").strip()
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        return {
            "type": "select",
            "title": "选择下一步排产动作",
            "message": "已生成预排产方案，请选择下一步。",
            "actionType": "scheduling.preplan.select",
            "riskLevel": "medium",
            "options": [
                {"label": "按推荐方案正式排产", "value": "formal_schedule"},
                {"label": "只查看委外建议", "value": "view_outsource"},
                {"label": "调整参数后重算", "value": "recalculate"},
            ],
            "values": {
                "order": filters.get("order") or "",
                "part": filters.get("part") or "",
                "preplanSessionId": session_id,
            },
        }

    def _scheduling_preplan_widget(self, result: dict[str, Any]) -> dict[str, Any]:
        tasks = self._list_dicts(result.get("tasks"))
        risk_summary = result.get("riskSummary") if isinstance(result.get("riskSummary"), dict) else {}
        outsource_suggestions = self._list_dicts(result.get("outsourceSuggestions"))
        session_id = str(result.get("sessionId") or "").strip()
        estimated_completion = self._first_non_empty(
            risk_summary,
            "estimated_completion_time",
            "estimatedCompletionTime",
            "completion_time",
        )
        return {
            "id": f"scheduling-preplan-{session_id or 'preview'}",
            "type": "scheduling.preplan.preview",
            "title": "预排产方案",
            "subtitle": f"预排产会话 {session_id or '-'}",
            "badges": ["预排产", str(risk_summary.get("risk_level") or "风险未标记")],
            "stats": [
                {"label": "工序数", "value": len(tasks)},
                {"label": "预计完成", "value": estimated_completion or "-"},
                {"label": "委外建议", "value": len(outsource_suggestions)},
                {"label": "延期项", "value": risk_summary.get("delayed_count", 0)},
            ],
            "sections": [
                {
                    "title": "工序安排",
                    "columns": [
                        {"key": "sequence", "label": "序号"},
                        {"key": "operation", "label": "工序"},
                        {"key": "resource", "label": "设备"},
                        {"key": "start", "label": "开始"},
                        {"key": "end", "label": "结束"},
                    ],
                    "rows": [self._scheduling_preplan_task_row(row) for row in tasks[:20]],
                    "total": len(tasks),
                    "unit": "道",
                    "truncated": len(tasks) > 20,
                    "emptyText": "暂无工序安排",
                },
                {
                    "title": "风险摘要",
                    "columns": [
                        {"key": "risk", "label": "摘要"},
                        {"key": "riskLevel", "label": "风险等级"},
                        {"key": "estimatedCompletion", "label": "预计完成"},
                        {"key": "delayedCount", "label": "延期项"},
                        {"key": "unscheduledCount", "label": "未排项"},
                    ],
                    "rows": [self._scheduling_preplan_risk_row(risk_summary, estimated_completion)],
                    "total": 1 if risk_summary else 0,
                    "unit": "项",
                    "truncated": False,
                    "emptyText": "暂无风险摘要",
                },
                {
                    "title": "委外建议",
                    "columns": [
                        {"key": "operation", "label": "工序"},
                        {"key": "resource", "label": "设备/资源"},
                        {"key": "reason", "label": "原因"},
                        {"key": "impact", "label": "影响"},
                        {"key": "suggestion", "label": "建议"},
                    ],
                    "rows": [
                        self._scheduling_preplan_outsource_row(row)
                        for row in outsource_suggestions[:20]
                    ],
                    "total": len(outsource_suggestions),
                    "unit": "条",
                    "truncated": len(outsource_suggestions) > 20,
                    "emptyText": "暂无委外建议",
                },
            ],
        }

    def _scheduling_preplan_task_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "sequence": self._first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
            "operation": self._first_non_empty(row, "operation", "operation_name", "name", "type") or "-",
            "resource": self._first_non_empty(row, "resource", "resource_id", "machine", "location_id") or "-",
            "start": self._first_non_empty(row, "start", "startdate", "start_time") or "-",
            "end": self._first_non_empty(row, "end", "enddate", "end_time") or "-",
        }

    def _scheduling_preplan_risk_row(
        self,
        risk_summary: dict[str, Any],
        estimated_completion: Any,
    ) -> dict[str, Any]:
        return {
            "risk": self._first_non_empty(
                risk_summary,
                "core_message",
                "message",
                "risk",
                "summary",
            )
            or "-",
            "riskLevel": self._first_non_empty(risk_summary, "risk_level", "riskLevel") or "-",
            "estimatedCompletion": estimated_completion or "-",
            "delayedCount": self._first_non_empty(risk_summary, "delayed_count", "delayedCount") or 0,
            "unscheduledCount": self._first_non_empty(
                risk_summary,
                "unscheduled_count",
                "unscheduledCount",
            )
            or 0,
        }

    def _scheduling_preplan_outsource_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "operation": self._first_non_empty(row, "operation", "operation_name", "name", "process") or "-",
            "resource": self._first_non_empty(row, "resource", "resource_id", "machine", "location_id") or "-",
            "reason": self._first_non_empty(row, "reason", "cause", "message") or "-",
            "impact": self._first_non_empty(row, "impact", "effect", "risk", "delay") or "-",
            "suggestion": self._first_non_empty(row, "suggestion", "action", "proposal") or "-",
        }

    def _scheduling_query_columns(self, intent: str) -> list[dict[str, str]]:
        if intent == "order_parts":
            return [
                {"key": "part", "label": "零件"},
                {"key": "description", "label": "描述"},
                {"key": "operations", "label": "工序数"},
                {"key": "status", "label": "排产状态"},
                {"key": "weight", "label": "重量"},
            ]
        if intent == "part_operations":
            return [
                {"key": "order", "label": "工单"},
                {"key": "sequence", "label": "序号"},
                {"key": "operation", "label": "工序"},
                {"key": "hours", "label": "工时"},
                {"key": "resource", "label": "设备"},
                {"key": "status", "label": "状态"},
            ]
        if intent == "machine_schedule":
            return [
                {"key": "resource", "label": "设备"},
                {"key": "order", "label": "工单"},
                {"key": "operation", "label": "工序"},
                {"key": "start", "label": "开始"},
                {"key": "end", "label": "结束"},
                {"key": "status", "label": "状态"},
            ]
        if intent == "machine_status":
            return [
                {"key": "resource", "label": "设备"},
                {"key": "order", "label": "工单"},
                {"key": "operation", "label": "当前/后续工序"},
                {"key": "start", "label": "开始"},
                {"key": "end", "label": "结束"},
                {"key": "status", "label": "状态"},
            ]
        if intent == "risk_summary":
            return [
                {"key": "title", "label": "风险"},
                {"key": "riskLevel", "label": "等级"},
                {"key": "resource", "label": "设备"},
                {"key": "order", "label": "工单"},
                {"key": "impact", "label": "影响"},
            ]
        if intent == "exception_list":
            return [
                {"key": "machine", "label": "设备"},
                {"key": "order", "label": "工单"},
                {"key": "level", "label": "等级"},
                {"key": "status", "label": "状态"},
                {"key": "reason", "label": "原因"},
            ]
        if intent == "urgent_impact":
            return [
                {"key": "order", "label": "受影响工单"},
                {"key": "delayHours", "label": "延期小时"},
                {"key": "resource", "label": "设备"},
                {"key": "risk", "label": "风险"},
                {"key": "impact", "label": "影响"},
            ]
        if intent == "project_progress":
            return [
                {"key": "part", "label": "零件"},
                {"key": "node", "label": "当前节点"},
                {"key": "status", "label": "状态"},
                {"key": "risk", "label": "风险/卡点"},
                {"key": "due", "label": "计划完成"},
            ]
        if intent == "outsource_suppliers":
            return [
                {"key": "supplier", "label": "供应商"},
                {"key": "score", "label": "评分"},
                {"key": "leadTime", "label": "交期"},
                {"key": "capacity", "label": "产能"},
                {"key": "status", "label": "状态"},
            ]
        if intent == "route_adjustment_preview":
            return [
                {"key": "operation", "label": "工序"},
                {"key": "beforeResource", "label": "调整前"},
                {"key": "afterResource", "label": "调整后"},
                {"key": "impact", "label": "影响"},
                {"key": "risk", "label": "风险"},
            ]
        if intent in {"preplan_preview", "preplan_result"}:
            return [
                {"key": "sequence", "label": "序号"},
                {"key": "operation", "label": "工序"},
                {"key": "resource", "label": "设备"},
                {"key": "start", "label": "开始"},
                {"key": "end", "label": "结束"},
                {"key": "risk", "label": "风险"},
            ]
        return [
            {"key": "order", "label": "工单号"},
            {"key": "project", "label": "项目号"},
            {"key": "mold", "label": "模具号"},
            {"key": "material", "label": "钢料"},
            {"key": "priority", "label": "优先级"},
            {"key": "due", "label": "计划完成"},
            {"key": "status", "label": "排产状态"},
        ]

    def _scheduling_query_row(self, intent: str, row: dict[str, Any]) -> dict[str, Any]:
        if intent == "order_parts":
            return {
                "part": self._first_non_empty(row, "name", "part_code", "item_id") or "-",
                "description": self._first_non_empty(row, "description") or "-",
                "operations": self._first_non_empty(row, "operation_count") or 0,
                "status": self._translate_status(self._first_non_empty(row, "scheduling_status", "status")),
                "weight": self._first_non_empty(row, "weight") or "-",
            }
        if intent == "part_operations":
            return {
                "order": self._first_non_empty(row, "order", "gongdan_id") or "-",
                "sequence": self._first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
                "operation": self._first_non_empty(row, "operation", "operation_name", "name") or "-",
                "type": self._first_non_empty(row, "type", "operation_type") or "-",
                "hours": self._first_non_empty(
                    row,
                    "duration_display",
                    "total_standard_duration_display",
                    "standard_duration_display",
                    "duration",
                    "standard_hours",
                    "man_hours",
                    "hours",
                )
                or "-",
                "resource": self._first_non_empty(row, "resource", "machine", "resource_id") or "-",
                "status": self._translate_status(self._first_non_empty(row, "business_status", "status", "scheduling_status", "mo_status")),
            }
        if intent == "machine_schedule":
            return {
                "resource": self._first_non_empty(row, "resource", "machine", "resource_id") or "-",
                "order": self._first_non_empty(row, "order", "order_name", "gongdan_id", "mo_ref") or "-",
                "operation": self._first_non_empty(row, "operation", "operation_name", "process") or "-",
                "start": self._first_non_empty(row, "start", "startdate", "start_time") or "-",
                "end": self._first_non_empty(row, "end", "enddate", "end_time") or "-",
                "status": self._translate_status(self._first_non_empty(row, "status")),
            }
        if intent == "machine_status":
            return {
                "resource": self._first_non_empty(row, "resource", "machine", "resource_id") or "-",
                "order": self._first_non_empty(row, "order", "order_name", "gongdan_id", "mo_ref") or "-",
                "operation": self._first_non_empty(row, "operation", "operation_name", "process", "task") or "-",
                "start": self._first_non_empty(row, "start", "startdate", "start_time") or "-",
                "end": self._first_non_empty(row, "end", "enddate", "end_time") or "-",
                "status": self._translate_status(self._first_non_empty(row, "status")),
            }
        if intent == "risk_summary":
            return {
                "title": self._first_non_empty(row, "title", "name", "risk", "message") or "-",
                "riskLevel": self._first_non_empty(row, "risk_level", "riskLevel", "level") or "-",
                "resource": self._first_non_empty(row, "resource", "machine", "workcenter") or "-",
                "order": self._first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
                "impact": self._first_non_empty(row, "impact", "effect", "delay", "summary") or "-",
            }
        if intent == "exception_list":
            return {
                "machine": self._first_non_empty(row, "machine", "resource", "device") or "-",
                "order": self._first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
                "level": self._first_non_empty(row, "level", "risk_level", "severity") or "-",
                "status": self._translate_status(self._first_non_empty(row, "status")),
                "reason": self._first_non_empty(row, "reason", "exceptionReason", "message", "description") or "-",
            }
        if intent == "urgent_impact":
            return {
                "order": self._first_non_empty(row, "order", "orderNo", "workOrderNo", "gongdan_id") or "-",
                "delayHours": self._first_non_empty(row, "delay_hours", "delayHours", "delay") or "-",
                "resource": self._first_non_empty(row, "resource", "machine", "workcenter") or "-",
                "risk": self._first_non_empty(row, "risk", "risk_level", "riskLevel") or "-",
                "impact": self._first_non_empty(row, "impact", "effect", "message") or "-",
            }
        if intent == "project_progress":
            return {
                "part": self._first_non_empty(row, "part", "partNo", "part_code", "name") or "-",
                "node": self._first_non_empty(row, "current_node", "currentNode", "operation", "node") or "-",
                "status": self._translate_status(self._first_non_empty(row, "status")),
                "risk": self._first_non_empty(row, "risk", "blocker", "warning", "message") or "-",
                "due": self._first_non_empty(row, "due", "due_date", "planned_end", "end") or "-",
            }
        if intent == "outsource_suppliers":
            return {
                "supplier": self._first_non_empty(row, "supplier_name", "supplierName", "name") or "-",
                "score": self._first_non_empty(row, "score", "rating") or "-",
                "leadTime": self._first_non_empty(row, "lead_time_days", "leadTimeDays", "lead_time") or "-",
                "capacity": self._first_non_empty(row, "capacity", "available_capacity") or "-",
                "status": self._translate_status(self._first_non_empty(row, "status")),
            }
        if intent == "route_adjustment_preview":
            return {
                "operation": self._first_non_empty(row, "operation", "operation_name", "process") or "-",
                "beforeResource": self._first_non_empty(row, "before_resource", "beforeResource", "resource") or "-",
                "afterResource": self._first_non_empty(row, "after_resource", "afterResource", "targetResource") or "-",
                "impact": self._first_non_empty(row, "impact", "effect", "message") or "-",
                "risk": self._first_non_empty(row, "risk", "risk_level", "warning") or "-",
            }
        if intent in {"preplan_preview", "preplan_result"}:
            return {
                "sequence": self._first_non_empty(row, "sequence", "operation_sequence", "seq") or "-",
                "operation": self._first_non_empty(row, "operation", "operation_name", "name", "process") or "-",
                "resource": self._first_non_empty(row, "resource", "machine", "resource_id") or "-",
                "start": self._first_non_empty(row, "start", "startdate", "start_time", "startDate") or "-",
                "end": self._first_non_empty(row, "end", "enddate", "end_time", "endDate") or "-",
                "risk": self._first_non_empty(row, "risk", "risk_level", "warning", "status") or "-",
            }
        return {
            "order": self._first_non_empty(row, "name", "gongdan_id", "order") or "-",
            "project": self._first_non_empty(row, "project_code", "project") or "-",
            "mold": self._first_non_empty(row, "mold_code", "mold") or "-",
            "material": self._first_non_empty(row, "steel_material", "material", "item_id") or "-",
            "priority": self._first_non_empty(row, "priority") or "-",
            "due": self._first_non_empty(row, "due", "due_date") or "-",
            "status": self._translate_status(self._first_non_empty(row, "scheduling_status", "status")),
        }

    def _translate_status(self, status):
        s = str(status).strip() if status else "-"
        return {
            "pending": "待排产",
            "scheduled": "已排产",
            "in_progress": "执行中",
            "started": "执行中",
            "completed": "已完成",
            "outsource": "委外",
            "outsourced": "已委外",
        }.get(s, s)

    def _part_status_query_message(self, result: dict[str, Any]) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return str(result.get("message") or "零件状态查询失败。")
        query = result.get("query") if isinstance(result.get("query"), dict) else {}
        part = result.get("part") if isinstance(result.get("part"), dict) else {}
        current_status = (
            result.get("currentStatus") if isinstance(result.get("currentStatus"), dict) else {}
        )
        quantity_summary = (
            result.get("quantitySummary") if isinstance(result.get("quantitySummary"), dict) else {}
        )
        source_rows = self._list_dicts(result.get("sourceRows"))
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        mold_no = str(query.get("moldNo") or request.get("moldNo") or "-")
        part_no = str(query.get("partNo") or request.get("partNo") or "-")
        if not part and not source_rows:
            label = str(current_status.get("label") or "未查询到状态来源")
            description = str(current_status.get("description") or "当前模具号和零件号未匹配到已接入的数据源")
            return f"{mold_no} / {part_no}：{label}。{description}"

        label = str(current_status.get("label") or "-")
        description = str(current_status.get("description") or "-")
        part_name = str(part.get("partName") or "-")
        qty_text = self._part_status_quantity_text(
            quantity_summary.get("totalQty"),
            str(quantity_summary.get("unit") or "件"),
        )
        return (
            f"{mold_no} / {part_no} 当前状态：{label}；"
            f"说明：{description}；"
            f"零件名称：{part_name}；"
            f"总数量：{qty_text}。"
        )

    def _part_status_quantity_text(self, value: Any, unit: str) -> str:
        if value in (None, ""):
            return "-"
        try:
            number = float(value)
        except (TypeError, ValueError):
            return f"{value}{unit or ''}"
        if number.is_integer():
            text = str(int(number))
        else:
            text = f"{number:.3f}".rstrip("0").rstrip(".")
        return f"{text}{unit or ''}"
    def _translate_status(self, status):
        s = str(status).strip() if status else "-"
        return {
            "pending": "待排产",
            "scheduled": "已排产",
            "in_progress": "执行中",
            "started": "执行中",
            "completed": "已完成",
            "outsource": "委外",
            "outsourced": "已委外",
        }.get(s, s)

    def _warehouse_query_message(self, result: dict[str, Any]) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return str(result.get("message") or "仓库库存查询失败。")
        intent = str(result.get("intent") or "")
        warehouse_name = str(result.get("warehouseName") or "").strip()
        mold_no = str(result.get("moldNo") or "").strip()
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(self._list_dicts(result.get("rows")))
        if intent == "list_warehouses":
            warehouses = result.get("warehouses") if isinstance(result.get("warehouses"), list) else WAREHOUSE_NAMES
            return "当前可查询仓库：" + "、".join(str(item) for item in warehouses if item) + "。"
        if intent == "list_molds":
            if total_count <= 0:
                return f"{warehouse_name}中暂未查到模具号。"
            return f"{warehouse_name}中共查到 {total_count} 个模具号，已放到下方表格。"
        if intent == "find_mold_warehouses":
            matches = self._warehouse_result_matches(result)
            if not matches:
                return f"当前所有可查仓库都没有模具号 {mold_no} 的有效库存记录。"
            return f"已查到 {mold_no} 分布在 {len(matches)} 个仓库，请在下方选择仓库查看零件明细。"
        if total_count <= 0:
            if warehouse_name == "闲置库":
                return "闲置库暂未查到零件记录。"
            return f"{warehouse_name}{mold_no or ''} 暂未查到零件记录。"
        if warehouse_name == "闲置库":
            return f"闲置库共查到 {total_count} 条零件记录，已放到下方表格。"
        return f"{warehouse_name} {mold_no} 下共查到 {total_count} 条零件记录，已放到下方表格。"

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
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return []
        intent = str(result.get("intent") or "")
        warehouse_name = str(result.get("warehouseName") or "").strip()
        total = result.get("total") if isinstance(result.get("total"), int) else 0
        return [
            {
                "id": f"warehouse-query-{intent or 'inventory'}",
                "title": "读取仓库库存数据",
                "description": f"查询范围：{warehouse_name or '仓库列表'}；结果 {total} 条。",
                "actionType": f"warehouse.query.{intent or 'inventory'}",
                "riskLevel": "low",
            }
        ]

    def _warehouse_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        rows = self._list_dicts(result.get("rows"))
        columns = self._list_dicts(result.get("columns"))
        if not columns:
            return []
        intent = str(result.get("intent") or "")
        warehouse_name = str(result.get("warehouseName") or "").strip()
        mold_no = str(result.get("moldNo") or "").strip()
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(rows)
        section_title = {
            "list_warehouses": "仓库列表",
            "find_mold_warehouses": "命中仓库",
            "list_molds": "模具号列表",
            "list_parts": "零件明细",
        }.get(intent, "查询结果")
        title = warehouse_name or "仓库库存查询"
        if intent == "find_mold_warehouses" and mold_no:
            title = f"{mold_no} 所在仓库"
        if intent == "list_parts" and mold_no:
            title = f"{warehouse_name} {mold_no}"
        return [
            {
                "id": f"warehouse-{intent or 'query'}-{warehouse_name or 'all'}-{mold_no or 'none'}",
                "type": "warehouse.inventory.query",
                "title": title,
                "subtitle": "ERP 实时只读查询",
                "badges": ["只读", warehouse_name] if warehouse_name else ["只读"],
                "stats": [{"label": "记录", "value": total_count}],
                "sections": [
                    {
                        "title": section_title,
                        "columns": columns,
                        "rows": rows,
                        "total": total_count,
                        "unit": "条",
                        "truncated": False,
                        "emptyText": "暂无数据",
                    }
                ],
            }
        ]

    def _warehouse_matched_warehouses_interaction(
        self,
        result: dict[str, Any],
    ) -> dict[str, Any] | None:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return None
        if str(result.get("intent") or "") != "find_mold_warehouses":
            return None
        mold_no = str(result.get("moldNo") or "").strip()
        matches = self._warehouse_result_matches(result)
        if not matches:
            return None
        options: list[dict[str, Any]] = []
        for index, item in enumerate(matches):
            warehouse_name = str(item.get("warehouseName") or "").strip()
            if not warehouse_name:
                continue
            total = item.get("total")
            description_parts = []
            if total not in (None, ""):
                description_parts.append(f"有效库存 {total} 条")
            options.append(
                {
                    "label": f"{index + 1}. {warehouse_name}",
                    "value": warehouse_name,
                    "description": "；".join(description_parts) or "查看该仓库下的零件明细",
                }
            )
        if not options:
            return None
        return {
            "id": f"warehouse-select-{mold_no or 'mold'}",
            "type": "select",
            "title": "选择仓库",
            "message": f"请选择要细查的仓库，随后查询 {mold_no or '该模具'} 的全部零件明细。",
            "actionType": "warehouse.query.select_warehouse",
            "riskLevel": "low",
            "options": options,
            "defaultValue": options[0]["value"],
            "submitLabel": "查看零件明细",
            "values": {"moldNo": mold_no},
        }

    def _outsource_query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            message = str(result.get("message") or "委外查询失败。")
            errors = self._list_dicts(result.get("errors"))
            if errors:
                message += f" 异常信息：{self._compact_status_errors(errors)}。"
            return message

        query = str(result.get("query") or "").strip() or "当前用户可见委外记录"
        orders = self._list_dicts(result.get("orders"))
        batches = self._list_dicts(result.get("batches"))
        projects = self._list_dicts(result.get("projects"))
        suppliers = self._list_dicts(result.get("suppliers"))
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(orders) + len(batches) + len(projects)

        if not orders and not batches and not projects and not suppliers:
            return f"没有查到“{query}”相关的委外记录。"

        if structured:
            facts = []
            if projects:
                facts.append(f"项目 {len(projects)} 个")
            if orders:
                facts.append(f"工单 {len(orders)} 张")
            if batches:
                facts.append(f"批次 {len(batches)} 个")
            if suppliers:
                facts.append(f"候选加工商 {len(suppliers)} 家")
            quotations = self._list_dicts(result.get("quotations"))
            if quotations:
                quoted = sum(1 for q in quotations if q.get("status") == "quoted")
                facts.append(f"报价 {quoted}/{len(quotations)} 家")
            summary = "；".join(facts) if facts else f"记录 {total_count} 条"
            return f"已查到“{query}”相关委外数据：{summary}。详情已整理到下方委外卡片。"

        lines = [f"已查到“{query}”相关委外数据，共 {total_count} 条。"]
        if projects:
            lines.append("委外项目：")
            for project in projects[:5]:
                project_no = self._first_non_empty(project, "projectNo", "project_no") or "未返回项目号"
                name = self._first_non_empty(project, "name", "projectName") or "未返回名称"
                status_text = self._first_non_empty(
                    project, "flowStatusLabel", "menuStatusLabel", "statusLabel", "status"
                ) or "未返回状态"
                lines.append(f"- {project_no}：{name}；状态 {status_text}。")
        if orders:
            lines.append("委外工单：")
            for order in orders[:5]:
                project_no = self._first_non_empty(order, "projectNo", "project_no") or "未返回项目号"
                part = self._first_non_empty(order, "partName", "partNo", "part_name") or "未返回零件"
                supplier = self._first_non_empty(order, "supplierName", "supplier_name") or "未返回加工方"
                status_text = self._first_non_empty(
                    order, "menuStatusLabel", "stageLabel", "statusLabel", "status"
                ) or "未返回状态"
                lines.append(f"- {project_no}：{part}；加工方 {supplier}；状态 {status_text}。")
        if batches:
            lines.append("委外批次：")
            for batch in batches[:5]:
                batch_no = self._first_non_empty(batch, "batchNo", "batch_no") or "未返回批次号"
                mold_no = self._first_non_empty(batch, "moldNo", "mold_no") or "未返回模号"
                status_text = self._first_non_empty(batch, "statusLabel", "status") or "未返回状态"
                lines.append(f"- {batch_no}：模号 {mold_no}；状态 {status_text}。")
        if suppliers:
            lines.append(
                "候选加工商："
                + "、".join(
                    str(
                        self._first_non_empty(supplier, "supplierName", "supplier_name", "name")
                        or f"加工方#{index + 1}"
                    )
                    for index, supplier in enumerate(suppliers[:8])
                )
                + "。"
            )
        quotations = self._list_dicts(result.get("quotations"))
        if quotations:
            quoted_count = sum(1 for q in quotations if q.get("status") == "quoted")
            pending_count = len(quotations) - quoted_count
            lines.append(
                f"报价情况：共 {len(quotations)} 家加工商，"
                f"已报价 {quoted_count} 家，待回复 {pending_count} 家。"
            )
            for q in quotations[:8]:
                supplier = self._first_non_empty(q, "supplierName", "supplier_name") or "未返回加工方"
                price = self._first_non_empty(q, "unitPrice", "unit_price")
                delivery = self._first_non_empty(q, "deliveryLabel", "delivery_label")
                status_text = self._first_non_empty(q, "statusLabel", "status") or "未知"
                price_str = f"单价 {price}" if price else "未报价"
                delivery_str = f"；交期 {delivery}" if delivery else ""
                lines.append(f"- {supplier}：{price_str}{delivery_str}；{status_text}。")
        return "\n".join(lines)

    def _outsource_followup_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        intent = str(result.get("intent") or "")
        backend_message = str(result.get("message") or "").strip()
        orders = self._list_dicts(result.get("orders"))
        projects = self._list_dicts(result.get("projects"))

        if intent == "followup_progress" and backend_message and (orders or projects or structured):
            message = backend_message
        else:
            message = self._outsource_query_message(result, structured=structured)

        if result.get("sendReminder"):
            reminder_status = str(result.get("reminderStatus") or "")
            reminder_message = str(result.get("reminderMessage") or "").strip()
            if reminder_message:
                prefix = "催办已发送。" if reminder_status == "ok" else "催办未发送。"
                if reminder_status == "ok" and message.startswith("没有查到"):
                    message = f"{prefix}{reminder_message}"
                elif message:
                    message = f"{message}\n{prefix}{reminder_message}"
                else:
                    message = f"{prefix}{reminder_message}"
        return message

    def _outsource_exception_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        if result.get("mode") == "report":
            status = str(result.get("status") or "")
            message = str(result.get("message") or "").strip()
            if status == "ok":
                return message or "委外异常已上报，请到 ERP 委外管理查看处理进度。"
            return message or "委外异常上报未成功，请补充项目号/模具号后重试。"
        status = str(result.get("status") or "ok")
        backend_message = str(result.get("message") or "").strip()
        if status not in {"ok", "partial"}:
            return backend_message or "委外异常查询失败，请补充项目号或模具号后重试。"
        exceptions = self._list_dicts(result.get("exceptions"))
        if backend_message:
            if structured and exceptions:
                return backend_message
            return backend_message
        if not exceptions:
            query = str(result.get("query") or "").strip() or "当前条件"
            return f"没有查到「{query}」相关的委外异常记录。"
        if structured:
            return f"共找到 {len(exceptions)} 条委外异常记录，详情见下方卡片。"
        lines = [f"共找到 {len(exceptions)} 条委外异常记录："]
        for item in exceptions[:8]:
            title = self._first_non_empty(item, "title", "description") or "未命名异常"
            order_no = self._first_non_empty(item, "orderNo", "order_no") or ""
            status_text = self._first_non_empty(item, "statusLabel", "status") or ""
            prefix = f"{order_no}：" if order_no else ""
            suffix = f"（{status_text}）" if status_text else ""
            lines.append(f"- {prefix}{title}{suffix}")
        return "\n".join(lines)

    def _outsource_action_message(self, result: dict[str, Any]) -> str:
        status = str(result.get("status") or "")
        message = str(result.get("message") or "").strip()
        follow_up = str(result.get("followUpHint") or "").strip()
        if status in {"ok", "partial"}:
            parts = [part for part in (message, follow_up) if part]
            return "\n".join(parts) if parts else "委外操作已提交。"
        return message or "委外操作未成功，请检查项目号/模具号和动作意图后重试。"

    def _outsource_action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        skill_name = str(result.get("skillName") or "outsource_action")
        status = str(result.get("status") or "")
        project_no = str(result.get("projectNo") or "").strip()
        order_no = str(result.get("orderNo") or "").strip()

        if status not in {"ok", "partial"}:
            return [
                {
                    "id": f"outsource-action-{skill_name}",
                    "title": f"执行{skill_name}失败",
                    "description": str(result.get("message") or "操作未成功"),
                    "actionType": f"outsource.action.{skill_name}",
                    "riskLevel": "high",
                }
            ]

        # 根据执行的动作推荐下一步快捷操作
        actions: list[dict[str, Any]] = []
        if skill_name == "submit_decision" and project_no:
            actions.append({
                "id": f"suggest-inquiry-{project_no}",
                "title": f"发起询价 {project_no}",
                "description": "项目已决策，可向加工商发送询价",
                "actionType": "chat.suggested_question.send",
                "prompt": f"{project_no} 询价加工商",
                "riskLevel": "medium",
            })
        elif skill_name == "batch_inquiry" and project_no:
            actions.append({
                "id": f"suggest-check-quotes-{project_no}",
                "title": f"查看 {project_no} 报价",
                "description": "等待加工商回复报价",
                "actionType": "chat.suggested_question.send",
                "prompt": f"{project_no} 查看报价",
                "riskLevel": "low",
            })
            actions.append({
                "id": f"suggest-award-{project_no}",
                "title": f"定标 {project_no}",
                "description": "收到报价后可定标选标",
                "actionType": "chat.suggested_question.send",
                "prompt": f"{project_no} 定标",
                "riskLevel": "medium",
            })
        elif skill_name == "award_order" and order_no:
            order_id = result.get("orderId") or result.get("order_id")
            ship_query: dict[str, Any] = {"from": "agent", "autoOpen": "1"}
            if order_id:
                ship_query["order_id"] = str(order_id)
            else:
                ship_query["orderNo"] = order_no
            actions.append({
                "id": f"suggest-material-ship-{order_no}",
                "title": f"发料 {order_no}",
                "description": "工单已生成，可安排原料发货",
                "actionType": "erp.page.open",
                "routePath": "/outsource/material-ship",
                "routeQuery": ship_query,
                "riskLevel": "medium",
            })
        elif skill_name == "material_ship" and order_no:
            actions.append({
                "id": f"suggest-progress-{order_no}",
                "title": f"查看 {order_no} 进度",
                "description": "原料已发出，可跟踪加工进度",
                "actionType": "chat.suggested_question.send",
                "prompt": f"{order_no} 进度怎么样",
                "riskLevel": "low",
            })
        elif skill_name == "product_receipt" and order_no:
            actions.append({
                "id": f"suggest-check-order-{order_no}",
                "title": f"查看 {order_no} 详情",
                "description": "成品已收货",
                "actionType": "chat.suggested_question.send",
                "prompt": f"查 {order_no}",
                "riskLevel": "low",
            })

        if not actions:
            actions.append({
                "id": f"outsource-action-{skill_name}",
                "title": f"{skill_name} 已完成",
                "description": (
                    f"动作：{skill_name}"
                    + (f"；项目：{project_no}" if project_no else "")
                    + (f"；工单：{order_no}" if order_no else "")
                ),
                "actionType": f"outsource.action.{skill_name}",
                "riskLevel": "low",
            })
        return actions

    def _outsource_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        orders = self._list_dicts(result.get("orders"))
        batches = self._list_dicts(result.get("batches"))
        projects = self._list_dicts(result.get("projects"))
        suppliers = self._list_dicts(result.get("suppliers"))
        quotations = self._list_dicts(result.get("quotations"))
        action_count = len(orders) + len(batches) + len(projects) + len(suppliers)
        if action_count == 0:
            return []

        actions: list[dict[str, Any]] = []
        seen_keys: set[str] = set()

        def _add_action(key: str, action: dict[str, Any]) -> None:
            if key not in seen_keys and len(actions) < 6:
                seen_keys.add(key)
                actions.append(action)

        def _quoted_items_for_project(project_no: str) -> list[dict[str, Any]]:
            return [
                item
                for item in quotations
                if str(self._first_non_empty(item, "projectNo", "project_no") or "").strip() == project_no
                and self._first_non_empty(item, "quotationId", "quotation_id")
            ]

        def _add_award_action(project_no: str) -> None:
            quoted_items = _quoted_items_for_project(project_no)
            if not quoted_items:
                return
            if len(quoted_items) == 1:
                supplier_name = str(
                    self._first_non_empty(quoted_items[0], "supplierName", "supplier_name") or ""
                ).strip()
                award_prompt = (
                    f"{project_no} {supplier_name} 帮我下单"
                    if supplier_name
                    else f"{project_no} 定标"
                )
                award_desc = (
                    f"向 {supplier_name} 定标下单"
                    if supplier_name
                    else "收到报价后可定标选标"
                )
            else:
                award_prompt = f"{project_no} 定标"
                award_desc = f"已有 {len(quoted_items)} 家报价，可选择定标"
            _add_action(
                f"award-{project_no}",
                {
                    "id": f"suggest-award-{project_no}",
                    "title": f"定标 {project_no}",
                    "description": award_desc,
                    "actionType": "chat.suggested_question.send",
                    "prompt": award_prompt,
                    "riskLevel": "medium",
                },
            )

        # 根据项目状态推荐下一步
        for project in projects:
            project_no = str(
                self._first_non_empty(project, "projectNo", "project_no") or ""
            ).strip()
            if not project_no:
                continue
            flow_status = str(
                self._first_non_empty(project, "flowStatus", "status", "statusLabel") or ""
            ).strip()
            label = str(
                self._first_non_empty(project, "flowStatusLabel", "statusLabel", "status") or ""
            ).strip()

            if flow_status == "pending_decision" or label in ("待决策", "草稿"):
                _add_action(
                    f"decision-{project_no}",
                    {
                        "id": f"suggest-decision-{project_no}",
                        "title": f"决策 {project_no}",
                        "description": "项目待决策，点击发起决策",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{project_no} 决策",
                        "riskLevel": "medium",
                    },
                )
            elif flow_status == "pending_inquiry" or label == "待询价":
                _add_action(
                    f"inquiry-{project_no}",
                    {
                        "id": f"suggest-inquiry-{project_no}",
                        "title": f"发起询价 {project_no}",
                        "description": "项目已确认，可向加工商询价",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{project_no} 询价加工商",
                        "riskLevel": "medium",
                    },
                )
            elif flow_status == "pending_quote" or label == "待报价":
                _add_action(
                    f"check-quotes-{project_no}",
                    {
                        "id": f"suggest-check-quotes-{project_no}",
                        "title": f"查看 {project_no} 报价",
                        "description": "询价已发出，查看报价和定标进度",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{project_no} 查看报价",
                        "riskLevel": "low",
                    },
                )
                _add_award_action(project_no)
            elif flow_status == "pending_order" or label == "待下单":
                _add_award_action(project_no)
            elif flow_status == "pending_accept" or label == "待接单":
                order_no = str(
                    self._first_non_empty(project, "orderNo", "order_no") or ""
                ).strip()
                if order_no:
                    _add_action(
                        f"urge-{order_no}",
                        {
                            "id": f"suggest-urge-{order_no}",
                            "title": f"催办接单 {order_no}",
                            "description": "工单待加工商接单",
                            "actionType": "chat.suggested_question.send",
                            "prompt": f"{order_no} 催一下",
                            "riskLevel": "low",
                        },
                    )
            elif flow_status in ("confirmed", "已确认") or label == "已确认":
                _add_action(
                    f"inquiry-{project_no}",
                    {
                        "id": f"suggest-inquiry-{project_no}",
                        "title": f"发起询价 {project_no}",
                        "description": "项目已确认，可向加工商询价",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{project_no} 询价加工商",
                        "riskLevel": "medium",
                    },
                )
                _add_action(
                    f"check-quotes-{project_no}",
                    {
                        "id": f"suggest-check-quotes-{project_no}",
                        "title": f"查看 {project_no} 报价",
                        "description": "查看报价和定标进度",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{project_no} 查看报价",
                        "riskLevel": "low",
                    },
                )
                _add_award_action(project_no)

        # 有报价但项目状态未命中上述分支时，仍推荐定标
        for project_no in sorted(
            {
                str(self._first_non_empty(item, "projectNo", "project_no") or "").strip()
                for item in quotations
                if self._first_non_empty(item, "quotationId", "quotation_id")
            }
        ):
            if project_no and f"award-{project_no}" not in seen_keys:
                _add_award_action(project_no)

        # 根据工单状态推荐催办/跟踪
        for order in orders:
            order_no = str(
                self._first_non_empty(order, "orderNo", "order_no") or ""
            ).strip()
            if not order_no:
                continue
            stage = str(self._first_non_empty(order, "stage") or "").strip()
            raw_status = str(self._first_non_empty(order, "status", "statusLabel") or "").strip()

            if stage in ("pending_accept",) or "待接单" in str(
                self._first_non_empty(order, "statusLabel") or ""
            ):
                _add_action(
                    f"urge-{order_no}",
                    {
                        "id": f"suggest-urge-{order_no}",
                        "title": f"催办接单 {order_no}",
                        "description": "工单待加工商接单",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{order_no} 催一下",
                        "riskLevel": "low",
                    },
                )
            elif raw_status in ("open", "in_progress") or "进行中" in str(
                self._first_non_empty(order, "statusLabel") or ""
            ):
                _add_action(
                    f"progress-{order_no}",
                    {
                        "id": f"suggest-progress-{order_no}",
                        "title": f"查看 {order_no} 进度",
                        "description": "跟踪加工进度",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{order_no} 进度怎么样",
                        "riskLevel": "low",
                    },
                )

        # 如果没有任何上下文按钮，返回汇总信息
        if not actions:
            actions.append({
                "id": "outsource-query-read",
                "title": "读取委外查询结果",
                "description": (
                    f"委外项目 {len(projects)} 个；工单 {len(orders)} 张；"
                    f"批次 {len(batches)} 个；候选加工商 {len(suppliers)} 家。"
                ),
                "actionType": "outsource.query.read",
                "riskLevel": "low",
            })
        return actions

    def _outsource_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        orders = self._list_dicts(result.get("orders"))
        batches = self._list_dicts(result.get("batches"))
        projects = self._list_dicts(result.get("projects"))
        suppliers = self._list_dicts(result.get("suppliers"))
        sections = []
        if projects:
            sections.append(
                self._outsource_widget_section(
                    "委外项目",
                    projects,
                    [
                        ("projectNo", "项目号"),
                        ("moldNoList", "模号"),
                        ("partNos", "零件编号"),
                        ("outsourceTypeLabel", "委外类型"),
                        ("statusLabel", "状态"),
                    ],
                )
            )
        if orders:
            sections.append(
                self._outsource_widget_section(
                    "委外工单",
                    orders,
                    [
                        ("projectNo", "项目号"),
                        ("moldNo", "模号"),
                        ("partName", "零件"),
                        ("supplierName", "加工方"),
                        ("statusLabel", "状态"),
                    ],
                )
            )
        if batches:
            sections.append(
                self._outsource_widget_section(
                    "委外批次",
                    batches,
                    [
                        ("batchNo", "批次号"),
                        ("projectNo", "项目号"),
                        ("moldNo", "模号"),
                        ("supplierName", "加工方"),
                        ("itemCount", "明细数"),
                        ("statusLabel", "状态"),
                    ],
                )
            )
        if suppliers:
            sections.append(
                self._outsource_widget_section(
                    "候选加工商",
                    suppliers,
                    [
                        ("supplier_name", "加工方"),
                        ("supplierName", "加工方"),
                        ("group", "分组"),
                        ("score", "评分"),
                        ("inquiry_status", "询价状态"),
                    ],
                )
            )
        quotations = self._list_dicts(result.get("quotations"))
        if quotations:
            sections.append(
                self._outsource_widget_section(
                    "报价结果",
                    quotations,
                    [
                        ("supplierName", "加工方"),
                        ("unitPrice", "单价"),
                        ("deliveryLabel", "交期"),
                        ("leadTimeDays", "交期天数"),
                        ("statusLabel", "状态"),
                        ("note", "备注"),
                    ],
                )
            )
        exceptions = self._list_dicts(result.get("exceptions"))
        if exceptions:
            sections.append(
                self._outsource_widget_section(
                    "委外异常",
                    exceptions,
                    [
                        ("orderNo", "工单号"),
                        ("title", "标题"),
                        ("exceptionTypeLabel", "类型"),
                        ("statusLabel", "状态"),
                        ("severityLabel", "严重程度"),
                        ("createdAt", "创建时间"),
                    ],
                )
            )
        if not sections:
            return []
        total = result.get("total")
        total_count = total if isinstance(total, int) else sum(len(section["rows"]) for section in sections)
        stats = [
            {"label": "项目", "value": len(projects)},
            {"label": "工单", "value": len(orders)},
            {"label": "批次", "value": len(batches)},
            {"label": "加工商", "value": len(suppliers)},
        ]
        if exceptions:
            stats.append({"label": "异常", "value": len(exceptions)})
        if quotations:
            quoted = sum(1 for q in quotations if q.get("status") == "quoted")
            stats.append({"label": "已报价", "value": f"{quoted}/{len(quotations)}"})
        return [
            {
                "id": f"outsource-query-{result.get('intent') or 'read'}",
                "type": "outsource.management.query",
                "title": str(result.get("query") or "委外查询"),
                "subtitle": "ERP 实时只读查询",
                "badges": ["只读", "委外主管"],
                "stats": stats,
                "sections": sections,
                "total": total_count,
            }
        ]

    def _outsource_widget_section(
        self,
        title: str,
        rows: list[dict[str, Any]],
        columns: list[tuple[str, str]],
    ) -> dict[str, Any]:
        normalized_rows: list[dict[str, Any]] = []
        normalized_columns = []
        for key, label in columns:
            if any(row.get(key) not in (None, "") for row in rows):
                normalized_columns.append({"key": key, "label": label})
        for row in rows[:10]:
            normalized_rows.append({column["key"]: row.get(column["key"]) for column in normalized_columns})
        return {
            "title": title,
            "columns": normalized_columns,
            "rows": normalized_rows,
            "total": len(rows),
            "unit": "条",
            "truncated": len(rows) > len(normalized_rows),
            "emptyText": "暂无数据",
        }

    def _procurement_query_message(self, result: dict[str, Any], *, structured: bool = False) -> str:
        if result.get("status") == "not_implemented":
            return str(
                result.get("message")
                or "采购查询接口尚未返回真实数据，请确认 ERP 查询接口已启用。"
            )
        query = str(result.get("query") or "").strip() or "最近记录"
        orders = self._list_dicts(result.get("orders"))
        dispatches = self._list_dicts(result.get("dispatches"))
        loose_delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        loose_arrivals = self._list_dicts(result.get("arrivals"))
        loose_inbounds = self._list_dicts(result.get("inbounds"))
        errors = self._list_dicts(result.get("errors"))
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            message = str(result.get("message") or "采购查询失败。")
            if status == "erp_auth_error":
                return message
            if errors:
                message += f" 异常信息：{self._compact_status_errors(errors)}。"
            return message

        if self._is_supplier_query_result(result):
            return self._supplier_procurement_query_message(
                query=query,
                orders=orders,
                total=result.get("total"),
                errors=errors,
            )

        if (
            not orders
            and not dispatches
            and not loose_delivery_plans
            and not loose_arrivals
            and not loose_inbounds
        ):
            scope_text = self._procurement_query_scope_text(query, filters)
            message = f"没有查到{scope_text}相关的采购记录。"
            if errors:
                message += f" 部分接口返回异常：{self._compact_status_errors(errors)}"
            return message

        if any(self._list_dicts(order.get("deliveryPlans")) for order in orders):
            loose_delivery_plans = []
        if any(self._list_dicts(order.get("arrivals")) for order in orders):
            loose_arrivals = []
        if any(self._list_dicts(order.get("inbounds")) for order in orders):
            loose_inbounds = []

        question = self._procurement_query_question(result)
        include_details = self._procurement_query_detail_content_allowed(result)
        include_delivery = self._procurement_delivery_content_requested(question)
        include_arrivals = self._procurement_arrival_content_requested(question)
        include_inbounds = self._procurement_inbound_content_requested(question)

        if structured:
            return self._procurement_query_structured_message(
                query=query,
                filters=filters,
                orders=orders,
                dispatches=dispatches,
                loose_delivery_plans=loose_delivery_plans,
                loose_arrivals=loose_arrivals,
                loose_inbounds=loose_inbounds,
                total=result.get("total"),
                errors=errors,
                include_details=include_details,
                include_delivery=include_delivery,
                include_arrivals=include_arrivals,
                include_inbounds=include_inbounds,
            )

        lines = [
            self._procurement_query_intro(
                query,
                filters,
                orders,
                dispatches,
                result.get("total"),
            )
        ]
        if orders:
            for order in orders[:5]:
                order_no = (
                    self._first_non_empty(order, "orderNo", "purchaseOrderNo")
                    or "未返回订单号"
                )
                status_text = self._purchase_order_status_text(
                    self._first_non_empty(order, "status", "orderStatus")
                )
                partner = (
                    self._first_non_empty(order, "partnerName", "supplierName")
                    or "未返回供应商"
                )
                request_no = self._first_non_empty(order, "requestNo")
                order_parts = [f"- {order_no}：{status_text}", f"供应商 {partner}"]
                if request_no not in (None, ""):
                    order_parts.append(f"采购申请 {request_no}")
                lines.append("；".join(order_parts) + "。")
                details = self._list_dicts(order.get("details"))
                if details:
                    lines.append(self._compact_order_details(details))
                delivery_plans = self._list_dicts(order.get("deliveryPlans"))
                if delivery_plans:
                    lines.append(f"  送货：{self._compact_status_rows(delivery_plans)}。")
                arrivals = self._list_dicts(order.get("arrivals"))
                if arrivals:
                    lines.append(f"  到货：{self._compact_status_rows(arrivals)}。")
                inbounds = self._list_dicts(order.get("inbounds"))
                if inbounds:
                    lines.append(f"  入库：{self._compact_status_rows(inbounds)}。")
        if dispatches:
            lines.append("供应商协同任务：")
            for dispatch in dispatches[:5]:
                source_no = (
                    self._first_non_empty(dispatch, "sourceNo", "orderNo", "purchaseOrderNo")
                    or "未返回来源单号"
                )
                supplier = (
                    self._first_non_empty(dispatch, "supplierName", "partnerName")
                    or "未返回供应商"
                )
                stage = self._first_non_empty(dispatch, "stage", "sourceType") or "未返回阶段"
                task_status = self._first_non_empty(dispatch, "status", "replyStatus") or "未返回"
                lines.append(
                    f"- {source_no}：供应商 {supplier}；阶段 {stage}；状态 {task_status}。"
                )
        if loose_delivery_plans:
            lines.append(f"送货记录：{self._compact_status_rows(loose_delivery_plans)}。")
        if loose_arrivals:
            lines.append(f"到货记录：{self._compact_status_rows(loose_arrivals)}。")
        if loose_inbounds:
            lines.append(f"入库记录：{self._compact_status_rows(loose_inbounds)}。")
        if errors:
            lines.append(f"部分接口返回异常：{self._compact_status_errors(errors)}。")
        return "\n".join(lines)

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
        lines = [
            self._procurement_query_intro(
                query,
                filters,
                orders,
                dispatches,
                total,
            )
        ]
        if orders:
            first_order = orders[0]
            order_no = self._first_non_empty(first_order, "orderNo", "purchaseOrderNo")
            status_text = self._purchase_order_status_text(
                self._first_non_empty(first_order, "status", "orderStatus")
            )
            partner = self._first_non_empty(first_order, "partnerName", "supplierName")
            if len(orders) == 1 and order_no:
                summary_parts = [f"{order_no}：{status_text}"]
                if partner:
                    summary_parts.append(f"供应商 {partner}")
                request_no = self._first_non_empty(first_order, "requestNo")
                if request_no:
                    summary_parts.append(f"采购申请 {request_no}")
                lines.append("；".join(summary_parts) + "。")

            facts = []
            detail_count = sum(len(self._list_dicts(order.get("details"))) for order in orders)
            if include_details and detail_count:
                facts.append(f"明细共 {detail_count} 项")
            delivery_count = sum(
                len(self._list_dicts(order.get("deliveryPlans"))) for order in orders
            ) + len(loose_delivery_plans)
            if include_delivery and delivery_count:
                facts.append(f"送货记录 {delivery_count} 条")
            arrival_count = (
                sum(len(self._list_dicts(order.get("arrivals"))) for order in orders)
                + len(loose_arrivals)
            )
            if include_arrivals and arrival_count:
                facts.append(f"到货记录 {arrival_count} 条")
            inbound_count = sum(
                len(self._list_dicts(order.get("inbounds"))) for order in orders
            ) + len(loose_inbounds)
            if include_inbounds and inbound_count:
                facts.append(f"入库记录 {inbound_count} 条")
            if facts:
                lines.append("已整理：" + "；".join(facts) + "。")
                lines.append("详情已放到下方订单卡片，便于查看对应业务进度。")
            else:
                lines.append("订单基础信息已放到下方订单表。")
        elif dispatches:
            lines.append("供应商协同任务已整理为下方业务卡片。")
        if errors:
            lines.append(f"部分接口返回异常：{self._compact_status_errors(errors)}。")
        return "\n".join(lines)

    def _procurement_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        if self._is_supplier_query_result(result):
            return []

        query = str(result.get("query") or "").strip() or "当前用户可见范围"
        orders = self._list_dicts(result.get("orders"))
        delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        inbounds = self._list_dicts(result.get("inbounds"))
        detail_count = sum(len(self._list_dicts(order.get("details"))) for order in orders)
        action_count = len(orders) + detail_count + len(delivery_plans) + len(inbounds)
        if action_count == 0:
            return []

        actions = [
            {
                "id": "procurement-query-read",
                "title": "读取采购查询结果",
                "description": f"查询范围：{query}；采购订单 {len(orders)} 张。",
                "actionType": "procurement.query.read",
                "riskLevel": "low",
            }
        ]
        if self._procurement_query_detail_content_allowed(result) and detail_count:
            actions.append(
                {
                    "id": "procurement-query-detail-normalized",
                    "title": "整理订单明细",
                    "description": f"已把 {detail_count} 条明细整理为表格卡片。",
                    "actionType": "procurement.query.order_detail.render",
                    "riskLevel": "low",
                }
            )
        return actions

    def _procurement_action_message(self, result: dict[str, Any]) -> str:
        skill_name = str(result.get("skillName") or "procurement_action")
        status = str(result.get("status") or "")
        if status == "ok":
            request = result.get("request") if isinstance(result.get("request"), dict) else {}
            if skill_name == "followup_status":
                event_type = str(request.get("eventType") or request.get("event_type") or "")
                order_no = str(request.get("orderNo") or request.get("order_no") or "").strip()
                supplier_name = str(request.get("supplierName") or request.get("supplier_name") or "").strip()
                if event_type == "followup_inquiry_sent" or request.get("action") == "send_inquiry":
                    target = supplier_name or "供应商"
                    suffix = f"，订单 {order_no}" if order_no else ""
                    return f"followup_status：已向供应商「{target}」发送跟单询问{suffix}。当前暂未收到供应商回复。"
                if event_type == "followup_exception" or request.get("action") == "report_exception":
                    target = supplier_name or "供应商"
                    suffix = f"，订单 {order_no}" if order_no else ""
                    return f"followup_status：收到异常上报，已反馈给供应商「{target}」{suffix}。"
            response = result.get("response") if isinstance(result.get("response"), dict) else {}
            summary = (
                response.get("message")
                or response.get("msg")
                or response.get("summary")
                or "ERP 已接收该采购动作。"
            )
            return (
                f"已通过 ERP 当前用户执行采购动作：{skill_name}。\n"
                f"幂等键：{result.get('idempotencyKey') or '未返回'}。\n"
                f"{summary}"
            )
        message = str(result.get("message") or "ERP 未完成该采购动作。")
        return f"采购动作 {skill_name} 未执行成功：{message}"

    def _procurement_action_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        skill_name = str(result.get("skillName") or "procurement_action")
        status = str(result.get("status") or "")
        risk_level = "medium" if status == "ok" else "high"
        return [
            {
                "id": f"procurement-action-{skill_name}",
                "title": "调用 ERP 采购接口",
                "description": (
                    f"动作：{skill_name}；状态：{status or 'unknown'}；"
                    f"幂等键：{result.get('idempotencyKey') or '未生成'}。"
                ),
                "actionType": f"procurement.action.{skill_name}",
                "riskLevel": risk_level,
            }
        ]

    def _procurement_query_widgets(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        if self._is_supplier_query_result(result):
            return []

        orders = self._list_dicts(result.get("orders"))
        if not orders:
            return []

        loose_delivery_plans = self._list_dicts(result.get("deliveryPlans"))
        loose_arrivals = self._list_dicts(result.get("arrivals"))
        loose_inbounds = self._list_dicts(result.get("inbounds"))
        question = self._procurement_query_question(result)
        include_details = self._procurement_query_detail_content_allowed(result)
        include_delivery = self._procurement_delivery_content_requested(question)
        include_arrivals = self._procurement_arrival_content_requested(question)
        include_inbounds = self._procurement_inbound_content_requested(question)
        displayed_orders = orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]
        if include_details and len(displayed_orders) == 1:
            order = displayed_orders[0]
            delivery_plans = self._list_dicts(order.get("deliveryPlans"))
            arrivals = self._list_dicts(order.get("arrivals"))
            inbounds = self._list_dicts(order.get("inbounds"))
            delivery_plans = delivery_plans or loose_delivery_plans
            arrivals = arrivals or loose_arrivals
            inbounds = inbounds or loose_inbounds
            return [
                self._procurement_order_widget(
                    order=order,
                    index=0,
                    delivery_plans=delivery_plans,
                    arrivals=arrivals,
                    inbounds=inbounds,
                    include_details=include_details,
                    include_delivery=include_delivery,
                    include_arrivals=include_arrivals,
                    include_inbounds=include_inbounds,
                )
            ]

        return [
            self._procurement_order_list_widget(
                orders=displayed_orders,
                available_count=len(orders),
                total=result.get("total"),
                loose_delivery_plans=loose_delivery_plans,
                loose_arrivals=loose_arrivals,
                loose_inbounds=loose_inbounds,
                include_details=include_details,
                include_delivery=include_delivery,
                include_arrivals=include_arrivals,
                include_inbounds=include_inbounds,
            )
        ]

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
        total_count = (
            total if isinstance(total, int) and total >= available_count else available_count
        )
        columns = [
            {"key": "orderNo", "label": "订单号"},
            {"key": "status", "label": "状态"},
            {"key": "supplier", "label": "供应商"},
            {"key": "requestNo", "label": "采购申请"},
        ]
        if include_details:
            columns.append({"key": "detailCount", "label": "明细"})
        if include_delivery:
            columns.append({"key": "delivery", "label": "送货"})
        if include_arrivals:
            columns.append({"key": "arrival", "label": "到货"})
        if include_inbounds:
            columns.append({"key": "inbound", "label": "入库"})

        rows = []
        for index, order in enumerate(orders):
            delivery_plans = self._list_dicts(order.get("deliveryPlans"))
            arrivals = self._list_dicts(order.get("arrivals"))
            inbounds = self._list_dicts(order.get("inbounds"))
            if available_count == 1:
                delivery_plans = delivery_plans or loose_delivery_plans
                arrivals = arrivals or loose_arrivals
                inbounds = inbounds or loose_inbounds
            rows.append(
                self._procurement_order_list_widget_row(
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
            )

        shown_count = len(rows)
        subtitle = (
            f"共 {total_count} 张，显示前 {shown_count} 张；可继续按状态筛选，比如查看交付中订单。"
            if total_count > shown_count
            else f"共 {shown_count} 张"
        )
        return {
            "id": "procurement-order-list",
            "type": "procurement.order.list",
            "title": "采购订单",
            "subtitle": subtitle,
            "stats": [],
            "sections": [
                {
                    "title": "订单列表",
                    "columns": columns,
                    "rows": rows,
                    "total": total_count,
                    "truncated": total_count > shown_count,
                    "unit": "张",
                }
            ],
        }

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
        order_no = (
            self._first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
        )
        row = {
            "orderNo": order_no,
            "status": self._purchase_order_status_text(
                self._first_non_empty(order, "status", "orderStatus")
            ),
            "supplier": self._first_non_empty(order, "partnerName", "supplierName")
            or "未返回供应商",
            "requestNo": self._first_non_empty(order, "requestNo") or "-",
        }
        if include_details:
            row["detailCount"] = len(self._list_dicts(order.get("details")))
        if include_delivery:
            row["delivery"] = self._compact_status_rows(delivery_plans) if delivery_plans else "-"
        if include_arrivals:
            row["arrival"] = self._compact_status_rows(arrivals) if arrivals else "-"
        if include_inbounds:
            row["inbound"] = self._compact_status_rows(inbounds) if inbounds else "-"
        return row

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
        order_no = self._first_non_empty(order, "orderNo", "purchaseOrderNo") or f"订单 {index + 1}"
        status_text = self._purchase_order_status_text(
            self._first_non_empty(order, "status", "orderStatus")
        )
        partner = self._first_non_empty(order, "partnerName", "supplierName") or "未返回供应商"
        request_no = self._first_non_empty(order, "requestNo")
        details = self._list_dicts(order.get("details"))

        sections: list[dict[str, Any]] = []
        sections.append(
            {
                "title": "订单概览",
                "columns": [
                    {"key": "orderNo", "label": "订单号"},
                    {"key": "status", "label": "状态"},
                    {"key": "supplier", "label": "供应商"},
                    {"key": "requestNo", "label": "采购申请"},
                ],
                "rows": [
                    {
                        "orderNo": order_no,
                        "status": status_text,
                        "supplier": partner,
                        "requestNo": request_no or "-",
                    }
                ],
            }
        )
        if include_details and details:
            sections.append(
                {
                    "title": f"订单明细（{len(details)}项）",
                    "columns": [
                        {"key": "name", "label": "名称"},
                        {"key": "specification", "label": "规格"},
                        {"key": "quantity", "label": "数量"},
                        {"key": "materialNo", "label": "物料号"},
                    ],
                    "rows": [self._procurement_detail_widget_row(detail) for detail in details[:12]],
                    "total": len(details),
                    "truncated": len(details) > 12,
                }
            )
        if include_delivery and delivery_plans:
            sections.append(
                {
                    "title": f"送货记录（{len(delivery_plans)}条）",
                    "columns": [
                        {"key": "no", "label": "送货单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self._procurement_status_widget_row(
                            row,
                            no_keys=("deliveryNo", "deliveryPlanNo", "orderNo", "id"),
                            status_keys=("status", "planStatus", "deliveryStatus"),
                        )
                        for row in delivery_plans[:8]
                    ],
                    "total": len(delivery_plans),
                    "truncated": len(delivery_plans) > 8,
                }
            )
        if include_arrivals and arrivals:
            sections.append(
                {
                    "title": f"到货记录（{len(arrivals)}条）",
                    "columns": [
                        {"key": "no", "label": "到货单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self._procurement_status_widget_row(
                            row,
                            no_keys=("arrivalNo", "deliveryNo", "orderNo", "id"),
                            status_keys=("status", "arrivalStatus"),
                        )
                        for row in arrivals[:8]
                    ],
                    "total": len(arrivals),
                    "truncated": len(arrivals) > 8,
                }
            )
        if include_inbounds and inbounds:
            sections.append(
                {
                    "title": f"入库记录（{len(inbounds)}条）",
                    "columns": [
                        {"key": "no", "label": "入库单"},
                        {"key": "status", "label": "状态"},
                        {"key": "quantity", "label": "数量"},
                    ],
                    "rows": [
                        self._procurement_status_widget_row(
                            row,
                            no_keys=("inboundNo", "orderNo", "id"),
                            status_keys=("status", "inboundStatus"),
                        )
                        for row in inbounds[:8]
                    ],
                    "total": len(inbounds),
                    "truncated": len(inbounds) > 8,
                }
            )

        stats = []
        if include_details:
            stats.append({"label": "明细", "value": len(details)})
        if include_delivery:
            stats.append({"label": "送货", "value": len(delivery_plans)})
        if include_arrivals:
            stats.append({"label": "到货", "value": len(arrivals)})
        if include_inbounds:
            stats.append({"label": "入库", "value": len(inbounds)})

        return {
            "id": f"procurement-order-{order_no}",
            "type": "procurement.order.detail",
            "title": str(order_no),
            "subtitle": f"{status_text} · {partner}",
            "badges": [status_text],
            "stats": stats,
            "sections": sections,
        }

    def _procurement_detail_widget_row(self, detail: dict[str, Any]) -> dict[str, Any]:
        quantity = self._first_non_empty(detail, "quantity", "qty")
        unit = self._first_non_empty(detail, "unit")
        return {
            "name": self._first_non_empty(
                detail,
                "materialName",
                "itemName",
                "partName",
                "name",
            )
            or "-",
            "specification": self._first_non_empty(detail, "specification", "spec", "model") or "-",
            "quantity": f"{quantity}{unit or ''}" if quantity not in (None, "") else "-",
            "materialNo": self._first_non_empty(detail, "materialNo", "itemCode", "code") or "-",
        }

    def _procurement_status_widget_row(
        self,
        row: dict[str, Any],
        *,
        no_keys: tuple[str, ...],
        status_keys: tuple[str, ...],
    ) -> dict[str, Any]:
        quantity = self._first_non_empty(row, "quantity", "qty", "plannedQuantity", "inboundQuantity")
        return {
            "no": self._first_non_empty(row, *no_keys) or "-",
            "status": self._first_non_empty(row, *status_keys) or "-",
            "quantity": quantity if quantity not in (None, "") else "-",
        }

    def _procurement_query_scope_text(self, query: str, filters: dict[str, Any]) -> str:
        if filters:
            return f"与“{query}”"
        return "当前用户可见范围内"

    def _procurement_query_intro(
        self,
        query: str,
        filters: dict[str, Any],
        orders: list[dict[str, Any]],
        dispatches: list[dict[str, Any]],
        total: Any,
    ) -> str:
        total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
        scope_text = self._procurement_query_scope_text(query, filters)
        if orders:
            suffix = (
                f"，先列出前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 张。"
                "订单较多，可以继续按状态筛选，例如查看交付中订单。"
                if total_count > PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT
                else "。"
            )
            return f"我查到{scope_text}有 {total_count} 张采购订单{suffix}"
        if dispatches:
            return f"我查到{scope_text}有 {len(dispatches)} 条供应商协同任务。"
        return f"我查到{scope_text}有相关采购记录。"

    def _purchase_order_status_text(self, status: Any) -> str:
        status_map = {
            0: "待确认",
            1: "已确认",
            2: "交付中",
            3: "已完成",
            4: "已取消",
            "0": "待确认",
            "1": "已确认",
            "2": "交付中",
            "3": "已完成",
            "4": "已取消",
        }
        return status_map.get(status, str(status or "未返回状态"))

    def _compact_order_details(self, details: list[dict[str, Any]]) -> str:
        sample = []
        for detail in details[:3]:
            name = self._first_non_empty(
                detail,
                "materialName",
                "itemName",
                "partName",
                "name",
            )
            spec = self._first_non_empty(detail, "specification", "spec", "model")
            quantity = self._first_non_empty(detail, "quantity", "qty")
            unit = self._first_non_empty(detail, "unit")
            quantity_text = f"{quantity}{unit or ''}" if quantity not in (None, "") else None
            sample.append(
                " / ".join(
                    str(value)
                    for value in (name, spec, quantity_text)
                    if value not in (None, "")
                )
            )
        detail_text = "；".join(item for item in sample if item) or "未返回"
        if len(details) > 3:
            return f"  明细共 {len(details)} 项，先看 3 项：{detail_text}。"
        return f"  明细：{detail_text}。"

    def _supplier_procurement_query_message(
        self,
        *,
        query: str,
        orders: list[dict[str, Any]],
        total: Any,
        errors: list[dict[str, Any]],
    ) -> str:
        if not orders:
            message = "当前没有查到待交付完成的订单。"
            if errors:
                message += f" 部分接口返回异常：{self._compact_status_errors(errors)}。"
            return message

        total_count = total if isinstance(total, int) and total >= len(orders) else len(orders)
        lines = [f"当前有 {total_count} 个订单待交付完成。"]
        for order in orders[:PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT]:
            order_no = self._first_non_empty(order, "orderNo", "purchaseOrderNo") or "未返回订单号"
            delivery_status = (
                self._first_non_empty(order, "deliveryStatus", "delivery_status")
                or "未返回交货状态"
            )
            remaining = self._first_non_empty(
                order,
                "remainingQuantity",
                "unfinishedQuantity",
                "remainingQty",
                "unfinishedQty",
            )
            expected_date = self._first_non_empty(order, "expectedDate", "expectedDeliveryDate")
            fragments = [f"- {order_no}：{delivery_status}"]
            if remaining not in (None, ""):
                fragments.append(f"剩余未完成数量 {remaining}")
            if expected_date not in (None, ""):
                fragments.append(f"预计交期 {expected_date}")
            lines.append("；".join(fragments) + "。")
            details = self._list_dicts(order.get("details"))
            if details:
                lines.append("  物料发货状态：")
                for detail in details[:5]:
                    material = (
                        self._first_non_empty(detail, "materialName", "partName", "name")
                        or "未返回物料"
                    )
                    material_no = self._first_non_empty(detail, "materialNo", "partNo")
                    detail_status = (
                        self._first_non_empty(detail, "deliveryStatus", "delivery_status")
                        or "未返回发货状态"
                    )
                    quantity = self._first_non_empty(detail, "quantity", "qty")
                    delivered = self._first_non_empty(detail, "deliveredQuantity", "deliveredQty")
                    detail_remaining = self._first_non_empty(
                        detail,
                        "remainingQuantity",
                        "unfinishedQuantity",
                        "remainingQty",
                        "unfinishedQty",
                    )
                    detail_fragments = [f"  - {material}"]
                    if material_no not in (None, ""):
                        detail_fragments.append(f"编号 {material_no}")
                    detail_fragments.append(detail_status)
                    if quantity not in (None, ""):
                        detail_fragments.append(f"订单数量 {quantity}")
                    if delivered not in (None, ""):
                        detail_fragments.append(f"已发货 {delivered}")
                    if detail_remaining not in (None, ""):
                        detail_fragments.append(f"未发货 {detail_remaining}")
                    lines.append("；".join(detail_fragments) + "。")
        displayed_count = min(len(orders), PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT)
        if total_count > displayed_count:
            lines.append(
                f"仅展示前 {PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT} 个待交付完成的订单，"
                "可以继续按状态或订单号筛选。"
            )
        if errors:
            lines.append(f"部分接口返回异常：{self._compact_status_errors(errors)}。")
        return "\n".join(lines)

    def _is_supplier_query_result(self, result: dict[str, Any]) -> bool:
        scope = result.get("scope") if isinstance(result.get("scope"), dict) else {}
        viewer_role = str(result.get("viewerRole") or "").strip().lower()
        return scope.get("type") == "supplier" or viewer_role == "supplier"

    def _compact_status_rows(self, rows: list[dict[str, Any]]) -> str:
        fragments = []
        for row in rows[:3]:
            identifier = self._first_non_empty(
                row,
                "deliveryNo",
                "inboundNo",
                "orderNo",
                "purchaseOrderNo",
                "id",
            )
            status = self._first_non_empty(
                row,
                "status",
                "arrivalStatus",
                "planStatus",
                "inboundStatus",
            )
            fragments.append(
                " / ".join(str(value) for value in (identifier, status) if value not in (None, ""))
            )
        return "；".join(item for item in fragments if item) or "未返回"

    def _compact_status_errors(self, errors: list[dict[str, Any]]) -> str:
        return "；".join(
            str(error.get("step") or error.get("error") or error) for error in errors[:3]
        )

    def _first_non_empty(self, source: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                return value
        return None

    def _procurement_receive_site_options(self, value: str) -> list[dict[str, Any]]:
        try:
            parsed = json.loads(value) if value.strip() else []
        except json.JSONDecodeError:
            return DEFAULT_RECEIVE_SITE_OPTIONS
        if not isinstance(parsed, list):
            return DEFAULT_RECEIVE_SITE_OPTIONS
        options = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            site_name = item.get("receiveSiteName")
            if not site_name:
                continue
            options.append(
                {
                    key: site_value
                    for key, site_value in {
                        "receiveSiteId": item.get("receiveSiteId"),
                        "receiveSiteName": site_name,
                        "receiveSiteType": item.get("receiveSiteType"),
                        "receiveAddressSnapshot": item.get("receiveAddressSnapshot")
                        or item.get("addressSnapshot"),
                    }.items()
                    if site_value not in (None, "")
                }
            )
        return options or DEFAULT_RECEIVE_SITE_OPTIONS

    def _supplier_range_from_content(self, content: str) -> tuple[int | None, int | None]:
        normalized = content.replace("－", "-").replace("—", "-")
        range_match = re.search(
            r"(?:供应商|supplier)?\s*(?:第)?\s*(\d+)\s*(?:-|~|到|至)\s*(\d+)",
            normalized,
            flags=re.I,
        )
        if range_match:
            start = int(range_match.group(1))
            end = int(range_match.group(2))
            return (min(start, end), max(start, end))
        count_match = re.search(r"(?:前|first)?\s*(\d+)\s*(?:个)?\s*供应商", normalized, flags=re.I)
        if count_match:
            return (1, int(count_match.group(1)))
        return (None, None)

    def _supplier_category_from_content(self, content: str) -> str | None:
        categories = []
        if re.search(r"钢料|钢材", content):
            categories.append("钢料")
        if re.search(r"五金", content):
            categories.append("五金")
        unique = list(dict.fromkeys(categories))
        return unique[0] if len(unique) == 1 else None

    def _next_turn_id(self, snapshot: SessionSnapshot) -> int:
        messages = snapshot.state.get("messages")
        if not isinstance(messages, list):
            return 1
        return sum(
            1
            for message in messages
            if isinstance(message, dict) and message.get("role") == "user"
        )
