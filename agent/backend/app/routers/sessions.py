"""聊天和工作流会话的 CRUD 路由。"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from backend.app.agent.role_profiles import role_profile_for_key, role_state_payload
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_audit_log_writer,
    get_current_auth_user_optional,
    get_current_erp_user_optional,
    get_effective_user,
    get_event_store,
    get_procurement_order_service,
    get_session_state_service,
    require_session_owner,
)
from backend.app.erp_identity import (
    RoleResidentProfile,
    role_resident_profile,
    role_resident_title,
    user_can_access_role_resident,
)
from backend.app.events.schemas import StandardEvent
from backend.app.services import (
    AuditLogWriter,
    EventStore,
    ProcurementOrderService,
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


def _session_response(snapshot: SessionSnapshot) -> SessionResponse:
    return SessionResponse(
        session_id=str(snapshot.id),
        user_id=str(snapshot.user_id),
        title=snapshot.title,
        state=snapshot.state,
        createdAt=snapshot.created_at.isoformat() if snapshot.created_at else None,
        updatedAt=snapshot.updated_at.isoformat() if snapshot.updated_at else None,
    )


def _sidebar_conversation_kind(state: dict[str, Any]) -> str:
    session_kind = str(state.get("sessionKind") or "")
    if session_kind.endswith("_resident"):
        return "todo"
    if session_kind in {"buyer_supplier_order", "supplier_order_followup", "supplier_order_session"}:
        return "supplier_order"
    return "chat"


def _sidebar_role_key(state: dict[str, Any]) -> str | None:
    role_key = _first_non_empty_str(state, "roleResidentKey", "roleContextKey")
    return role_key.strip().lower() if role_key else None


def _sidebar_summary(snapshot: SessionSnapshot) -> SidebarSessionSummaryResponse:
    state = dict(snapshot.state or {})
    updated_at = snapshot.updated_at or snapshot.created_at
    return SidebarSessionSummaryResponse(
        sessionId=str(snapshot.id),
        title=snapshot.title or "会话",
        roleResidentKey=_sidebar_role_key(state),
        conversationKind=_sidebar_conversation_kind(state),
        hasUnread=bool(state.get("hasUnread") or state.get("unread")),
        updatedAt=updated_at.isoformat() if updated_at else None,
    )


def _sidebar_session_visible_for_role(snapshot: SessionSnapshot, role_key: str) -> bool:
    state = dict(snapshot.state or {})
    session_kind = str(state.get("sessionKind") or "")
    session_role = _sidebar_role_key(state)
    if role_key == "supplier":
        return session_role == "supplier" or session_kind in {
            "supplier_resident",
            "supplier_order_followup",
            "supplier_order_session",
        }
    if role_key in {"purchase_user", "purchase_manager"}:
        return session_role in {"purchase_user", "purchase_manager", "buyer"} or session_kind == "buyer_supplier_order"
    return session_role == role_key or session_kind == f"{role_key}_resident"


@router.post("", response_model=SessionResponse)
async def create_session(
    body: CreateSessionBody,
    request: Request,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
    event_store: Annotated[EventStore, Depends(get_event_store)],
    procurement_orders: Annotated[
        ProcurementOrderService,
        Depends(get_procurement_order_service),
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
            supplier_order = await procurement_orders.get_supplier_order_for_supplier(
                order_supplier_id=body.supplierOrderId,
                supplier_external_id=erp_user.partner_id_int,
            )
        elif current_user is not None and current_user.role == "supplier":
            supplier_order = await procurement_orders.get_supplier_order(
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
    procurement_orders: Annotated[
        ProcurementOrderService,
        Depends(get_procurement_order_service),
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
        supplier_orders = await procurement_orders.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    elif current_user is not None and current_user.role == "supplier":
        supplier_orders = await procurement_orders.list_supplier_orders(auth_user_id=current_user.id)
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
    procurement_orders: Annotated[
        ProcurementOrderService,
        Depends(get_procurement_order_service),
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
    purchase_orders = await procurement_orders.list_purchase_orders()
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
    procurement_orders: Annotated[
        ProcurementOrderService,
        Depends(get_procurement_order_service),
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

    items: list[RoleQueueItem] = []
    if normalized == "purchase_user":
        items.extend(
            await _purchase_user_queue_items(
                session_state=session_state,
                procurement_orders=procurement_orders,
            )
        )
    elif normalized == "purchase_manager":
        snapshot = await session_state.find_role_resident_session(normalized)
        if snapshot is not None:
            items.extend(_resident_state_queue_items(normalized, snapshot.state))
        items.extend(
            await _purchase_user_queue_items(
                session_state=session_state,
                procurement_orders=procurement_orders,
            )
        )
    elif normalized == "supplier":
        items.extend(
            await _supplier_queue_items(
                procurement_orders=procurement_orders,
                current_user=current_user,
                erp_user=erp_user,
            )
        )
    else:
        snapshot = await session_state.find_role_resident_session(normalized)
        if snapshot is not None:
            items.extend(_resident_state_queue_items(normalized, snapshot.state))

    label = profile.label if profile is not None else normalized
    return RoleQueueSummaryResponse(
        roleKey=normalized,
        label=label,
        pendingCount=len(items),
        hasPending=bool(items),
        items=items[:3],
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
        if not _sidebar_session_visible_for_role(snapshot, normalized):
            continue
        seen_session_ids.add(session_id)
        summaries.append(_sidebar_summary(snapshot))
    return summaries[:50]


@router.get("/role-resident/{role_key}", response_model=SessionResponse)
async def ensure_role_resident_session(
    role_key: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
    procurement_orders: Annotated[
        ProcurementOrderService,
        Depends(get_procurement_order_service),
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
        purchase_orders = await procurement_orders.list_purchase_orders()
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


_PURCHASE_MANAGER_EXECUTION_STATE_KEYS = (
    "buyer_procurement_tasks",
    "buyer_procurement_task_history",
    "buyer_quote_notifications",
    "buyer_supplier_reply_notifications",
)


async def _sync_purchase_manager_execution_state(
    *,
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
) -> SessionSnapshot:
    buyer_snapshot = await session_state.find_role_resident_session("purchase_user")
    if buyer_snapshot is None:
        return snapshot

    source_state = dict(buyer_snapshot.state)
    target_state = dict(snapshot.state)
    patch: dict[str, Any] = {}
    for key in _PURCHASE_MANAGER_EXECUTION_STATE_KEYS:
        if key not in source_state and key not in target_state:
            continue
        source_value = source_state.get(key, [])
        if target_state.get(key) != source_value:
            patch[key] = source_value

    if not patch:
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


async def _purchase_user_queue_items(
    *,
    session_state: SessionStateService,
    procurement_orders: ProcurementOrderService,
) -> list[RoleQueueItem]:
    items: list[RoleQueueItem] = []
    snapshot = await session_state.find_role_resident_session("purchase_user")
    if snapshot is not None:
        for task in _list_dict_records(snapshot.state.get("buyer_procurement_tasks")):
            if _is_visible_buyer_procurement_task(task):
                title = _first_non_empty_str(task, "requestNo", "orderNo", "title") or "待拆单任务"
                detail_count = _record_list_len(task.get("details"))
                items.append(
                    RoleQueueItem(
                        id=_first_non_empty_str(task, "id"),
                        kind="buyer_procurement_task",
                        title=f"待拆单：{title}",
                        subtitle=f"{detail_count} 条明细" if detail_count else None,
                    )
                )

    purchase_orders = await procurement_orders.list_purchase_orders()
    for order in purchase_orders:
        for notification in _buyer_quote_notifications_from_order(order):
            if not _is_actionable_buyer_quote_notification(notification):
                continue
            order_no = _first_non_empty_str(notification, "orderNo", "requestNo") or "当前订单"
            supplier_name = _first_non_empty_str(notification, "supplierName", "supplierCode") or "供应商"
            items.append(
                RoleQueueItem(
                    id=_first_non_empty_str(notification, "id"),
                    kind="buyer_quote_notification",
                    title=f"报价确认：{order_no}",
                    subtitle=f"{supplier_name} 已提交报价",
                )
            )
    return items


async def _supplier_queue_items(
    *,
    procurement_orders: ProcurementOrderService,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> list[RoleQueueItem]:
    supplier_orders: list[dict[str, Any]] = []
    if erp_user is not None and erp_user.is_supplier:
        supplier_orders = await procurement_orders.list_supplier_orders_for_supplier(
            supplier_external_id=erp_user.partner_id_int,
        )
    elif current_user is not None and current_user.role == "supplier":
        supplier_orders = await procurement_orders.list_supplier_orders(auth_user_id=current_user.id)

    items: list[RoleQueueItem] = []
    for order in supplier_orders:
        if not _is_actionable_supplier_order(order):
            continue
        payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
        parent_order = order.get("order") if isinstance(order.get("order"), dict) else {}
        order_no = (
            _first_non_empty_str(payload, "orderNo")
            or _first_non_empty_str(parent_order, "orderNo", "requestNo")
            or "当前订单"
        )
        requires_price = payload.get("requiresPrice") is not False
        items.append(
            RoleQueueItem(
                id=_first_non_empty_str(order, "id"),
                kind="supplier_order",
                title=f"{'报价' if requires_price else '接单'}：{order_no}",
                subtitle=_supplier_order_queue_hint(str(order.get("status") or ""), requires_price),
            )
        )
    return items


def _resident_state_queue_items(role_key: str, state: dict[str, Any]) -> list[RoleQueueItem]:
    if role_key == "purchase_manager":
        return _approval_queue_items(state.get("purchase_manager_approval"), "采购审批")
    if role_key == "design_manager":
        return _approval_queue_items(state.get("design_order_transfer"), "设计审批", design_todo_only=True)
    return []


def _approval_queue_items(value: Any, label: str, *, design_todo_only: bool = False) -> list[RoleQueueItem]:
    state = value if isinstance(value, dict) else {}
    rows = _list_dict_records(state.get("rows"))
    items: list[RoleQueueItem] = []
    for row in rows:
        if design_todo_only and not _is_design_approval_queue_row(row):
            continue
        request_id = _first_non_empty_str(row, "requestId", "id", "businessId")
        request_no = _first_non_empty_str(row, "requestNo", "businessNo", "orderNo") or (
            f"审批 {request_id}" if request_id else "当前审批"
        )
        title = _first_non_empty_str(row, "title", "moldCode", "moldNo", "applyUserName")
        items.append(
            RoleQueueItem(
                id=request_id,
                kind="approval_todo",
                title=f"{label}：{request_no}",
                subtitle=title,
            )
        )
    return items


def _is_design_approval_queue_row(row: dict[str, Any]) -> bool:
    can_approve = _bool_or_none(row.get("canDesignApprove", row.get("can_design_approve")))
    if can_approve is not None:
        return can_approve
    approval_status = str(row.get("approvalStatus") or row.get("approval_status") or "").strip().lower()
    return approval_status in {"design_pending", "pending_design"}


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def _list_dict_records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _record_list_len(value: Any) -> int:
    return len(value) if isinstance(value, list) else 0


def _first_non_empty_str(source: Any, *keys: str) -> str | None:
    if not isinstance(source, dict):
        return None
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _is_visible_buyer_procurement_task(task: dict[str, Any]) -> bool:
    if task.get("status") != "pending_split":
        return False
    return bool(
        _first_non_empty_str(
            task,
            "requestNo",
            "orderNo",
            "externalRequestId",
            "externalOrderId",
            "requestKey",
        )
    )


def _is_actionable_buyer_quote_notification(notification: dict[str, Any]) -> bool:
    return str(notification.get("status") or "") in {
        "quote_collecting",
        "awaiting_backend_order",
        "quote_expired",
    }


def _is_actionable_supplier_order(order: dict[str, Any]) -> bool:
    return str(order.get("status") or "") in {"published", "accepted", "exception_reported"}


def _supplier_order_queue_hint(status: str, requires_price: bool) -> str:
    if status == "published":
        return "请提交报价和交期" if requires_price else "请确认是否接单"
    if status == "accepted":
        return "可登记发货或上报异常"
    if status == "exception_reported":
        return "异常已上报，关注后续处理"
    return "待处理"


def _is_supplier_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    if erp_user is not None:
        return erp_user.is_supplier
    return current_user is not None and current_user.role == "supplier"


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
    state = dict(snapshot.state)
    current_orders = [
        item
        for item in state.get("supplier_orders", [])
        if isinstance(item, dict) and item.get("id")
    ]
    merged_by_id = {str(item.get("id")): item for item in current_orders}
    new_orders = []
    for order in supplier_orders:
        order_id = str(order.get("id") or "")
        if not order_id:
            continue
        if order_id not in merged_by_id:
            new_orders.append(order)
        merged_by_id[order_id] = order

    ordered_ids = [str(item.get("id")) for item in supplier_orders if item.get("id")]
    next_orders = [merged_by_id[item_id] for item_id in ordered_ids if item_id in merged_by_id]

    active_order_ids = {str(item.get("id")) for item in supplier_orders if item.get("id")}
    messages = [
        item
        for item in state.get("messages", [])
        if isinstance(item, dict)
        and (
            not item.get("supplierOrderId")
            or str(item.get("supplierOrderId")) in active_order_ids
        )
    ]
    existing_message_order_ids = {
        str(item.get("supplierOrderId"))
        for item in messages
        if item.get("supplierOrderId")
    }
    for order in reversed(new_orders):
        order_id = str(order.get("id") or "")
        if not order_id or order_id in existing_message_order_ids:
            continue
        messages.append(
            {
                "role": "assistant",
                "content": _supplier_resident_order_message(order),
                "supplierOrderId": order_id,
            }
        )

    patch: dict[str, Any] = {
        "supplier_orders": next_orders[:50],
        "messages": messages[-80:],
    }
    if next_orders:
        patch["status"] = "supplier_resident_active"
    elif state.get("status") == "supplier_resident_active":
        patch["status"] = "supplier_resident_idle"
    if erp_user is not None and erp_user.partner_id_int is not None:
        patch["erpPartnerId"] = erp_user.partner_id_int
        patch["erpPartnerName"] = erp_user.partner_name

    if all(state.get(key) == value for key, value in patch.items()):
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


async def _sync_buyer_resident_quotes(
    *,
    session_state: SessionStateService,
    snapshot: SessionSnapshot,
    purchase_orders: list[dict[str, Any]],
    buyer_user_id: str,
    include_all: bool,
) -> SessionSnapshot:
    state = dict(snapshot.state)
    current_notifications = [
        item
        for item in state.get("buyer_quote_notifications", [])
        if isinstance(item, dict) and item.get("id")
    ]
    current_ids = {str(item.get("id")) for item in current_notifications}
    merged_by_id: dict[str, dict[str, Any]] = {}
    new_notifications: list[dict[str, Any]] = []

    for order in purchase_orders:
        if not include_all and str(order.get("buyerUserId") or "") != buyer_user_id:
            continue
        for notification in _buyer_quote_notifications_from_order(order):
            if not _is_actionable_buyer_quote_notification(notification):
                continue
            notification_id = str(notification.get("id") or "")
            if not notification_id:
                continue
            if notification_id not in current_ids:
                new_notifications.append(notification)
            merged_by_id[notification_id] = notification

    ordered_ids = [
        str(item.get("id"))
        for item in sorted(
            merged_by_id.values(),
            key=lambda item: str(item.get("quotedAt") or item.get("createdAt") or ""),
            reverse=True,
        )
        if item.get("id")
    ]
    next_notifications = [
        merged_by_id[item_id] for item_id in ordered_ids if item_id in merged_by_id
    ]

    messages = [item for item in state.get("messages", []) if isinstance(item, dict)]
    existing_message_quote_ids = {
        str(item.get("buyerQuoteNotificationId"))
        for item in messages
        if item.get("buyerQuoteNotificationId")
    }
    for notification in reversed(new_notifications):
        notification_id = str(notification.get("id") or "")
        if not notification_id or notification_id in existing_message_quote_ids:
            continue
        messages.append(
            {
                "role": "assistant",
                "content": _buyer_quote_notification_message(notification),
                "buyerQuoteNotificationId": notification_id,
            }
        )

    patch: dict[str, Any] = {
        "buyer_quote_notifications": next_notifications[:80],
        "messages": messages[-100:],
    }
    if next_notifications:
        patch["status"] = "buyer_resident_active"
    if patch["buyer_quote_notifications"] == state.get(
        "buyer_quote_notifications"
    ) and patch["messages"] == state.get("messages"):
        return snapshot
    return await session_state.patch_state(snapshot.id, patch)


def _buyer_quote_notifications_from_order(order: dict[str, Any]) -> list[dict[str, Any]]:
    payload = order.get("payload") if isinstance(order.get("payload"), dict) else {}
    business_stage = order.get("businessStage") or payload.get("businessStage")
    if business_stage != "quote":
        return []
    quote_results = payload.get("quoteResults")
    if not isinstance(quote_results, list):
        return []
    assignments = order.get("assignments")
    assignment_items = assignments if isinstance(assignments, list) else []
    assignments_by_id = {
        str(item.get("id")): item
        for item in assignment_items
        if isinstance(item, dict) and item.get("id")
    }
    details = payload.get("details")
    candidate_suppliers = payload.get("candidateSuppliers")
    notifications = []
    for quote in quote_results:
        if not isinstance(quote, dict):
            continue
        order_supplier_id = str(quote.get("orderSupplierId") or "")
        if not order_supplier_id:
            continue
        assignment = assignments_by_id.get(order_supplier_id) or {}
        supplier_name = (
            quote.get("supplierName")
            or assignment.get("supplierName")
            or quote.get("supplierCode")
            or "供应商"
        )
        quoted_at = quote.get("quotedAt") or assignment.get("repliedAt")
        notifications.append(
            {
                "id": f"{order.get('id')}:{order_supplier_id}",
                "purchaseOrderId": order.get("id"),
                "orderSupplierId": order_supplier_id,
                "orderNo": payload.get("orderNo") or order.get("orderNo"),
                "requestNo": payload.get("requestNo") or order.get("requestNo"),
                "status": order.get("status"),
                "supplierCode": quote.get("supplierCode") or assignment.get("supplierCode"),
                "supplierName": supplier_name,
                "detailCount": len(details) if isinstance(details, list) else 0,
                "supplierCount": len(candidate_suppliers)
                if isinstance(candidate_suppliers, list)
                else len(assignments) if isinstance(assignments, list) else 0,
                "quoteCount": len([item for item in quote_results if isinstance(item, dict)]),
                "quotedAt": quoted_at,
                "quoteExpiresAt": order.get("quoteExpiresAt") or payload.get("quoteExpiresAt"),
                "quoteResult": quote,
                "order": order,
            }
        )
    return notifications


def _buyer_quote_notification_message(notification: dict[str, Any]) -> str:
    supplier_name = notification.get("supplierName") or "供应商"
    order_no = notification.get("orderNo") or "当前订单"
    detail_count = notification.get("detailCount") or 0
    quoted_at = notification.get("quotedAt") or "未返回时间"
    return f"{supplier_name} 已提交报价：{order_no}，共 {detail_count} 条明细，提交时间 {quoted_at}。"


def _is_admin_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    if erp_user is not None:
        return erp_user.is_admin
    return current_user is not None and current_user.role == "admin"


def _can_open_role_resident(
    role_key: str,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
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


def _active_role_state_patch(
    *,
    snapshot: SessionSnapshot,
    requested_role: str,
    requested_label: str | None,
    requested_title: str | None,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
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

    if not _can_select_active_role(normalized_role, current_user, erp_user):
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


def _can_select_active_role(
    role_key: str,
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    if erp_user is not None and erp_user.is_supplier:
        return role_key == "supplier"
    return _can_open_role_resident(role_key, current_user, erp_user)


def _role_resident_key_for_auth_user(user: AuthUser) -> str:
    profile = role_resident_profile(user.role)
    return profile.key if profile is not None else user.role


def _is_buyer_actor(
    current_user: AuthUser | None,
    erp_user: ErpUserContext | None,
) -> bool:
    if erp_user is not None:
        if erp_user.is_admin:
            return True
        buyer_role_keys = {
            "buyer",
            "purchase_user",
            "purchase_staff",
            "entrust_purchaser",
            "entrust_purchase_user",
        }
        if erp_user.role_keys:
            return bool(set(erp_user.role_keys) & buyer_role_keys)
        return erp_user.scope_type in {"buyer", "purchase", "procurement"} and not erp_user.is_supplier
    return current_user is not None and current_user.role in {"admin", "buyer"}


def _supplier_resident_order_message(order_assignment: dict[str, Any]) -> str:
    payload = order_assignment.get("payload")
    payload = payload if isinstance(payload, dict) else {}
    order = order_assignment.get("order")
    order = order if isinstance(order, dict) else {}
    order_no = _first_str(payload, "orderNo") or _first_str(order, "orderNo") or "当前订单"
    details = payload.get("details")
    detail_count = len(details) if isinstance(details, list) else 0
    if payload.get("requiresPrice") is False:
        return (
            f"收到新的下单确认：{order_no}，共 {detail_count} 条明细。"
            "请在下方订单卡核对订单交期后确认是否接单。"
        )
    return (
        f"收到新的询价：{order_no}，共 {detail_count} 条明细。"
        "请在下方订单卡提交报价，交期按订单要求执行。"
    )
