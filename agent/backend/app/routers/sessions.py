"""聊天和工作流会话的 CRUD 路由。"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from backend.app.agent.role_profiles import role_state_payload
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_agent_task_service,
    get_audit_log_writer,
    get_buyer_order_workflow,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_event_store,
    get_session_state_service,
    get_supplier_order_query,
    require_session_owner,
)
from backend.app.erp_identity import (
    RoleResidentProfile,
    role_resident_profile,
    role_resident_title,
)
from backend.app.events.schemas import StandardEvent
from backend.app.modules.approval.adapters.role_queue import resident_state_queue_items
from backend.app.modules.procurement.handlers import role_queue_summary, role_resident_sync
from backend.app.modules.procurement.handlers.buyer_order_workflow import BuyerOrderWorkflow
from backend.app.modules.procurement.handlers.supplier_order_query import SupplierOrderQuery
from backend.app.platform.sessions import role_access as session_role_access
from backend.app.platform.sessions import sidebar as session_sidebar
from backend.app.platform.tasks.role_queue import RoleQueueTaskItem
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.services import (
    AuditLogWriter,
    EventStore,
    SessionSnapshot,
    SessionStateService,
)
from backend.app.services.session_workspace import SessionWorkspace

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class CreateSessionBody(BaseModel):
    title: str | None = None
    supplierOrderId: str | None = None
    roleContextKey: str | None = None
    roleContextLabel: str | None = None
    roleContextTitle: str | None = None
    schedulingContext: dict[str, Any] | None = None


class SessionResponse(BaseModel):
    """返回给前端的可序列化会话状态。"""

    session_id: str
    user_id: str
    title: str | None
    state: dict[str, Any]
    createdAt: str | None = None
    updatedAt: str | None = None


class DeleteSessionResponse(BaseModel):
    session_id: str
    workspace_deleted: bool
    session_deleted: bool
    workspace_cleanup_error: str | None = None


class UpdateActiveRoleBody(BaseModel):
    activeRoleKey: str
    activeRoleLabel: str | None = None
    activeRoleTitle: str | None = None


class RoleQueueItem(BaseModel):
    id: str | None = None
    kind: str
    title: str
    subtitle: str | None = None


class RoleQueueSummaryResponse(BaseModel):
    roleKey: str
    label: str
    pendingCount: int
    hasPending: bool
    items: list[RoleQueueItem]


class SidebarSessionSummaryResponse(BaseModel):
    sessionId: str
    title: str
    roleResidentKey: str | None = None
    conversationKind: str
    hasUnread: bool = False
    updatedAt: str | None = None


def _role_queue_response_item(item: RoleQueueTaskItem) -> RoleQueueItem:
    return RoleQueueItem(
        id=item.id,
        kind=item.kind,
        title=item.title,
        subtitle=item.subtitle,
    )


def _session_response(snapshot: SessionSnapshot) -> SessionResponse:
    return SessionResponse(
        session_id=str(snapshot.id),
        user_id=str(snapshot.user_id),
        title=snapshot.title,
        state=snapshot.state,
        createdAt=snapshot.created_at.isoformat() if snapshot.created_at else None,
        updatedAt=snapshot.updated_at.isoformat() if snapshot.updated_at else None,
    )


def _sidebar_summary(snapshot: SessionSnapshot) -> SidebarSessionSummaryResponse:
    return SidebarSessionSummaryResponse(**session_sidebar.sidebar_summary_payload(snapshot))


@router.post("", response_model=SessionResponse)
async def create_session(
    body: CreateSessionBody,
    request: Request,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    supplier_order_query: Annotated[
        SupplierOrderQuery,
        Depends(get_supplier_order_query),
    ],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> SessionResponse:
    initial_state: dict[str, Any] = {"status": "created"}
    session_title = body.title or "新对话"
    supplier_order_id: str | None = None
    requested_role = ""
    is_supplier = (
        erp_user.is_supplier
        if erp_user is not None
        else current_user is not None and current_user.role == "supplier"
    )
    if is_supplier:
        if not body.supplierOrderId:
            raise HTTPException(status_code=400, detail="供应商新建会话前必须选择绑定订单。")
        if erp_user is not None and erp_user.is_supplier:
            supplier_order = await supplier_order_query.get_supplier_order_for_supplier(
                order_supplier_id=body.supplierOrderId,
                supplier_external_id=erp_user.partner_id_int,
            )
        elif current_user is not None and current_user.role == "supplier":
            supplier_order = await supplier_order_query.get_supplier_order(
                auth_user_id=current_user.id,
                order_supplier_id=body.supplierOrderId,
            )
        else:
            supplier_order = None
        if supplier_order is None:
            raise HTTPException(status_code=404, detail="未找到绑定到当前供应商账号的执行中订单。")
        if supplier_order.get("status") != "accepted":
            raise HTTPException(status_code=400, detail="供应商新建会话只能选择已接受订单。")
        supplier_order_id = supplier_order["id"]
        payload = supplier_order.get("payload") if isinstance(supplier_order, dict) else {}
        order = supplier_order.get("order") if isinstance(supplier_order, dict) else {}
        order_no = _first_str(payload, "orderNo") or _first_str(order, "orderNo") or "当前订单"
        session_title = body.title or f"供应商订单 {order_no}"
        initial_state = {
            "status": "supplier_order_session",
            "supplier_order_id": supplier_order_id,
            "supplier_order": supplier_order,
            "roleContextKey": "supplier",
            "roleContextLabel": "供应商",
            "roleContextTitle": "供应商订单会话",
            **role_state_payload("supplier"),
            "messages": [
                {
                    "role": "assistant",
                    "content": (
                        f"已进入供应商订单 {order_no} 的会话。"
                        "请在下方表格确认接单、报价或上报异常。"
                    ),
                }
            ],
        }
    else:
        requested_role = (body.roleContextKey or "").strip().lower()
    if not is_supplier and requested_role:
        profile = role_resident_profile(requested_role)
        normalized_role = profile.key if profile is not None else requested_role
        if not _can_open_role_resident(normalized_role, current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能用该角色新建长期会话。")
        role_label = (
            body.roleContextLabel.strip()
            if isinstance(body.roleContextLabel, str) and body.roleContextLabel.strip()
            else profile.label if profile is not None else normalized_role
        )
        role_title = (
            body.roleContextTitle.strip()
            if isinstance(body.roleContextTitle, str) and body.roleContextTitle.strip()
            else profile.title if profile is not None else f"{role_label}对话"
        )
        initial_state.update(
            {
                "agent_profile": normalized_role,
                "roleContextKey": normalized_role,
                "roleContextLabel": role_label,
                "roleContextTitle": role_title,
                **role_state_payload(normalized_role),
            }
        )
    if not is_supplier and isinstance(body.schedulingContext, dict):
        scheduling_context = {
            key: value
            for key, value in body.schedulingContext.items()
            if key in {"lastOrder", "lastPart", "lastMold", "order", "part", "mold", "project"}
            and value not in (None, "")
        }
        if scheduling_context:
            if "lastOrder" not in scheduling_context and scheduling_context.get("order"):
                scheduling_context["lastOrder"] = scheduling_context["order"]
            if "lastPart" not in scheduling_context and scheduling_context.get("part"):
                scheduling_context["lastPart"] = scheduling_context["part"]
            if "lastMold" not in scheduling_context and scheduling_context.get("mold"):
                scheduling_context["lastMold"] = scheduling_context["mold"]
            initial_state["scheduling_context"] = scheduling_context

    snapshot = await session_state.create_session(
        user_id=user.id,
        title=session_title,
        initial_state=initial_state,
    )
    await audit_log.write(
        action="session.create",
        resource_type="agent_session",
        actor_user_id=user.id,
        actor_ip=request.client.host if request.client else None,
        resource_id=str(snapshot.id),
        metadata={
            "auth_mode": "erp_token" if erp_user else "auth_db" if current_user else "dev_no_auth",
            "supplier_order_id": supplier_order_id,
            "role_context_key": initial_state.get("roleContextKey"),
        },
    )
    await event_store.publish(
        StandardEvent(
            type="session.created",
            layer="api",
            trace_id=request.headers.get("x-trace-id"),
            session_id=str(snapshot.id),
            payload={"title": snapshot.title},
        )
    )
    return _session_response(snapshot)


@router.patch("/{session_id}/active-role", response_model=SessionResponse)
async def update_session_active_role(
    body: UpdateActiveRoleBody,
    request: Request,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> SessionResponse:
    patch = _active_role_state_patch(
        snapshot=snapshot,
        requested_role=body.activeRoleKey,
        requested_label=body.activeRoleLabel,
        requested_title=body.activeRoleTitle,
        current_user=current_user,
        erp_user=erp_user,
    )
    updated = await session_state.patch_state(str(snapshot.id), patch)
    await audit_log.write(
        action="session.active_role.update",
        resource_type="agent_session",
        actor_user_id=snapshot.user_id,
        actor_ip=request.client.host if request.client else None,
        resource_id=str(snapshot.id),
        metadata={
            "active_role_key": patch.get("roleContextKey")
            or (patch.get("activeRole") or {}).get("key"),
        },
    )
    await event_store.publish(
        StandardEvent(
            type="session.active_role.updated",
            layer="api",
            trace_id=request.headers.get("x-trace-id"),
            session_id=str(snapshot.id),
            payload=patch,
        )
    )
    return _session_response(updated)


def _first_str(source: Any, key: str) -> str | None:
    if not isinstance(source, dict):
        return None
    value = source.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else None


@router.get("/supplier-resident", response_model=SessionResponse)
async def ensure_supplier_resident_session(
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    supplier_order_query: Annotated[
        SupplierOrderQuery,
        Depends(get_supplier_order_query),
    ],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> SessionResponse:
    is_supplier = (
        erp_user.is_supplier
        if erp_user is not None
        else current_user is not None and current_user.role == "supplier"
    )
    if not is_supplier:
        raise HTTPException(status_code=403, detail="只有供应商账号有常驻会话。")
    snapshot = await session_state.ensure_supplier_resident_session(user_id=user.id)
    snapshot = await session_state.patch_state(
        str(snapshot.id),
        {
            "roleResidentKey": "supplier",
            "roleResidentLabel": "供应商",
            "roleResidentTitle": "供应商常驻会话",
            **role_state_payload("supplier"),
        },
    )
    supplier_orders: list[dict[str, Any]] = []
    if erp_user is not None and erp_user.is_supplier:
        supplier_orders = await supplier_order_query.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    elif current_user is not None and current_user.role == "supplier":
        supplier_orders = await supplier_order_query.list_supplier_orders(
            auth_user_id=current_user.id
        )
    snapshot = await _sync_supplier_resident_orders(
        session_state=session_state,
        snapshot=snapshot,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )
    return _session_response(snapshot)


@router.get("/buyer-resident", response_model=SessionResponse)
async def ensure_buyer_resident_session(
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    buyer_orders: Annotated[
        BuyerOrderWorkflow,
        Depends(get_buyer_order_workflow),
    ],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> SessionResponse:
    is_buyer = (
        _is_buyer_actor(current_user, erp_user)
        if erp_user is not None
        else current_user is not None and current_user.role in {"admin", "buyer"}
    )
    if not is_buyer:
        raise HTTPException(status_code=403, detail="只有采购员或管理员账号有采购常驻会话。")

    resident_owner = await session_state.ensure_role_resident_identity("purchase_user")
    snapshot = await session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
    snapshot = await session_state.patch_state(
        str(snapshot.id),
        role_state_payload("purchase_user"),
    )
    purchase_orders = await buyer_orders.list_purchase_orders()
    snapshot = await _sync_buyer_resident_quotes(
        session_state=session_state,
        snapshot=snapshot,
        purchase_orders=purchase_orders,
        buyer_user_id=str(user.id),
        include_all=True,
    )
    return _session_response(snapshot)


@router.get("/role-queue/{role_key}", response_model=RoleQueueSummaryResponse)
async def get_role_queue_summary(
    role_key: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    agent_tasks: Annotated[AgentTaskService, Depends(get_agent_task_service)],
    supplier_order_query: Annotated[
        SupplierOrderQuery,
        Depends(get_supplier_order_query),
    ],
    buyer_orders: Annotated[
        BuyerOrderWorkflow,
        Depends(get_buyer_order_workflow),
    ],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> RoleQueueSummaryResponse:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not normalized:
        raise HTTPException(status_code=400, detail="roleKey 不能为空。")

    if normalized == "supplier":
        if not _is_supplier_actor(current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能查看供应商待办。")
    elif not _can_open_role_resident(normalized, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前 ERP 身份不能查看该角色待办。")

    resident_items: list[RoleQueueTaskItem] = []
    if normalized == "purchase_manager":
        snapshot = await session_state.find_role_resident_session(normalized)
        if snapshot is not None:
            resident_items.extend(resident_state_queue_items(normalized, snapshot.state))
    elif normalized not in {"purchase_user", "supplier"}:
        snapshot = await session_state.find_role_resident_session(normalized)
        if snapshot is not None:
            resident_items.extend(resident_state_queue_items(normalized, snapshot.state))

    label = profile.label if profile is not None else normalized
    summary = await role_queue_summary.build_role_queue_summary(
        role_key=normalized,
        label=label,
        initial_items=resident_items,
        find_role_resident_session=session_state.find_role_resident_session,
        list_purchase_orders=buyer_orders.list_purchase_orders,
        supplier_order_query=supplier_order_query,
        agent_tasks=agent_tasks,
        current_user=current_user,
        erp_user=erp_user,
    )
    return RoleQueueSummaryResponse(
        roleKey=summary.role_key,
        label=summary.label,
        pendingCount=summary.pending_count,
        hasPending=summary.has_pending,
        items=[_role_queue_response_item(item) for item in summary.items[:3]],
    )


@router.get("/sidebar-summaries/{role_key}", response_model=list[SidebarSessionSummaryResponse])
async def list_sidebar_session_summaries(
    role_key: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    user: Annotated[Any, Depends(get_effective_user)],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> list[SidebarSessionSummaryResponse]:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not normalized:
        raise HTTPException(status_code=400, detail="roleKey 不能为空。")

    target_user_ids: list[Any] = []
    if normalized == "supplier":
        if not _is_supplier_actor(current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前身份不能查看供应商会话提醒。")
        target_user_ids.append(user.id)
    else:
        if not _can_open_role_resident(normalized, current_user, erp_user):
            raise HTTPException(status_code=403, detail="当前 ERP 身份不能查看该角色会话提醒。")
        role_owner = await session_state.ensure_role_resident_identity(normalized)
        target_user_ids.append(role_owner.id)
        if normalized == "purchase_manager":
            purchase_owner = await session_state.ensure_role_resident_identity("purchase_user")
            target_user_ids.append(purchase_owner.id)

    snapshots = await session_state.list_sessions_for_users(target_user_ids)
    summaries: list[SidebarSessionSummaryResponse] = []
    seen_session_ids: set[str] = set()
    for snapshot in snapshots:
        session_id = str(snapshot.id)
        if session_id in seen_session_ids:
            continue
        if not session_sidebar.sidebar_session_visible_for_role(snapshot, normalized):
            continue
        seen_session_ids.add(session_id)
        summaries.append(_sidebar_summary(snapshot))
    return summaries[:50]


@router.get("/role-resident/{role_key}", response_model=SessionResponse)
async def ensure_role_resident_session(
    role_key: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    buyer_orders: Annotated[
        BuyerOrderWorkflow,
        Depends(get_buyer_order_workflow),
    ],
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> SessionResponse:
    requested = role_key.strip().lower()
    profile = role_resident_profile(requested)
    normalized = profile.key if profile is not None else requested
    if not _can_open_role_resident(normalized, current_user, erp_user):
        raise HTTPException(status_code=403, detail="当前 ERP 身份不能查看该角色常驻会话。")
    title = profile.title if profile is not None else role_resident_title(normalized)
    owner = await session_state.ensure_role_resident_identity(normalized)
    snapshot = await session_state.ensure_role_resident_session(
        role_key=normalized,
        user_id=owner.id,
        title=title,
        welcome=_role_resident_welcome(normalized, profile, title),
        extra_state={
            "roleResidentLabel": profile.label if profile is not None else normalized,
            "roleResidentTitle": title,
            **role_state_payload(normalized),
        },
    )
    if normalized == "purchase_user":
        purchase_orders = await buyer_orders.list_purchase_orders()
        snapshot = await _sync_buyer_resident_quotes(
            session_state=session_state,
            snapshot=snapshot,
            purchase_orders=purchase_orders,
            buyer_user_id=str(owner.id),
            include_all=True,
        )
    elif normalized == "purchase_manager":
        snapshot = await _sync_purchase_manager_execution_state(
            session_state=session_state,
            snapshot=snapshot,
        )
    return _session_response(snapshot)


def _role_resident_welcome(
    role_key: str,
    profile: RoleResidentProfile | None,
    title: str,
) -> str:
    label = profile.label if profile is not None else role_key
    if role_key == "buyer":
        return (
            "这里是采购员常驻会话。供应商报价、截单比价、询价发布和异常跟进"
            "会集中投射到这里。"
        )
    role_focus = {
        "purchase_manager": "采购审批、采购任务、询价报价、截单比价、跟单异常和采购员分派",
        "design_user": "设计上传、采购明细识别和设计侧补充说明",
        "design_approver": "设计审批、明细确认和采购需求放行",
        "warehouse": "到货、入库、库存和收货异常",
        "quality": "质检、验收和质量异常",
        "production_user": "排产、交期影响和生产需求确认",
        "finance": "付款、发票、价格和结算状态",
        "general_manager": "全局进度、关键风险和跨部门决策",
    }.get(role_key, f"{label}相关任务")
    return f"这里是 {title}。后续{role_focus}会集中投射到这里。"


async def _sync_purchase_manager_execution_state(
    *,
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
) -> SessionSnapshot:
    return await role_resident_sync.sync_purchase_manager_execution_state(
        session_state=session_state,
        snapshot=snapshot,
    )


def _is_supplier_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    return session_role_access.is_supplier_actor(current_user, erp_user)


@router.delete("/{session_id}", response_model=DeleteSessionResponse)
async def delete_session(
    session_id: str,
    request: Request,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
) -> DeleteSessionResponse:
    await session_state.delete_session(session_id)

    settings = get_settings()
    workspace = SessionWorkspace(Path(settings.workspace_root))
    workspace_deleted = False
    workspace_cleanup_error: str | None = None
    try:
        workspace_deleted = workspace.cleanup_session_root(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="会话工作区路径非法，已停止清理。") from exc
    except OSError as exc:
        workspace_cleanup_error = str(exc)

    await audit_log.write(
        action="session.delete",
        resource_type="agent_session",
        actor_user_id=snapshot.user_id,
        actor_ip=request.client.host if request.client else None,
        resource_id=session_id,
        metadata={
            "workspace_deleted": workspace_deleted,
            "workspace_cleanup_error": workspace_cleanup_error,
            "session_deleted": True,
        },
    )
    return DeleteSessionResponse(
        session_id=session_id,
        workspace_deleted=workspace_deleted,
        session_deleted=True,
        workspace_cleanup_error=workspace_cleanup_error,
    )


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    snapshot: Annotated[SessionSnapshot, Depends(require_session_owner)],
) -> SessionResponse:
    del session_id
    return _session_response(snapshot)


async def _sync_supplier_resident_orders(
    *,
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
    supplier_orders: list[dict[str, Any]],
    erp_user: ErpUserContext | None,
) -> SessionSnapshot:
    return await role_resident_sync.sync_supplier_resident_orders(
        session_state=session_state,
        snapshot=snapshot,
        supplier_orders=supplier_orders,
        erp_user=erp_user,
    )


async def _sync_buyer_resident_quotes(
    *,
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
    purchase_orders: list[dict[str, Any]],
    buyer_user_id: str,
    include_all: bool,
) -> SessionSnapshot:
    return await role_resident_sync.sync_buyer_resident_quotes(
        session_state=session_state,
        snapshot=snapshot,
        purchase_orders=purchase_orders,
        buyer_user_id=buyer_user_id,
        include_all=include_all,
    )


def _is_admin_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    return session_role_access.is_admin_actor(current_user, erp_user)


def _can_open_role_resident(
    role_key: str,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    return session_role_access.can_open_role_resident(role_key, current_user, erp_user)


def _active_role_state_patch(
    *,
    snapshot: SessionSnapshot,
    requested_role: str,
    requested_label: str | None,
    requested_title: str | None,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> dict[str, Any]:
    return session_role_access.active_role_state_patch(
        snapshot=snapshot,
        requested_role=requested_role,
        requested_label=requested_label,
        requested_title=requested_title,
        current_user=current_user,
        erp_user=erp_user,
    )


def _can_select_active_role(
    role_key: str,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    return session_role_access.can_select_active_role(role_key, current_user, erp_user)


def _role_resident_key_for_auth_user(user: AuthUser) -> str:
    return session_role_access.role_resident_key_for_auth_user(user)


def _is_buyer_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    return session_role_access.is_buyer_actor(current_user, erp_user)
