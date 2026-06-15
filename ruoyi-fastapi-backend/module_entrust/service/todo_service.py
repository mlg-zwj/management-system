"""
加工商待办 Service — 统一待办生命周期管理
"""
import logging
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import async_engine

from exceptions.exception import ServiceException
from module_entrust.entity.do.entrust_do import (
    EntrustSupplierTodo,
    EntrustAgentNotification,
    EntrustSupplier,
    EntrustFollowupTask,
    EntrustProject,
    EntrustOutsourceOrder,
    EntrustMaterialShipment,
    EntrustInvitation,
    EntrustQuotation,
    EntrustOutsourceRequest,
)
from module_entrust.entity.vo.supplier_todo_vo import (
    SupplierTodoCreateModel,
    SupplierTodoStatsModel,
)
from module_entrust.service.order_fulfillment_constants import ORDER_STATUS_REJECTED

logger = logging.getLogger(__name__)

TODO_TYPE_LABELS = {
    'inquiry_response': '询价回复',
    'order_accept': '工单接单',
    'followup_response': '催单回复',
    'progress_report': '进度上报',
    'material_receipt_confirm': '来料确认',
}

TODO_STATUS_LABELS = {
    'pending': '待处理',
    'processing': '处理中',
    'completed': '已完成',
    'cancelled': '已取消',
    'expired': '已过期',
}

NOTIFICATION_TYPE_MAP = {
    'inquiry_response': ('quotation_submitted', '已提交报价'),
    'order_accept': ('order_accepted', '已确认接单'),
    'order_reject': ('order_rejected', '已拒绝接单'),
    'followup_response': ('followup_responded', '已回复催单'),
    'progress_report': ('progress_reported', '已上报进度'),
    'material_receipt_confirm': ('material_received', '已确认收料'),
}

ERP_PAGE_OPEN_ACTION = 'erp.page.open'
CONVERSATION_FOCUS_ACTION = 'agent.conversation.focus'


def _resolve_entrust_order_nav(
    *,
    ref_no: str = '',
    order_id: int | None = None,
) -> tuple[str, dict[str, Any]]:
    query: dict[str, Any] = {'from': 'agent', 'autoOpen': '1'}
    if order_id:
        query['order_id'] = str(order_id)
    elif ref_no:
        query['orderNo'] = ref_no
    return '/outsource/order', query


def _resolve_material_ship_nav(
    *,
    ref_no: str = '',
    order_id: int | None = None,
) -> tuple[str, dict[str, Any]]:
    query: dict[str, Any] = {'from': 'agent', 'autoOpen': '1'}
    if order_id:
        query['order_id'] = str(order_id)
    elif ref_no:
        query['orderNo'] = ref_no
    return '/outsource/material-ship', query


def _build_erp_page_open_action(
    *,
    action_id: str,
    title: str,
    route_path: str,
    route_query: dict[str, Any] | None = None,
    description: str | None = None,
    risk_level: str = 'low',
) -> dict[str, Any]:
    action: dict[str, Any] = {
        'id': action_id,
        'title': title,
        'actionType': ERP_PAGE_OPEN_ACTION,
        'routePath': route_path,
        'routeQuery': route_query or {'from': 'agent'},
        'riskLevel': risk_level,
    }
    if description:
        action['description'] = description
    return action


def _build_order_view_action(
    *,
    ref_no: str = '',
    order_id: int | None = None,
    notification_id: int | None = None,
    prompt: str | None = None,
) -> dict[str, Any] | None:
    label = ref_no or (f'工单#{order_id}' if order_id else '')
    if not label:
        return None
    route_path, route_query = _resolve_entrust_order_nav(ref_no=ref_no, order_id=order_id)
    progress_prompt = prompt or (f'{label} 进度怎么样' if str(label).startswith('EO') else f'查看 {label}')
    action = _build_erp_page_open_action(
        action_id=f'view-order-{ref_no or order_id or notification_id}',
        title=f'查看 {label}',
        route_path=route_path,
        route_query=route_query,
        description=f'打开委外工单 {label}',
    )
    action['prompt'] = progress_prompt
    if notification_id is not None:
        action['notificationId'] = notification_id
        action['messageId'] = f'assistant:agent-notify:{notification_id}'
    return action


def _extract_order_ref(payload: dict[str, Any], todo: EntrustSupplierTodo) -> tuple[str, int | None]:
    order_no = str(payload.get('orderNo') or payload.get('order_no') or '').strip()
    order_id = payload.get('orderId') or payload.get('order_id')
    parsed_order_id = int(order_id) if order_id not in (None, '') else None
    if parsed_order_id is None and todo.ref_type == 'order' and todo.ref_id:
        parsed_order_id = int(todo.ref_id)
    return order_no, parsed_order_id


