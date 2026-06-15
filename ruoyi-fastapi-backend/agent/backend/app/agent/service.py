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
from datetime import datetime, timezone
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
    role_profile_payload,
    role_state_payload,
)
from backend.app.agent.skills import (
    available_skill_tools,
    build_skill_router_system_prompt,
    read_procurement_approval_context,
    read_purchase_approval_context,
    run_erp_context_skill,
    run_account_permission_query_skill,
    run_outsource_query_skill,
    run_part_status_query_skill,
    run_procurement_approval_action,
    run_procurement_approval_query,
    run_procurement_action_skill,
    run_procurement_query_skill,
    run_purchase_approval_action,
    run_purchase_approval_query,
    run_warehouse_query_skill,
    warehouse_list_result,
)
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
PART_STATUS_MOLD_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{6}-P\d+(?![A-Za-z0-9_.-])",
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
    r"(?<![A-Za-z0-9_.-])[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)+(?![A-Za-z0-9_.-])",
    re.I,
)
PART_STATUS_PART_CODE_EXCLUSIONS = {"PO", "PR", "WO", "ERP"}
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
WAREHOUSE_LIST_KEYWORDS = (
    "有哪些仓库",
    "哪些仓库",
    "仓库列表",
    "都有哪些库",
    "有什么仓库",
    "有哪些库",
    "哪些库",
    "当前有哪些库",
    "当前可查哪些库",
    "可查哪些库",
)
WAREHOUSE_MOLD_QUERY_KEYWORDS = ("模具号", "模号", "哪些模具", "哪些模号", "有哪些模具")
WAREHOUSE_PART_QUERY_KEYWORDS = ("零件", "明细", "有什么", "有哪些", "库存")
WAREHOUSE_ITEM_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?=[A-Za-z0-9_.-]*\d)[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*(?![A-Za-z0-9_.-])",
    re.I,
)
WAREHOUSE_ITEM_CODE_EXCLUSIONS = {"ERP", "PO", "PR", "WO"}
PART_STATUS_QUERY_KEYWORDS = (
    "零件状态",
    "零件进度",
    "当前状态",
    "到哪",
    "到哪里",
    "是否入库",
    "是否发货",
    "待开工",
    "进度",
)
ACCOUNT_PERMISSION_QUERY_KEYWORDS = (
    "权限",
    "角色",
    "菜单",
    "授权",
    "账号",
    "账户",
    "不能查",
    "查不了",
    "没有权限",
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
    "不要把内部 skills、数据域或可查询表描述成用户可见的“库”；"
    "用户问“有哪些库/当前有哪些库”时，“库”默认指 ERP 仓库库存里的仓库。"
    "采购写操作必须使用 ERP 当前登录态和真实业务 ID，由 ERP 服务端再次鉴权。"
    "如果用户只表达模糊意图但没有业务卡片或真实 ID，直接说明需要补充什么。"
    "当信息不足时，直接说明需要用户补充什么。"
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
            content=(display_content.strip() if display_content and display_content.strip() else clean_content),
            trace_id=trace_id,
            event_type="message.user.created",
            attachments=attachments or [],
        )
        snapshot = await self.session_state.get_session(session_id)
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
            return await self._query_outsource_status(
                snapshot=snapshot,
                trace_id=trace_id,
                content=clean_content,
                bearer_token=bearer_token,
                routed_query=skill_decision.query,
                routed_payload=skill_decision.payload or {},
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
                finder = self.session_state.find_supplier_resident_sessions_by_partner_id
                residents.extend(
                    await finder(partner_id),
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
                    order_messages
                    if order_already_recorded
                    else [*order_messages, order_message]
                )
                updated_order_session = await self.session_state.patch_state(
                    str(order_session.id),
                    {
                        "status": "supplier_order_followup_active",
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

    async def _query_warehouse_inventory(
        self,
        *,
        snapshot: SessionSnapshot,
        trace_id: str,
        content: str,
        bearer_token: str | None,
        skill_name: str,
        payload: dict[str, Any],
    ) -> AgentMessageResponse:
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
        context_patch = self._warehouse_query_context_patch(result)
        if context_patch:
            await self.session_state.patch_state(str(snapshot.id), context_patch)
            snapshot = SessionSnapshot(
                id=snapshot.id,
                user_id=snapshot.user_id,
                title=snapshot.title,
                state={**snapshot.state, **context_patch},
            )
        await self._publish(
            "workflow.warehouse.query.completed",
            snapshot=snapshot,
            trace_id=trace_id,
            payload=result,
        )
        return await self._warehouse_query_response(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"warehouse.query.{result.get('intent') or skill_name}",
            result=result,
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
        mold_no = (
            str(payload.get("moldNo") or payload.get("mold_no") or "").strip()
            or self._extract_part_status_mold_no(content)
        )
        part_no = (
            str(payload.get("partNo") or payload.get("part_no") or "").strip()
            or self._extract_part_status_part_no(content)
        )
        project_no = (
            str(payload.get("projectNo") or payload.get("project_no") or "").strip()
            or self._extract_part_status_project_no(content)
        )
        missing = []
        if not mold_no:
            missing.append("模具号")
        if not part_no:
            missing.append("零件号")
        if missing:
            return await self._assistant_only(
                snapshot=snapshot,
                trace_id=trace_id,
                decision="part_status.query.missing_required",
                assistant_message=f"查询零件状态需要补充{'和'.join(missing)}。",
                status=str(snapshot.state.get("status") or "created"),
            )

        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.part_status.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"moldNo": mold_no, "partNo": part_no, "projectNo": project_no},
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
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"part_status.query.{result.get('status') or 'ok'}",
            assistant_message=self._part_status_query_message(result),
            status=str(snapshot.state.get("status") or "created"),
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
        return await self._assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision=f"account.permission.{result.get('status') or 'ok'}",
            assistant_message=self._account_permission_message(result),
            status=str(snapshot.state.get("status") or "created"),
        )

    async def _query_outsource_status(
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
        query = (routed_query or "").strip() or self._extract_outsource_query(content)

        settings = get_settings()
        workflow_token = self._procurement_token(bearer_token, settings.procurement_token)
        await self._publish(
            "workflow.outsource.query.started",
            snapshot=snapshot,
            trace_id=trace_id,
            payload={"query": query, "payload": structured_payload},
        )
        result = await asyncio.to_thread(
            run_outsource_query_skill,
            base_url=settings.procurement_base_url.strip(),
            token=workflow_token,
            question=content,
            query=query,
            intent=str(structured_payload.get("intent") or "") or None,
            filters=structured_filters,
            timeout=settings.llm_timeout_seconds,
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

    def _warehouse_query_context_patch(self, result: dict[str, Any]) -> dict[str, Any]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return {}
        context = {
            "intent": str(result.get("intent") or ""),
            "warehouseName": self._normalize_warehouse_name(result.get("warehouseName")),
            "moldNo": str(result.get("moldNo") or "").strip(),
            "partNo": str(result.get("partNo") or "").strip(),
            "moldNos": [
                str(item).strip()
                for item in result.get("moldNos", [])
                if str(item or "").strip()
            ]
            if isinstance(result.get("moldNos"), list)
            else [],
            "updatedAt": datetime.now(UTC).isoformat(),
        }
        return {"warehouse_query_context": context}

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

        part_status_preemptive = self._preemptive_part_status_skill_route(content)
        if part_status_preemptive.skill_name:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": part_status_preemptive.source,
                    "skillName": part_status_preemptive.skill_name,
                    "query": part_status_preemptive.query,
                },
            )
            return part_status_preemptive

        preemptive = self._preemptive_warehouse_skill_route(
            content,
            snapshot=snapshot,
            actor_role=actor_role,
        )
        if preemptive.skill_name:
            await self._publish(
                "workflow.skill.routing.completed",
                snapshot=snapshot,
                trace_id=trace_id,
                payload={
                    "source": preemptive.source,
                    "skillName": preemptive.skill_name,
                    "query": preemptive.query,
                },
            )
            return preemptive

        if self.llm is None:
            return self._fallback_skill_route(content, reason="llm_not_configured")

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
        try:
            parse_result, ai_check_result = await asyncio.to_thread(
                self._parse_and_check_design_import,
                base_url=settings.procurement_base_url.strip(),
                token=token,
                file_path=file_path,
                sheet_type=sheet_type,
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
            sheet_type=sheet_type,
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

    def _design_import_message(self, state: dict[str, Any]) -> str:
        errors = self._list_any(state.get("errors"))
        file_name = self._design_import_display_filename(state)
        if state.get("canImport"):
            return f"设计文件 {file_name} 已解析完成，可提交采购申请。"
        duplicate_request_no = self._duplicate_design_upload_request_no(errors)
        if duplicate_request_no:
            return (
                f"设计文件 {file_name} 检测到重复上传，"
                f"已存在采购申请：{duplicate_request_no}，请勿重复提交。"
            )
        error_text = "；".join(str(error) for error in errors[:3])
        suffix = f"：{error_text}" if error_text else ""
        return f"设计文件 {file_name} 已解析，但存在 {len(errors)} 个异常{suffix}。请修正后再上传。"

    def _duplicate_design_upload_request_no(self, errors: list[Any]) -> str | None:
        for error in errors:
            text = str(error)
            if "duplicate upload" not in text.lower():
                continue
            match = re.search(r"\bPR[A-Za-z0-9_.-]+\b", text)
            return match.group(0) if match else "-"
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
        if not skill_name or skill_name == "warehouse_list":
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
        return build_agent_system_prompt(
            base_prompt=GENERAL_CHAT_SYSTEM_PROMPT,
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
                filters = arguments.get("filters")
                return SkillRoutingDecision(
                    skill_name="outsource_query",
                    query=query,
                    payload={
                        "intent": str(arguments.get("intent") or "").strip(),
                        "filters": filters if isinstance(filters, dict) else {},
                    },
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
                warehouse_name = self._normalize_warehouse_name(
                    arguments.get("warehouseName") or arguments.get("warehouse_name")
                )
                mold_no = str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip()
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=" ".join(part for part in (warehouse_name, mold_no) if part),
                    payload={"intent": intent, "warehouseName": warehouse_name, "moldNo": mold_no},
                    source="llm",
                )
            if name == "part_status_query":
                mold_no = str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip()
                part_no = str(arguments.get("partNo") or arguments.get("part_no") or "").strip()
                project_no = str(arguments.get("projectNo") or arguments.get("project_no") or "").strip()
                return SkillRoutingDecision(
                    skill_name="part_status_query",
                    query=" ".join(part for part in (mold_no, part_no) if part),
                    payload={"moldNo": mold_no, "partNo": part_no, "projectNo": project_no},
                    source="llm",
                )
            if name == "account_permission_query":
                return SkillRoutingDecision(
                    skill_name="account_permission_query",
                    query=str(arguments.get("question") or content).strip(),
                    payload={
                        "intent": str(arguments.get("intent") or "diagnose").strip(),
                        "targetUserId": arguments.get("targetUserId") or arguments.get("target_user_id"),
                        "roleIds": arguments.get("roleIds") or arguments.get("role_ids"),
                        "roleId": arguments.get("roleId") or arguments.get("role_id"),
                        "menuIds": arguments.get("menuIds") or arguments.get("menu_ids"),
                    },
                    source="llm",
                )
            if name in {"warehouse_mold_query", "warehouse_part_query"}:
                warehouse_name = self._normalize_warehouse_name(
                    arguments.get("warehouseName") or arguments.get("warehouse_name")
                )
                mold_no = str(arguments.get("moldNo") or arguments.get("mold_no") or "").strip()
                return SkillRoutingDecision(
                    skill_name="warehouse_query",
                    query=" ".join(part for part in (warehouse_name, mold_no) if part),
                    payload={
                        "intent": "list_molds" if name == "warehouse_mold_query" else "list_parts",
                        "warehouseName": warehouse_name,
                        "moldNo": mold_no,
                    },
                    source="llm",
                )
        return SkillRoutingDecision(source="llm")

    def _fallback_skill_route(self, content: str, *, reason: str) -> SkillRoutingDecision:
        explicit_action = self._explicit_procurement_followup_action_route(content)
        if explicit_action.skill_name:
            explicit_action.error = reason
            return explicit_action
        account_decision = self._fallback_account_permission_skill_route(content, reason=reason)
        if account_decision.skill_name:
            return account_decision
        part_status_decision = self._fallback_part_status_skill_route(content, reason=reason)
        if part_status_decision.skill_name:
            return part_status_decision
        warehouse_decision = self._fallback_warehouse_skill_route(content, reason=reason)
        if warehouse_decision.skill_name:
            return warehouse_decision
        if self._fallback_has_outsource_query_intent(content):
            return SkillRoutingDecision(
                skill_name="outsource_query",
                query=self._extract_outsource_query(content),
                source="fallback",
                error=reason,
            )
        if self._fallback_has_procurement_query_intent(content):
            return SkillRoutingDecision(
                skill_name="procurement_query",
                query=self._extract_procurement_query(content),
                source="fallback",
                error=reason,
            )
        return SkillRoutingDecision(source="fallback", error=reason)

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
        allowed_actions = {"send_inquiry", "report_exception"}
        allowed_event_types = {"followup_inquiry_sent", "followup_exception"}
        if action not in allowed_actions and event_type not in allowed_event_types:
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

    def _fallback_warehouse_skill_route(self, content: str, *, reason: str) -> SkillRoutingDecision:
        if self._is_warehouse_list_question(content):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                payload={"intent": "list_warehouses", "warehouseName": "", "moldNo": ""},
                source="fallback",
                error=reason,
            )
        warehouse_name = self._extract_warehouse_name(content)
        mold_no = self._extract_warehouse_mold_no(content)
        if not warehouse_name and not (mold_no and self._warehouse_part_query_requested(content)):
            return SkillRoutingDecision(source="fallback", error=reason)
        if self._warehouse_mold_query_requested(content):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=warehouse_name,
                payload={"intent": "list_molds", "warehouseName": warehouse_name, "moldNo": ""},
                source="fallback",
                error=reason,
            )
        if warehouse_name == "闲置库" or self._warehouse_part_query_requested(content) or mold_no:
            part_no = self._extract_warehouse_item_code(content)
            payload = {"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no}
            if part_no:
                payload["partNo"] = part_no
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (warehouse_name, mold_no, part_no) if part),
                payload=payload,
                source="fallback",
                error=reason,
        )
        return SkillRoutingDecision(source="fallback", error=reason)

    def _preemptive_part_status_skill_route(self, content: str) -> SkillRoutingDecision:
        if self._extract_warehouse_name(content):
            return SkillRoutingDecision(source="preemptive")
        part_no = self._extract_warehouse_item_code(content)
        if self._should_query_warehouse_across_all(content, part_no):
            return SkillRoutingDecision(source="preemptive")
        decision = self._fallback_part_status_skill_route(content, reason="preemptive")
        if decision.skill_name:
            decision.source = "preemptive"
        return decision

    def _preemptive_warehouse_skill_route(
        self,
        content: str,
        *,
        snapshot: SessionSnapshot,
        actor_role: str | None,
    ) -> SkillRoutingDecision:
        if not self._can_use_warehouse_query(snapshot, actor_role):
            return SkillRoutingDecision(source="preemptive")
        if self._is_warehouse_list_question(content):
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                payload={"intent": "list_warehouses", "warehouseName": "", "moldNo": ""},
                source="preemptive",
            )
        mold_no = self._extract_warehouse_mold_no(content)
        part_no = self._extract_warehouse_item_code(content)
        warehouse_name = self._extract_warehouse_name(content)
        if not warehouse_name and not self._should_query_warehouse_across_all(content, part_no):
            warehouse_name = self._last_warehouse_query_warehouse(snapshot)
        if mold_no and self._warehouse_part_query_requested(content):
            payload = {"intent": "list_parts", "warehouseName": warehouse_name, "moldNo": mold_no}
            if part_no:
                payload["partNo"] = part_no
            return SkillRoutingDecision(
                skill_name="warehouse_query",
                query=" ".join(part for part in (warehouse_name, mold_no, part_no) if part),
                payload=payload,
                source="preemptive",
            )
        return SkillRoutingDecision(source="preemptive")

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
    ) -> SkillRoutingDecision:
        if not self._part_status_query_requested(content):
            return SkillRoutingDecision(source="fallback", error=reason)
        mold_no = self._extract_part_status_mold_no(content)
        part_no = self._extract_part_status_part_no(content)
        return SkillRoutingDecision(
            skill_name="part_status_query",
            query=" ".join(part for part in (mold_no, part_no) if part),
            payload={
                "moldNo": mold_no,
                "partNo": part_no,
                "projectNo": self._extract_part_status_project_no(content),
            },
            source="fallback",
            error=reason,
        )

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
        for name in WAREHOUSE_NAMES:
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

    def _last_warehouse_query_warehouse(self, snapshot: SessionSnapshot) -> str:
        context = snapshot.state.get("warehouse_query_context")
        if not isinstance(context, dict):
            return ""
        return self._normalize_warehouse_name(context.get("warehouseName"))

    def _extract_warehouse_mold_no(self, content: str) -> str:
        match = WAREHOUSE_MOLD_CODE_RE.search(content)
        return match.group(0) if match else ""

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

    def _should_query_warehouse_across_all(self, content: str, part_no: str) -> bool:
        if not part_no:
            return False
        normalized = part_no.upper()
        if "-" not in normalized and "_" not in normalized and re.fullmatch(r"[A-Z]{1,8}\d{3,}", normalized):
            return True
        return "库存" in content or "入库" in content or "仓库" in content or "库" in content

    def _warehouse_mold_query_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_MOLD_QUERY_KEYWORDS)

    def _warehouse_part_query_requested(self, content: str) -> bool:
        return any(keyword in content for keyword in WAREHOUSE_PART_QUERY_KEYWORDS)

    def _part_status_query_requested(self, content: str) -> bool:
        has_part_context = (
            bool(self._extract_part_status_mold_no(content))
            or bool(self._extract_part_status_part_no(content))
            or "零件" in content
        )
        if not has_part_context:
            return False
        return any(keyword in content for keyword in PART_STATUS_QUERY_KEYWORDS)

    def _extract_part_status_mold_no(self, content: str) -> str:
        match = PART_STATUS_MOLD_CODE_RE.search(content)
        return match.group(0).upper() if match else ""

    def _extract_part_status_part_no(self, content: str) -> str:
        candidates = self._extract_part_status_part_candidates(content)
        return candidates[0] if len(candidates) == 1 else ""

    def _extract_part_status_part_candidates(self, content: str) -> list[str]:
        masked = PART_STATUS_MOLD_CODE_RE.sub(lambda match: " " * len(match.group(0)), content)
        candidates: list[str] = []
        for pattern, group_index in (
            (PART_STATUS_EXPLICIT_PART_RE, 1),
            (PART_STATUS_TRAILING_PART_RE, 1),
            (PART_STATUS_PART_CODE_RE, 0),
        ):
            for match in pattern.finditer(masked):
                candidate = self._normalize_part_status_part_candidate(match.group(group_index))
                if self._is_part_status_part_candidate(candidate) and candidate not in candidates:
                    candidates.append(candidate)
        return candidates

    def _extract_part_status_project_no(self, content: str) -> str:
        match = re.search(r"(?:项目号|项目|project)\s*[:：]?\s*([A-Za-z0-9_.-]{2,})", content, re.I)
        return match.group(1).strip() if match else ""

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
        return value.strip().strip("，,。；;：:()（）[]【】").upper()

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
            role_key in WAREHOUSE_ROLE_KEYS
            or "仓库" in role_label
            or "仓储" in role_label
            or normalized_actor in {"admin", "dev"}
            or normalized_actor in WAREHOUSE_ROLE_KEYS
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

    def _part_status_query_message(self, result: dict[str, Any]) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return str(result.get("message") or "零件状态查询失败。")
        query = result.get("query") if isinstance(result.get("query"), dict) else {}
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        part = result.get("part") if isinstance(result.get("part"), dict) else {}
        current_status = result.get("currentStatus") if isinstance(result.get("currentStatus"), dict) else {}
        quantity_summary = result.get("quantitySummary") if isinstance(result.get("quantitySummary"), dict) else {}
        source_rows = self._list_dicts(result.get("sourceRows"))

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
        text = str(int(number)) if number.is_integer() else str(round(number, 3))
        return f"{text}{unit or ''}"

    def _account_permission_message(self, result: dict[str, Any]) -> str:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "pending_confirmation"}:
            return str(result.get("message") or "账户权限诊断失败。")
        if status == "pending_confirmation":
            pending = result.get("pendingChange") if isinstance(result.get("pendingChange"), dict) else {}
            operation = str(pending.get("operation") or result.get("intent") or "")
            if operation == "assign_user_roles":
                return (
                    "已生成用户角色分配预览。"
                    f"用户 ID：{pending.get('targetUserId') or '-'}；"
                    f"调整前角色：{pending.get('beforeRoleIds') or []}；"
                    f"调整后角色：{pending.get('afterRoleIds') or []}。"
                )
            if operation == "update_role_menus":
                return (
                    "已生成角色菜单权限预览。"
                    f"角色 ID：{pending.get('roleId') or '-'}；"
                    f"调整前菜单数：{len(pending.get('beforeMenuIds') or [])}；"
                    f"调整后菜单数：{len(pending.get('afterMenuIds') or [])}。"
                )
            return str(result.get("message") or "已生成权限变更预览。")
        diagnostics = result.get("diagnostics") if isinstance(result.get("diagnostics"), dict) else {}
        role_keys = diagnostics.get("roleKeys") if isinstance(diagnostics.get("roleKeys"), list) else []
        permissions = diagnostics.get("permissions") if isinstance(diagnostics.get("permissions"), list) else []
        return (
            "已读取当前 ERP 账号权限诊断。"
            f"角色：{('、'.join(str(item) for item in role_keys) or '未返回')}；"
            f"权限数：{len(permissions)}；"
            f"仓库查询：{'有' if diagnostics.get('hasWarehouseQuery') else '无'}；"
            f"零件状态查询：{'有' if diagnostics.get('hasPartStatusQuery') else '无'}。"
        )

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
            if total_count <= 0:
                return f"当前可查仓库中暂未查到模具号 {mold_no}。"
            return f"模具号 {mold_no} 共匹配到 {total_count} 个仓库，已放到下方表格。"
        if total_count <= 0:
            if warehouse_name == "闲置库":
                return "闲置库暂未查到零件记录。"
            scope = f"{warehouse_name} {mold_no}".strip() if warehouse_name else f"当前可查仓库中 {mold_no}"
            return f"{scope} 暂未查到零件记录。"
        if warehouse_name == "闲置库":
            return f"闲置库共查到 {total_count} 条零件记录，已放到下方表格。"
        scope = f"{warehouse_name} {mold_no}".strip() if warehouse_name else f"当前可查仓库中 {mold_no}"
        return f"{scope} 下共查到 {total_count} 条零件记录，已放到下方表格。"

    def _warehouse_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        if str(result.get("status") or "ok") not in {"ok", "partial"}:
            return []
        intent = str(result.get("intent") or "")
        warehouse_name = str(result.get("warehouseName") or "").strip()
        total = result.get("total") if isinstance(result.get("total"), int) else 0
        if intent == "list_warehouses":
            return []
        return [
            {
                "id": f"warehouse-query-{intent or 'inventory'}",
                "title": "读取仓库库存数据",
                "description": f"查询范围：{warehouse_name or '当前可查仓库'}；结果 {total} 条。",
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
        part_no = str(result.get("partNo") or "").strip()
        total = result.get("total")
        total_count = total if isinstance(total, int) else len(rows)
        section_title = {
            "list_warehouses": "仓库列表",
            "list_molds": "模具号列表",
            "list_parts": "零件明细",
            "find_mold_warehouses": "所在仓库",
        }.get(intent, "查询结果")
        title = "可查询仓库" if intent == "list_warehouses" else warehouse_name or "仓库库存查询"
        if intent == "list_parts" and mold_no:
            title = f"{warehouse_name} {mold_no} {part_no}".strip()
        stat_label = "仓库" if intent == "list_warehouses" else "记录"
        section_unit = "个" if intent == "list_warehouses" else "条"
        return [
            {
                "id": f"warehouse-{intent or 'query'}-{warehouse_name or 'all'}-{mold_no or 'none'}",
                "type": "warehouse.inventory.query",
                "title": title,
                "subtitle": "ERP 实时只读查询",
                "badges": ["只读", warehouse_name] if warehouse_name else ["只读"],
                "stats": [{"label": stat_label, "value": total_count}],
                "sections": [
                    {
                        "title": section_title,
                        "columns": columns,
                        "rows": rows,
                        "total": total_count,
                        "unit": section_unit,
                        "truncated": False,
                        "emptyText": "暂无数据",
                    }
                ],
            }
        ]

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
            summary = "；".join(facts) if facts else f"记录 {total_count} 条"
            return f"已查到“{query}”相关委外数据：{summary}。详情已整理到下方委外卡片。"

        lines = [f"已查到“{query}”相关委外数据，共 {total_count} 条。"]
        if projects:
            lines.append("委外项目：")
            for project in projects[:5]:
                project_no = self._first_non_empty(project, "projectNo", "project_no") or "未返回项目号"
                name = self._first_non_empty(project, "name", "projectName") or "未返回名称"
                status_text = self._first_non_empty(project, "statusLabel", "status") or "未返回状态"
                lines.append(f"- {project_no}：{name}；状态 {status_text}。")
        if orders:
            lines.append("委外工单：")
            for order in orders[:5]:
                order_no = self._first_non_empty(order, "orderNo", "order_no") or "未返回委外单号"
                part = self._first_non_empty(order, "partName", "partNo", "part_name") or "未返回零件"
                supplier = self._first_non_empty(order, "supplierName", "supplier_name") or "未返回加工方"
                status_text = self._first_non_empty(order, "statusLabel", "status") or "未返回状态"
                lines.append(f"- {order_no}：{part}；加工方 {supplier}；状态 {status_text}。")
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
        return "\n".join(lines)

    def _outsource_query_ui_actions(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        status = str(result.get("status") or "ok")
        if status not in {"ok", "partial"}:
            return []
        orders = self._list_dicts(result.get("orders"))
        batches = self._list_dicts(result.get("batches"))
        projects = self._list_dicts(result.get("projects"))
        suppliers = self._list_dicts(result.get("suppliers"))
        action_count = len(orders) + len(batches) + len(projects) + len(suppliers)
        if action_count == 0:
            return []
        return [
            {
                "id": "outsource-query-read",
                "title": "读取委外查询结果",
                "description": (
                    f"委外项目 {len(projects)} 个；工单 {len(orders)} 张；"
                    f"批次 {len(batches)} 个；候选加工商 {len(suppliers)} 家。"
                ),
                "actionType": "outsource.query.read",
                "riskLevel": "low",
            }
        ]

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
                        ("name", "项目名称"),
                        ("moldNos", "模号"),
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
                        ("orderNo", "委外单号"),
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
        if not sections:
            return []
        total = result.get("total")
        total_count = total if isinstance(total, int) else sum(len(section["rows"]) for section in sections)
        return [
            {
                "id": f"outsource-query-{result.get('intent') or 'read'}",
                "type": "outsource.management.query",
                "title": str(result.get("query") or "委外查询"),
                "subtitle": "ERP 实时只读查询",
                "badges": ["只读", "委外主管"],
                "stats": [
                    {"label": "项目", "value": len(projects)},
                    {"label": "工单", "value": len(orders)},
                    {"label": "批次", "value": len(batches)},
                    {"label": "加工商", "value": len(suppliers)},
                ],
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
            response = result.get("response") if isinstance(result.get("response"), dict) else {}
            if skill_name == "followup_status":
                followup_message = self._procurement_followup_action_message(result, response)
                if followup_message:
                    return followup_message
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

    def _procurement_followup_action_message(
        self,
        result: dict[str, Any],
        response: dict[str, Any],
    ) -> str | None:
        request = result.get("request") if isinstance(result.get("request"), dict) else {}
        event_type = (
            self._first_text(request, ("eventType", "event_type"))
            or self._first_text(response, ("eventType", "event_type"))
            or ""
        ).strip()
        action = (self._first_text(request, ("action", "actionType", "action_type")) or "").strip()
        followup_status = (
            self._first_text(request, ("status", "followupStatus", "followup_status"))
            or ""
        ).strip()
        if self._is_followup_exception_reported(event_type, action, followup_status):
            supplier_name = self._first_text(
                request,
                ("supplierName", "supplier_name", "partnerName", "partner_name"),
            )
            order_no = self._first_text(
                request,
                ("orderNo", "purchaseOrderNo", "order_no", "purchase_order_no", "groupNo", "group_no"),
            )
            reason = self._first_text(request, ("reason", "message", "summary", "remark"))
            idempotency_key = result.get("idempotencyKey") or response.get("idempotencyKey")
            lines = ["收到异常上报，已反馈。"]
            if supplier_name or order_no:
                lines.append(
                    "反馈对象："
                    f"{f'供应商「{supplier_name}」' if supplier_name else '供应商'}"
                    f"{f'，订单 {order_no}' if order_no else ''}。"
                )
            if reason:
                lines.append(f"异常描述：{reason}")
            lines.append(f"ERP 已记录采购跟单异常，幂等键：{idempotency_key or '未返回'}。")
            return "\n".join(lines)
        if not self._is_followup_inquiry_sent(event_type, action, followup_status):
            return None

        supplier_name = self._first_text(
            request,
            ("supplierName", "supplier_name", "partnerName", "partner_name"),
        )
        order_no = self._first_text(
            request,
            ("orderNo", "purchaseOrderNo", "order_no", "purchase_order_no", "groupNo", "group_no"),
        )
        deadline = self._first_text(
            request,
            ("deadlineDate", "deadline", "requiredDeliveryDate", "expectedDate"),
        )
        inquiry_message = self._first_text(request, ("message", "summary", "remark"))
        idempotency_key = result.get("idempotencyKey") or response.get("idempotencyKey")
        duplicate = response.get("duplicate") is True

        supplier_text = f"供应商「{supplier_name}」" if supplier_name else "供应商"
        order_text = f"，订单 {order_no}" if order_no else ""
        if duplicate:
            lines = [f"此前已向{supplier_text}发送过同一跟单询问{order_text}，本次未重复新增。"]
        else:
            lines = [f"已向{supplier_text}发送跟单询问{order_text}。"]

        if inquiry_message:
            lines.append(f"询问内容：{inquiry_message}")
        elif deadline:
            lines.append(
                f"已要求确认能否按订单交期 {deadline} 交付，并反馈当前发货、入库和异常情况。"
            )

        reply_message = self._procurement_followup_reply_message(response, request)
        if reply_message:
            lines.append(reply_message)
        else:
            lines.append(
                "当前暂未收到供应商回复；待供应商回复后再判断能否按时交付、当前进度、风险和建议动作。"
            )
        lines.append(f"ERP 已记录采购动作 followup_status，幂等键：{idempotency_key or '未返回'}。")
        return "\n".join(lines)

    def _is_followup_inquiry_sent(self, event_type: str, action: str, status: str) -> bool:
        normalized_event = event_type.strip().lower()
        normalized_action = action.strip().lower()
        normalized_status = status.strip().lower()
        return (
            normalized_event == "followup_inquiry_sent"
            or normalized_action in {"send_inquiry", "send_followup_inquiry"}
            or normalized_status in {"sent", "inquiry_sent"}
        )

    def _is_followup_exception_reported(self, event_type: str, action: str, status: str) -> bool:
        normalized_event = event_type.strip().lower()
        normalized_action = action.strip().lower()
        normalized_status = status.strip().lower()
        return (
            normalized_event == "followup_exception"
            or normalized_action in {"report_exception", "exception_report"}
            or normalized_status in {"exception_reported", "exception", "reported"}
        )

    def _procurement_followup_reply_message(
        self,
        response: dict[str, Any],
        request: dict[str, Any],
    ) -> str | None:
        supplier_reply = response.get("supplierReply")
        reply = supplier_reply if isinstance(supplier_reply, dict) else None
        if reply is None and isinstance(response.get("reply"), dict):
            reply = response.get("reply")
        source = reply if isinstance(reply, dict) else response
        status = (
            self._first_text(source, ("status", "replyStatus", "followupStatus")) or ""
        ).strip().lower()
        if status in {"", "ok", "sent", "callback_received"}:
            return None

        delivery = self._first_text(
            source,
            ("deliveryDate", "expectedDeliveryDate", "requestedDeliveryDate", "deliveryDueAt"),
        )
        deadline = (
            self._first_text(source, ("deadlineDate", "deadline", "requiredDeliveryDate"))
            or self._first_text(request, ("deadlineDate", "deadline", "requiredDeliveryDate"))
        )
        if status == "accepted":
            deadline_text = f"，订单交期：{deadline}" if deadline else ""
            delivery_text = delivery or "未填写"
            on_time = source.get("onTime")
            if on_time is True:
                conclusion = "可按期交付"
            elif on_time is False:
                conclusion = "晚于订单交期"
            else:
                conclusion = "已确认可交付"
            return f"供应商已回复跟单，预计交期：{delivery_text}{deadline_text}，{conclusion}。"
        if status == "rejected":
            return "供应商已回复跟单：不能按当前订单交付。"
        if status in {"exception_reported", "followup_exception"}:
            reason = self._first_text(source, ("reason", "message", "remark")) or "未填写原因"
            requested_text = f"，建议交期：{delivery}" if delivery else ""
            return f"供应商已反馈交付异常，原因：{reason}{requested_text}。"
        return f"供应商已回复跟单，状态：{status}。"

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
