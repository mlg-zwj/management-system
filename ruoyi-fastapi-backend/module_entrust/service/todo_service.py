"""
加工商待办 Service — 统一待办生命周期管理
"""
import logging
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_entrust.entity.do.entrust_do import (
    EntrustSupplierTodo,
    EntrustAgentNotification,
    EntrustSupplier,
    EntrustFollowupTask,
)
from module_entrust.entity.vo.supplier_todo_vo import (
    SupplierTodoCreateModel,
    SupplierTodoStatsModel,
)

logger = logging.getLogger(__name__)

TODO_TYPE_LABELS = {
    'inquiry_response': '询价回复',
    'order_accept': '工单接单',
    'followup_response': '催单回复',
    'progress_report': '进度上报',
    'material_receipt_confirm': '来料确认',
}

NOTIFICATION_TYPE_MAP = {
    'inquiry_response': ('quotation_submitted', '已提交报价'),
    'order_accept': ('order_accepted', '已确认接单'),
    'order_reject': ('order_rejected', '已拒绝接单'),
    'followup_response': ('followup_responded', '已回复催单'),
    'progress_report': ('progress_reported', '已上报进度'),
    'material_receipt_confirm': ('material_received', '已确认收料'),
}


class SupplierTodoService:
    """加工商统一待办服务"""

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
        conditions = [EntrustSupplierTodo.supplier_id == supplier_id]
        if status:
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
            if status_val == 'pending':
                type_counts[todo_type] = type_counts.get(todo_type, 0) + cnt
                stats.pending += cnt

        stats.inquiry_response = type_counts.get('inquiry_response', 0)
        stats.order_accept = type_counts.get('order_accept', 0)
        stats.followup_response = type_counts.get('followup_response', 0)
        stats.progress_report = type_counts.get('progress_report', 0)
        stats.material_receipt_confirm = type_counts.get('material_receipt_confirm', 0)
        stats.total = stats.pending
        return stats

    @staticmethod
    async def create_todo(db: AsyncSession, data: SupplierTodoCreateModel) -> EntrustSupplierTodo:
        """创建待办（供 action skill / followup skill 调用）"""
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
    async def complete_todo(
        db: AsyncSession,
        todo_id: int,
        supplier_id: int,
        response_data: Optional[dict[str, Any]] = None,
    ) -> EntrustSupplierTodo:
        """标记待办完成 + 创建采购通知"""
        todo = await _get_todo_for_supplier(db, todo_id, supplier_id)
        if todo.status != 'pending':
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
        if todo.status != 'pending':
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


async def _resolve_supplier_name(db: AsyncSession, supplier_id: int) -> str:
    supplier = await db.get(EntrustSupplier, supplier_id)
    return supplier.name if supplier else f'加工方#{supplier_id}'


async def _resolve_target_user_id(db: AsyncSession, todo: EntrustSupplierTodo) -> Optional[int]:
    """从待办的 created_by 获取采购人员 user_id"""
    return todo.created_by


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
    payload = todo.payload or {}
    ref_no = payload.get('projectNo') or payload.get('orderNo') or ''
    ui_actions = _build_next_step_actions(todo.todo_type, ref_no)

    title = f'{supplier_name} {action_label}'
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
    order_no = payload.get('orderNo') or ''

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
    if order_no:
        ui_actions.append({
            'id': f'check-order-{order_no}',
            'title': f'查看 {order_no}',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{order_no} 进度怎么样',
            'riskLevel': 'low',
        })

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
        },
        status='unread',
    )
    db.add(notification)
    await db.flush()


def _build_next_step_actions(todo_type: str, ref_no: str) -> list[dict[str, Any]]:
    """根据待办类型构建下一步快捷操作"""
    if not ref_no:
        return []
    actions = []
    if todo_type == 'inquiry_response':
        actions.append({
            'id': f'check-quotes-{ref_no}',
            'title': f'查看 {ref_no} 报价',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 查看报价',
            'riskLevel': 'low',
        })
        actions.append({
            'id': f'award-{ref_no}',
            'title': f'定标 {ref_no}',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 定标',
            'riskLevel': 'medium',
        })
    elif todo_type == 'order_accept':
        actions.append({
            'id': f'ship-material-{ref_no}',
            'title': f'发料 {ref_no}',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 发料',
            'riskLevel': 'medium',
        })
    elif todo_type == 'material_receipt_confirm':
        actions.append({
            'id': f'check-progress-{ref_no}',
            'title': f'查看 {ref_no} 进度',
            'actionType': 'chat.suggested_question.send',
            'prompt': f'{ref_no} 进度怎么样',
            'riskLevel': 'low',
        })
    return actions


def _summarize_response(response_data: Optional[dict[str, Any]]) -> str:
    if not response_data:
        return ''
    parts = []
    for key, val in response_data.items():
        if val is not None and val != '':
            parts.append(f'{key}: {val}')
    return '；'.join(parts[:3])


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
        'dueAt': todo.due_at.isoformat() if todo.due_at else None,
        'remindAfterHours': todo.remind_after_hours,
        'remindCount': todo.remind_count,
        'lastRemindedAt': todo.last_reminded_at.isoformat() if todo.last_reminded_at else None,
        'payload': todo.payload,
        'responseData': todo.response_data,
        'createdAt': todo.created_at.isoformat() if todo.created_at else None,
        'completedAt': todo.completed_at.isoformat() if todo.completed_at else None,
    }