class SupplierTodoService:
    """加工商统一待办服务"""

    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        async with async_engine.begin() as conn:
            await conn.execute(
                text(
                    'ALTER TABLE entrust_supplier_todos '
                    'ADD COLUMN IF NOT EXISTS bell_seen BOOLEAN NOT NULL DEFAULT FALSE'
                )
            )
        cls._schema_ready = True

    @staticmethod
    async def list_todos(
        db: AsyncSession,
        supplier_id: int,
        *,
        status: Optional[str] = None,
        todo_type: Optional[str] = None,
        page_num: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """查询当前加工商的待办列表"""
        await SupplierTodoService.ensure_schema(db)
        await SupplierTodoService.reconcile_open_todos(db, supplier_id)
        conditions = [EntrustSupplierTodo.supplier_id == supplier_id]
        if status == 'pending':
            conditions.append(EntrustSupplierTodo.status.in_(('pending', 'processing')))
        elif status:
            conditions.append(EntrustSupplierTodo.status == status)
        if todo_type:
            conditions.append(EntrustSupplierTodo.todo_type == todo_type)

        # total
        count_stmt = select(func.count()).select_from(EntrustSupplierTodo).where(*conditions)
        total = (await db.execute(count_stmt)).scalar() or 0

        # rows
        stmt = (
            select(EntrustSupplierTodo)
            .where(*conditions)
            .order_by(
                EntrustSupplierTodo.status.asc(),
                EntrustSupplierTodo.created_at.desc(),
            )
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).scalars().all()
        return {
            'rows': [_todo_to_dict(r) for r in rows],
            'total': total,
        }

    @staticmethod
    async def get_todo_stats(db: AsyncSession, supplier_id: int) -> SupplierTodoStatsModel:
        """待办统计"""
        await SupplierTodoService.ensure_schema(db)
        await SupplierTodoService.reconcile_open_todos(db, supplier_id)
        base = select(
            EntrustSupplierTodo.todo_type,
            EntrustSupplierTodo.status,
            func.count().label('cnt'),
        ).where(
            EntrustSupplierTodo.supplier_id == supplier_id,
        ).group_by(EntrustSupplierTodo.todo_type, EntrustSupplierTodo.status)

        result = (await db.execute(base)).all()
        stats = SupplierTodoStatsModel()
        type_counts: dict[str, int] = {}
        for row in result:
            todo_type, status_val, cnt = row
            if status_val in {'pending', 'processing'}:
                type_counts[todo_type] = type_counts.get(todo_type, 0) + cnt
                stats.pending += cnt

        bell_stmt = (
            select(func.count())
            .select_from(EntrustSupplierTodo)
            .where(
                EntrustSupplierTodo.supplier_id == supplier_id,
                EntrustSupplierTodo.status == 'pending',
                EntrustSupplierTodo.bell_seen.is_(False),
            )
        )
        bell_pending = (await db.execute(bell_stmt)).scalar() or 0
        stats.bell_pending = bell_pending

        stats.inquiry_response = type_counts.get('inquiry_response', 0)
        stats.order_accept = type_counts.get('order_accept', 0)
        stats.followup_response = type_counts.get('followup_response', 0)
        stats.progress_report = type_counts.get('progress_report', 0)
        stats.material_receipt_confirm = type_counts.get('material_receipt_confirm', 0)
        stats.total = stats.pending
        return stats

    @staticmethod
    async def ack_bell(db: AsyncSession, supplier_id: int) -> int:
        """点击铃铛：将当前待处理待办标记为已读，角标清零。"""
        await SupplierTodoService.ensure_schema(db)
        stmt = (
            update(EntrustSupplierTodo)
            .where(
                EntrustSupplierTodo.supplier_id == supplier_id,
                EntrustSupplierTodo.status == 'pending',
                EntrustSupplierTodo.bell_seen.is_(False),
            )
            .values(bell_seen=True, updated_at=datetime.now())
        )
        result = await db.execute(stmt)
        return int(result.rowcount or 0)

    @staticmethod
    async def start_todo(
        db: AsyncSession,
        todo_id: int,
        supplier_id: int,
    ) -> EntrustSupplierTodo:
        """加工商点击操作后标记为处理中。"""
        todo = await _get_todo_for_supplier(db, todo_id, supplier_id)
        if todo.status != 'pending':
            return todo
        todo.status = 'processing'
        todo.updated_at = datetime.now()
        await db.flush()
        return todo

    @staticmethod
    async def create_todo(db: AsyncSession, data: SupplierTodoCreateModel) -> EntrustSupplierTodo:
        """创建待办（供 action skill / followup skill 调用）"""
        await SupplierTodoService.ensure_schema(db)
        todo = EntrustSupplierTodo(
            supplier_id=data.supplier_id,
            todo_type=data.todo_type,
            title=data.title,
            description=data.description,
            ref_type=data.ref_type,
            ref_id=data.ref_id,
            status='pending',
            due_at=data.due_at,
            remind_after_hours=data.remind_after_hours,
            payload=data.payload,
            created_by=data.created_by,
        )
        db.add(todo)
        await db.flush()
        return todo

    @staticmethod
    async def create_todos_batch(
        db: AsyncSession,
        items: list[SupplierTodoCreateModel],
    ) -> list[EntrustSupplierTodo]:
        """批量创建待办"""
        todos = []
        for item in items:
            todo = await SupplierTodoService.create_todo(db, item)
            todos.append(todo)
        return todos

    @staticmethod
    async def create_material_receipt_todo_for_shipment(
        db: AsyncSession,
        *,
        order: EntrustOutsourceOrder,
        shipment: EntrustMaterialShipment,
        created_by: int = 0,
    ) -> EntrustSupplierTodo | None:
        """原料/供料发货后，为加工商创建来料确认待办并推送 Agent 通知。"""
        await SupplierTodoService.ensure_schema(db)
        if not order or not order.supplier_id:
            return None

        existing = (
            await db.execute(
                select(EntrustSupplierTodo).where(
                    EntrustSupplierTodo.supplier_id == order.supplier_id,
                    EntrustSupplierTodo.todo_type == 'material_receipt_confirm',
                    EntrustSupplierTodo.status == 'pending',
                    EntrustSupplierTodo.ref_type == 'shipment',
                    EntrustSupplierTodo.ref_id == shipment.id,
                )
            )
        ).scalar_one_or_none()
        if existing:
            return existing

        project_no = ''
        if order.project_id:
            project = (
                await db.execute(
                    select(EntrustProject).where(EntrustProject.id == order.project_id)
                )
            ).scalar_one_or_none()
            project_no = project.project_no if project else ''

        description = f'工单 {order.order_no} 已发出原料 {shipment.shipment_no}，请确认收料'
        if shipment.tracking_no:
            logistics = shipment.logistics_company or ''
            detail = f'{logistics} {shipment.tracking_no}'.strip()
            if detail:
                description += f'（物流 {detail}）'

        todo = EntrustSupplierTodo(
            supplier_id=int(order.supplier_id),
            todo_type='material_receipt_confirm',
            title=f'来料确认：{shipment.shipment_no}',
            description=description,
            ref_type='shipment',
            ref_id=int(shipment.id),
            status='pending',
            payload={
                'projectNo': project_no,
                'orderNo': order.order_no,
                'orderId': order.id,
                'shipmentId': shipment.id,
                'shipmentNo': shipment.shipment_no,
            },
            created_by=created_by or None,
        )
        db.add(todo)
        await db.flush()
        await _notify_processor_material_shipped(
            db,
            supplier_id=int(order.supplier_id),
            order_no=str(order.order_no),
            project_no=project_no,
            order_id=int(order.id),
            project_id=int(order.project_id) if order.project_id else 0,
            shipment_id=int(shipment.id),
            shipment_no=str(shipment.shipment_no),
        )
        return todo

    @staticmethod
    async def complete_material_receipt_todos_for_shipment(
        db: AsyncSession,
        *,
        shipment_id: int,
        supplier_id: int,
    ) -> None:
        """加工商确认收料后，自动完成对应来料确认待办。"""
        todos = (
            await db.execute(
                select(EntrustSupplierTodo).where(
                    EntrustSupplierTodo.supplier_id == supplier_id,
                    EntrustSupplierTodo.todo_type == 'material_receipt_confirm',
                    EntrustSupplierTodo.status == 'pending',
                    EntrustSupplierTodo.ref_type == 'shipment',
                    EntrustSupplierTodo.ref_id == shipment_id,
                )
            )
        ).scalars().all()
        for todo in todos:
            todo.status = 'completed'
            todo.completed_at = datetime.now()
            await _create_completion_notification(db, todo)
        if todos:
            await db.flush()

    @staticmethod
    async def complete_inquiry_response_on_quote(
        db: AsyncSession,
        *,
        inquiry_id: int,
        supplier_id: int,
        invitation_id: int | None = None,
        project_no: str | None = None,
        response_data: Optional[dict[str, Any]] = None,
    ) -> bool:
        """加工商提交报价后自动完成询价回复待办，并写入 Agent 通知（与接单模式一致）。"""
        todos = await _match_inquiry_response_todos(
            db,
            inquiry_id=inquiry_id,
            supplier_id=supplier_id,
            invitation_id=invitation_id,
            project_no=project_no,
        )
        for todo in todos:
            todo.status = 'completed'
            todo.response_data = response_data
            todo.completed_at = datetime.now()
        if todos:
            await db.flush()
        for todo in todos:
            try:
                await _create_completion_notification(db, todo)
            except Exception as exc:
                logger.warning('[todo] 询价回复待办完成通知失败 todo_id=%s: %s', todo.id, exc)
        return bool(todos)

    @staticmethod
    async def complete_order_accept_on_action(
        db: AsyncSession,
        *,
        order_id: int,
        supplier_id: int,
        accepted: bool,
        reason: str | None = None,
    ) -> bool:
        """加工商接单/拒单后自动完成工单接单待办。"""
        response_data: dict[str, Any] = {'accepted': accepted}
        if reason:
            response_data['reason'] = reason
        todos = await _match_order_accept_todos(
            db,
            order_id=order_id,
            supplier_id=supplier_id,
        )
        for todo in todos:
            todo.status = 'completed'
            todo.response_data = response_data
            todo.completed_at = datetime.now()
        if todos:
            await db.flush()
        for todo in todos:
            try:
                await _create_completion_notification(db, todo)
            except Exception as exc:
                logger.warning('[todo] 工单接单待办完成通知失败 todo_id=%s: %s', todo.id, exc)
        return bool(todos)

    @staticmethod
    async def reconcile_open_todos(db: AsyncSession, supplier_id: int) -> int:
        """将业务上已完成但仍显示待处理的待办静默修正为已完成（不重复发通知）。"""
        rows = (
            await db.execute(
                select(EntrustSupplierTodo).where(
                    EntrustSupplierTodo.supplier_id == supplier_id,
                    EntrustSupplierTodo.status.in_(('pending', 'processing')),
                )
            )
        ).scalars().all()
        updated = 0
        for todo in rows:
            response_data = await _resolve_stale_todo_response(db, todo, supplier_id)
            if response_data is None:
                continue
            todo.status = 'completed'
            todo.response_data = response_data
            todo.completed_at = datetime.now()
            updated += 1
        if updated:
            await db.flush()
            await db.commit()
        return updated

    @staticmethod
    async def complete_todo(
        db: AsyncSession,
        todo_id: int,
        supplier_id: int,
        response_data: Optional[dict[str, Any]] = None,
    ) -> EntrustSupplierTodo:
        """标记待办完成 + 创建采购通知"""
        todo = await _get_todo_for_supplier(db, todo_id, supplier_id)
        if todo.status == 'completed':
            return todo
        if todo.status not in {'pending', 'processing'}:
            raise ServiceException(f'待办当前状态为 {todo.status}，不可完成')

        todo.status = 'completed'
        todo.response_data = response_data
        todo.completed_at = datetime.now()
        await db.flush()

        # 创建采购人员通知
        await _create_completion_notification(db, todo)
        return todo

    @staticmethod
    async def respond_followup_todo(
        db: AsyncSession,
        todo_id: int,
        supplier_id: int,
        affects_delivery: bool,
        new_delivery_date: Optional[datetime] = None,
        remark: Optional[str] = None,
    ) -> EntrustSupplierTodo:
        """催单专用回复 — 加工商选择是否影响交期"""
        todo = await _get_todo_for_supplier(db, todo_id, supplier_id)
        if todo.todo_type != 'followup_response':
            raise ServiceException('该待办不是催单类型，无法使用催单回复')
        if todo.status not in {'pending', 'processing'}:
            raise ServiceException(f'待办当前状态为 {todo.status}，不可回复')

        response = {
            'affects_delivery': affects_delivery,
            'new_delivery_date': new_delivery_date.isoformat() if new_delivery_date else None,
            'remark': remark or '',
        }
        todo.status = 'completed'
        todo.response_data = response
        todo.completed_at = datetime.now()

        # 同步更新跟单任务
        if todo.ref_type == 'followup' and todo.ref_id:
            ft = await db.get(EntrustFollowupTask, todo.ref_id)
            if ft:
                ft.status = 'acked'
                ft.message = f"加工商回复：{'影响交期' if affects_delivery else '不影响交期'}"
                if remark:
                    ft.message += f'（{remark}）'

        await db.flush()

        # 创建采购通知（含交期影响信息）
        await _create_followup_notification(db, todo, affects_delivery, new_delivery_date, remark)
        return todo

    @staticmethod
    async def cancel_todo(
        db: AsyncSession,
        todo_id: int,
        reason: Optional[str] = None,
    ) -> None:
        """取消待办（如询价截止/工单取消时调用）"""
        todo = await db.get(EntrustSupplierTodo, todo_id)
        if todo and todo.status == 'pending':
            todo.status = 'cancelled'
            await db.flush()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _get_todo_for_supplier(
    db: AsyncSession,
    todo_id: int,
    supplier_id: int,
) -> EntrustSupplierTodo:
    todo = await db.get(EntrustSupplierTodo, todo_id)
    if not todo:
        raise ServiceException('待办不存在')
    if todo.supplier_id != supplier_id:
        raise ServiceException('无权操作该待办')
    return todo


def _todo_matches_inquiry_response(
    todo: EntrustSupplierTodo,
    *,
    inquiry_id: int,
    invitation_id: int | None,
) -> bool:
    payload = todo.payload if isinstance(todo.payload, dict) else {}
    payload_inquiry_id = payload.get('inquiryId')
    payload_invitation_id = payload.get('invitationId')

    if todo.ref_type == 'invitation' and todo.ref_id in {inquiry_id, invitation_id}:
        return True
    if payload_inquiry_id == inquiry_id:
        return True
    if invitation_id is not None and payload_invitation_id == invitation_id:
        return True
    return False


async def _match_inquiry_response_todos(
    db: AsyncSession,
    *,
    inquiry_id: int,
    supplier_id: int,
    invitation_id: int | None = None,
    project_no: str | None = None,
) -> list[EntrustSupplierTodo]:
    """匹配加工商询价回复待办，兼容 ref_id / payload 多种写法及重复询价场景。"""
    rows = (
        await db.execute(
            select(EntrustSupplierTodo).where(
                EntrustSupplierTodo.supplier_id == supplier_id,
                EntrustSupplierTodo.todo_type == 'inquiry_response',
                EntrustSupplierTodo.status.in_(('pending', 'processing')),
            ).order_by(EntrustSupplierTodo.created_at.desc())
        )
    ).scalars().all()

    matched = [
        todo for todo in rows
        if _todo_matches_inquiry_response(
            todo,
            inquiry_id=inquiry_id,
            invitation_id=invitation_id,
        )
    ]
    if matched:
        return matched

    project_no_norm = str(project_no or '').strip().upper()
    if not project_no_norm:
        return []

    project_matches = [
        todo for todo in rows
        if str((todo.payload or {}).get('projectNo') or '').strip().upper() == project_no_norm
    ]
    if not project_matches:
        return []
    if len(project_matches) == 1:
        return project_matches

    inquiry_specific = [
        todo for todo in project_matches
        if (todo.payload or {}).get('inquiryId') == inquiry_id
    ]
    if len(inquiry_specific) == 1:
        return inquiry_specific
    return [project_matches[0]]


def _todo_matches_order_accept(
    todo: EntrustSupplierTodo,
    *,
    order_id: int,
) -> bool:
    payload = todo.payload if isinstance(todo.payload, dict) else {}
    payload_order_id = payload.get('orderId')
    if todo.ref_type == 'order' and todo.ref_id == order_id:
        return True
    if payload_order_id == order_id:
        return True
    return False


async def _match_order_accept_todos(
    db: AsyncSession,
    *,
    order_id: int,
    supplier_id: int,
) -> list[EntrustSupplierTodo]:
    rows = (
        await db.execute(
            select(EntrustSupplierTodo).where(
                EntrustSupplierTodo.supplier_id == supplier_id,
                EntrustSupplierTodo.todo_type == 'order_accept',
                EntrustSupplierTodo.status.in_(('pending', 'processing')),
            ).order_by(EntrustSupplierTodo.created_at.desc())
        )
    ).scalars().all()
    return [todo for todo in rows if _todo_matches_order_accept(todo, order_id=order_id)]


async def _resolve_stale_todo_response(
    db: AsyncSession,
    todo: EntrustSupplierTodo,
    supplier_id: int,
) -> dict[str, Any] | None:
    if todo.todo_type == 'inquiry_response':
        return await _resolve_stale_inquiry_response(db, todo, supplier_id)
    if todo.todo_type == 'order_accept':
        return await _resolve_stale_order_accept(db, todo, supplier_id)
    return None


async def _resolve_stale_inquiry_response(
    db: AsyncSession,
    todo: EntrustSupplierTodo,
    supplier_id: int,
) -> dict[str, Any] | None:
    payload = todo.payload if isinstance(todo.payload, dict) else {}
    invitation_id = payload.get('invitationId')
    inquiry_id = payload.get('inquiryId') or (
        todo.ref_id if todo.ref_type == 'invitation' else None
    )

    invitation = None
    if invitation_id:
        invitation = (
            await db.execute(
                select(EntrustInvitation).where(
                    EntrustInvitation.id == invitation_id,
                    EntrustInvitation.supplier_id == supplier_id,
                )
            )
        ).scalar_one_or_none()
    elif inquiry_id:
        invitation = (
            await db.execute(
                select(EntrustInvitation).where(
                    EntrustInvitation.request_id == inquiry_id,
                    EntrustInvitation.supplier_id == supplier_id,
                    EntrustInvitation.status.in_(('quoted', 'declined')),
                ).order_by(EntrustInvitation.quoted_at.desc().nullslast(), EntrustInvitation.id.desc())
            )
        ).scalar_one_or_none()

    if invitation is None and payload.get('projectNo'):
        project_no = str(payload.get('projectNo') or '').strip()
        project = (
            await db.execute(
                select(EntrustProject).where(EntrustProject.project_no == project_no)
            )
        ).scalar_one_or_none()
        if project:
            invitation = (
                await db.execute(
                    select(EntrustInvitation)
                    .join(EntrustOutsourceRequest, EntrustInvitation.request_id == EntrustOutsourceRequest.id)
                    .where(
                        EntrustOutsourceRequest.project_id == project.id,
                        EntrustInvitation.supplier_id == supplier_id,
                        EntrustInvitation.status.in_(('quoted', 'declined')),
                    )
                    .order_by(EntrustInvitation.quoted_at.desc().nullslast(), EntrustInvitation.id.desc())
                )
            ).scalar_one_or_none()

    if invitation is None or invitation.status not in {'quoted', 'declined'}:
        return None

    if invitation.status == 'declined':
        return {
            'declined': True,
            'decline_remark': invitation.decline_remark,
        }

    quote = (
        await db.execute(
            select(EntrustQuotation).where(EntrustQuotation.invitation_id == invitation.id)
        )
    ).scalar_one_or_none()
    return {
        'unit_price': float(quote.unit_price) if quote and quote.unit_price is not None else None,
        'quotation_id': quote.id if quote else None,
        'reconciled': True,
    }


async def _resolve_stale_order_accept(
    db: AsyncSession,
    todo: EntrustSupplierTodo,
    supplier_id: int,
) -> dict[str, Any] | None:
    payload = todo.payload if isinstance(todo.payload, dict) else {}
    order_id = payload.get('orderId') or (todo.ref_id if todo.ref_type == 'order' else None)
    if not order_id:
        return None
    order = (
        await db.execute(
            select(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.id == order_id,
                EntrustOutsourceOrder.supplier_id == supplier_id,
            )
        )
    ).scalar_one_or_none()
    if order is None:
        return None
    if order.status == ORDER_STATUS_REJECTED:
        return {'accepted': False, 'reconciled': True}
    if order.stage != 'pending_accept':
        return {'accepted': True, 'reconciled': True}
    return None


async def _resolve_supplier_name(db: AsyncSession, supplier_id: int) -> str:
    supplier = await db.get(EntrustSupplier, supplier_id)
    return supplier.name if supplier else f'加工方#{supplier_id}'


async def _resolve_target_user_id(db: AsyncSession, todo: EntrustSupplierTodo) -> Optional[int]:
    """从待办的 created_by 获取采购人员 user_id"""
    return todo.created_by


async def _notify_processor_material_shipped(
    db: AsyncSession,
    *,
    supplier_id: int,
    order_no: str,
    project_no: str,
    order_id: int,
    project_id: int,
    shipment_id: int,
    shipment_no: str,
) -> None:
    """原料发货后通知加工方账号：Agent 对话轮询通知。"""
    from module_ai.service.agent_notification_service import AgentNotificationService
    from module_entrust.service.chat_notify_service import ChatNotifyService

    processor_user_id = await ChatNotifyService._supplier_login_user_id(db, supplier_id)
    if not processor_user_id:
        return

    supplier_name = await _resolve_supplier_name(db, supplier_id)
    prompt = f'{order_no} 确认收料' if order_no else '确认收料'
    payload = {
        'orderNo': order_no,
        'orderId': order_id,
        'projectNo': project_no,
        'projectId': project_id,
        'shipmentId': shipment_id,
        'shipmentNo': shipment_no,
        'uiActions': [
            {
                'id': f'confirm-material-{shipment_id}',
                'title': f'确认收料 {shipment_no}',
                'description': '前往原料收货页确认收料',
                'actionType': 'chat.suggested_question.send',
                'prompt': prompt,
                'riskLevel': 'medium',
            },
        ],
    }
    await AgentNotificationService.create_notification(
        db,
        target_user_id=processor_user_id,
        supplier_id=supplier_id,
        supplier_name=supplier_name,
        notification_type='material_shipment_pending',
        title=f'来料待确认：{shipment_no}',
        message=f'项目 {project_no or "—"} 工单 {order_no} 已发出原料 {shipment_no}，请确认收料。',
        payload=payload,
    )


async def _create_completion_notification(
    db: AsyncSession,
    todo: EntrustSupplierTodo,
) -> None:
    """待办完成时创建采购通知"""
    target_user_id = await _resolve_target_user_id(db, todo)
    if not target_user_id:
        return

    supplier_name = await _resolve_supplier_name(db, todo.supplier_id)
    notif_type, action_label = NOTIFICATION_TYPE_MAP.get(
        todo.todo_type, (todo.todo_type, '已完成'),
    )

    # 构建下一步操作按钮 payload
    response = todo.response_data or {}
    is_order_rejected = todo.todo_type == 'order_accept' and _is_order_reject_response(response)
    if is_order_rejected:
        notif_type, action_label = NOTIFICATION_TYPE_MAP['order_reject']

    payload = todo.payload or {}
    ref_no = payload.get('projectNo') or payload.get('orderNo') or ''
    order_no, order_id = _extract_order_ref(payload, todo)
    ui_actions = _build_next_step_actions(
        'order_reject' if is_order_rejected else todo.todo_type,
        ref_no,
        order_no=order_no,
        order_id=order_id,
    )

    title = f'{supplier_name} {action_label}'
    if todo.todo_type == 'inquiry_response':
        unit_price = response.get('unit_price')
        price_label = f'¥{unit_price}' if unit_price is not None else '待确认'
        message_parts = [f'{supplier_name} 已提交报价，单价 {price_label}']
        if ref_no:
            message_parts.append(f'项目 {ref_no}')
        delivery_date = response.get('delivery_date')
        if delivery_date:
            message_parts.append(f'交期 {delivery_date}')
        if response.get('quotation_id'):
            payload = {
                **payload,
                'quotationId': response.get('quotation_id'),
                'unitPrice': unit_price,
                'deliveryDate': delivery_date,
            }
    elif is_order_rejected:
        message_parts = ['工单已拒绝接单']
        if ref_no:
            message_parts.append(f'关联：{ref_no}')
        reason = _order_reject_reason(response)
        if reason:
            message_parts.append(f'原因：{reason}')
    else:
        message_parts = [f'{TODO_TYPE_LABELS.get(todo.todo_type, todo.todo_type)}已完成']
        if ref_no:
            message_parts.append(f'关联：{ref_no}')
        response_summary = _summarize_response(todo.response_data)
        if response_summary:
            message_parts.append(response_summary)

    notification = EntrustAgentNotification(
        target_user_id=target_user_id,
        supplier_id=todo.supplier_id,
        supplier_name=supplier_name,
        notification_type=notif_type,
        title=title,
        message='；'.join(message_parts),
        payload={'uiActions': ui_actions, 'todoType': todo.todo_type, **payload},
        status='unread',
    )
    db.add(notification)
    await db.flush()


async def _create_followup_notification(
    db: AsyncSession,
    todo: EntrustSupplierTodo,
    affects_delivery: bool,
    new_delivery_date: Optional[datetime],
    remark: Optional[str],
) -> None:
    """催单回复创建采购通知"""
    target_user_id = await _resolve_target_user_id(db, todo)
    if not target_user_id:
        return

    supplier_name = await _resolve_supplier_name(db, todo.supplier_id)
    payload = todo.payload or {}
    order_no, order_id = _extract_order_ref(payload, todo)

    if affects_delivery:
        title = f'{supplier_name} 回复：影响交期'
        date_str = new_delivery_date.strftime('%Y-%m-%d') if new_delivery_date else '未提供'
        message = f'加工商回复催单：影响交期，新交期 {date_str}'
        if remark:
            message += f'（{remark}）'
    else:
        title = f'{supplier_name} 回复：不影响交期'
        message = '加工商回复催单：不影响交期'
        if remark:
            message += f'（{remark}）'

    ui_actions = []
    view_action = _build_order_view_action(
        ref_no=order_no,
        order_id=order_id,
        prompt=f'{order_no} 进度怎么样' if order_no else None,
    )
    if view_action:
        ui_actions.append(view_action)

    notification = EntrustAgentNotification(
        target_user_id=target_user_id,
        supplier_id=todo.supplier_id,
        supplier_name=supplier_name,
        notification_type='followup_responded',
        title=title,
        message=message,
        payload={
            'uiActions': ui_actions,
            'affectsDelivery': affects_delivery,
            'newDeliveryDate': new_delivery_date.isoformat() if new_delivery_date else None,
            'orderNo': order_no,
            'orderId': order_id,
        },
        status='unread',
    )
    db.add(notification)
    await db.flush()
    if notification.id and ui_actions:
        enriched = []
        for item in ui_actions:
            if item.get('actionType') in {CONVERSATION_FOCUS_ACTION, ERP_PAGE_OPEN_ACTION}:
                enriched.append(
                    _build_order_view_action(
                        ref_no=order_no,
                        order_id=order_id,
                        notification_id=int(notification.id),
                        prompt=item.get('prompt'),
                    )
                )
            else:
                enriched.append(item)
        notification.payload = {
            **(notification.payload or {}),
            'uiActions': enriched,
        }
        await db.flush()


def _build_next_step_actions(
    todo_type: str,
    ref_no: str,
    *,
    order_no: str = '',
    order_id: int | None = None,
) -> list[dict[str, Any]]:
    """根据待办类型构建下一步快捷操作"""
    if not ref_no and not order_no and not order_id:
        return []
    actions: list[dict[str, Any]] = []
    if todo_type == 'inquiry_response':
        actions.append({
            'id': f'view-quote-{ref_no}',
            'title': f'查看 {ref_no} 报价' if ref_no else '查看报价',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 查看报价' if ref_no else '查看报价',
            'riskLevel': 'low',
        })
        actions.append(
            _build_erp_page_open_action(
                action_id=f'check-quotes-{ref_no}',
                title=f'查看 {ref_no} 报价',
                route_path='/outsource/inquiry',
                route_query={'projectNo': ref_no, 'from': 'agent'},
                description=f'打开项目 {ref_no} 的询价/报价页',
            )
        )
        actions.append({
            'id': f'award-{ref_no}',
            'title': f'定标 {ref_no}',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 定标',
            'riskLevel': 'medium',
        })
    elif todo_type == 'order_accept':
        view_action = _build_order_view_action(ref_no=order_no or ref_no, order_id=order_id)
        if view_action:
            actions.append(view_action)
        ship_path, ship_query = _resolve_material_ship_nav(
            ref_no=order_no or ref_no,
            order_id=order_id,
        )
        actions.append(
            _build_erp_page_open_action(
                action_id=f'ship-material-{order_no or ref_no}',
                title=f'发料 {order_no or ref_no}',
                route_path=ship_path,
                route_query=ship_query,
                description='打开原料发货页',
                risk_level='medium',
            )
        )
    elif todo_type == 'order_reject':
        view_action = _build_order_view_action(ref_no=order_no or ref_no, order_id=order_id)
        if view_action:
            actions.append(view_action)
        if ref_no:
            actions.append({
                'id': f'reaward-{ref_no}',
                'title': f'重新定标 {ref_no}',
                'actionType': 'chat.suggested_question.send',
                'prompt': f'{ref_no} 重新定标',
                'riskLevel': 'medium',
            })
    elif todo_type == 'material_receipt_confirm':
        view_action = _build_order_view_action(ref_no=order_no or ref_no, order_id=order_id)
        if view_action:
            actions.append(view_action)
    return actions


def _summarize_response(response_data: Optional[dict[str, Any]]) -> str:
    if not response_data:
        return ''
    parts = []
    for key, val in response_data.items():
        if val is not None and val != '':
            parts.append(f'{key}: {val}')
    return '；'.join(parts[:3])


def _is_order_reject_response(response_data: Optional[dict[str, Any]]) -> bool:
    if not response_data:
        return False
    accepted = response_data.get('accepted')
    if accepted is False:
        return True
    if isinstance(accepted, str) and accepted.strip().lower() in {'false', '0', 'no', 'reject', 'rejected'}:
        return True
    for key in ('action', 'decision', 'replyType', 'reply_type', 'status'):
        value = str(response_data.get(key) or '').strip().lower()
        if value in {'reject', 'rejected', 'reject_order', 'order_reject', 'order_rejected'}:
            return True
    return False


def _order_reject_reason(response_data: Optional[dict[str, Any]]) -> str:
    if not response_data:
        return ''
    for key in ('reason', 'rejectReason', 'reject_reason', 'remark', 'message'):
        value = response_data.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ''


def _todo_to_dict(todo: EntrustSupplierTodo) -> dict[str, Any]:
    return {
        'id': todo.id,
        'supplierId': todo.supplier_id,
        'todoType': todo.todo_type,
        'todoTypeLabel': TODO_TYPE_LABELS.get(todo.todo_type, todo.todo_type),
        'title': todo.title,
        'description': todo.description,
        'refType': todo.ref_type,
        'refId': todo.ref_id,
        'status': todo.status,
        'statusLabel': TODO_STATUS_LABELS.get(str(todo.status or ''), str(todo.status or '')),
        'bellSeen': bool(todo.bell_seen),
        'dueAt': todo.due_at.isoformat() if todo.due_at else None,
        'remindAfterHours': todo.remind_after_hours,
        'remindCount': todo.remind_count,
        'lastRemindedAt': todo.last_reminded_at.isoformat() if todo.last_reminded_at else None,
        'payload': todo.payload,
        'responseData': todo.response_data,
        'createdAt': todo.created_at.isoformat() if todo.created_at else None,
        'completedAt': todo.completed_at.isoformat() if todo.completed_at else None,
    }
