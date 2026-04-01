from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.notice_do import SysNotice
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_report_do import WorkReport


class ProductionDashboardService:
    """
    生产驾驶舱第一阶段服务
    """

    @classmethod
    async def get_overview_services(cls, db: AsyncSession, period_type: str | None = None) -> dict[str, Any]:
        start_time, end_time = cls._resolve_period(period_type)

        base_conditions = [WorkOrder.is_deleted == 0]
        if start_time:
            base_conditions.append(WorkOrder.created_at >= start_time)
        if end_time:
            base_conditions.append(WorkOrder.created_at <= end_time)

        total_count = await cls._count_work_orders(db, base_conditions)
        pending_schedule_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.schedule_status == 0])
        scheduled_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.schedule_status == 1])
        in_progress_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.status == 1])
        completed_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.status == 3])
        abnormal_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.abnormal_status == 1])
        rework_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.is_rework_order == 1])
        reschedule_pending_count = await cls._count_work_orders(
            db, base_conditions + [WorkOrder.reschedule_request_status == 1]
        )
        design_impact_count = await cls._count_work_orders(
            db, base_conditions + [WorkOrder.design_change_impact_flag == 1]
        )

        completion_rate = round((completed_count / total_count) * 100, 2) if total_count else 0

        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        today_started = await cls._count_work_orders(
            db,
            [WorkOrder.is_deleted == 0, WorkOrder.actual_start_time >= today_start, WorkOrder.actual_start_time < today_end],
        )
        today_completed = await cls._count_work_orders(
            db,
            [WorkOrder.is_deleted == 0, WorkOrder.actual_end_time >= today_start, WorkOrder.actual_end_time < today_end],
        )

        report_hours = await cls._sum_report_hours(db, today_start, today_end)

        todo_items = await cls._get_todo_items(db)
        latest_actions = await cls._get_latest_actions(db)
        notices = await cls._get_latest_notices(db)

        return {
            'periodType': period_type or 'month',
            'summary': {
                'totalWorkOrders': total_count,
                'pendingScheduleWorkOrders': pending_schedule_count,
                'scheduledWorkOrders': scheduled_count,
                'inProgressWorkOrders': in_progress_count,
                'completedWorkOrders': completed_count,
                'completionRate': completion_rate,
            },
            'execution': {
                'todayStartedWorkOrders': today_started,
                'todayCompletedWorkOrders': today_completed,
                'reportHours': float(report_hours),
            },
            'abnormal': {
                'abnormalWorkOrders': abnormal_count,
                'reworkWorkOrders': rework_count,
                'pendingRescheduleRequests': reschedule_pending_count,
                'designImpactWorkOrders': design_impact_count,
            },
            'todoItems': todo_items,
            'latestActions': latest_actions,
            'notices': notices,
        }

    @classmethod
    async def get_bom_placeholder_services(cls, db: AsyncSession) -> dict[str, Any]:
        """
        生产驾驶舱第二阶段预留：BOM 齐套与缺料占位接口
        当前不接真实 BOM 逻辑，仅返回统一结构，待 BOM 模块正式接入后替换实现。
        """
        return {
            'connected': False,
            'materialCompleteMolds': 0,
            'shortageMolds': 0,
            'shortageParts': 0,
            'blockedWorkOrders': 0,
            'completeRate': 0,
            'todayInboundAffectedWorkOrders': 0,
            'message': 'BOM模块未正式接入，当前为驾驶舱第二阶段预留接口',
        }

    @classmethod
    async def _count_work_orders(cls, db: AsyncSession, conditions: list) -> int:
        query = select(func.count('*')).select_from(WorkOrder).where(*conditions)
        result = await db.execute(query)
        return result.scalar() or 0

    @classmethod
    async def _sum_report_hours(cls, db: AsyncSession, start_time: datetime, end_time: datetime) -> float:
        query = (
            select(func.coalesce(func.sum(WorkReport.work_hours), 0))
            .select_from(WorkReport)
            .where(WorkReport.created_at >= start_time, WorkReport.created_at < end_time)
        )
        result = await db.execute(query)
        return result.scalar() or 0

    @classmethod
    async def _get_todo_items(cls, db: AsyncSession) -> list[dict[str, Any]]:
        query = (
            select(WorkOrder)
            .where(
                WorkOrder.is_deleted == 0,
                or_(
                    WorkOrder.schedule_status == 0,
                    WorkOrder.abnormal_status.in_([1, 2, 3]),
                    WorkOrder.reschedule_request_status == 1,
                ),
            )
            .order_by(WorkOrder.priority.desc(), WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
            .limit(8)
        )
        rows = (await db.execute(query)).scalars().all()
        todo_items = []
        for item in rows:
            todo_items.append(
                {
                    'id': item.id,
                    'orderNo': item.order_no,
                    'moldNo': item.mold_no,
                    'partName': item.part_name,
                    'scheduleStatus': item.schedule_status,
                    'status': item.status,
                    'abnormalStatus': item.abnormal_status,
                    'rescheduleRequestStatus': item.reschedule_request_status,
                }
            )
        return todo_items

    @classmethod
    async def _get_latest_actions(cls, db: AsyncSession) -> list[dict[str, Any]]:
        order_query = (
            select(WorkOrder.id, WorkOrder.order_no, WorkOrder.updated_at, WorkOrder.status, WorkOrder.schedule_status)
            .where(WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
            .limit(6)
        )
        report_query = (
            select(WorkReport.id, WorkReport.order_no, WorkReport.created_at, WorkReport.report_type)
            .order_by(WorkReport.created_at.desc(), WorkReport.id.desc())
            .limit(6)
        )

        order_rows = (await db.execute(order_query)).all()
        report_rows = (await db.execute(report_query)).all()

        actions: list[dict[str, Any]] = []
        for row in order_rows:
            actions.append(
                {
                    'id': f'order-{row.id}',
                    'type': 'work_order',
                    'title': f'工单 {row.order_no} 状态更新',
                    'time': row.updated_at,
                    'meta': {
                        'status': row.status,
                        'scheduleStatus': row.schedule_status,
                    },
                }
            )
        report_type_map = {1: '开工', 2: '报工', 3: '完工', 4: '暂停'}
        for row in report_rows:
            actions.append(
                {
                    'id': f'report-{row.id}',
                    'type': 'work_report',
                    'title': f'工单 {row.order_no} {report_type_map.get(row.report_type, "报工")}',
                    'time': row.created_at,
                    'meta': {
                        'reportType': row.report_type,
                    },
                }
            )
        actions.sort(key=lambda item: item.get('time') or datetime.min, reverse=True)
        return actions[:8]

    @classmethod
    async def _get_latest_notices(cls, db: AsyncSession) -> list[dict[str, Any]]:
        query = (
            select(SysNotice)
            .where(SysNotice.status == '0', SysNotice.notice_type == '1')
            .order_by(SysNotice.create_time.desc().nullslast(), SysNotice.notice_id.desc())
            .limit(5)
        )
        rows = (await db.execute(query)).scalars().all()
        notices = []
        for item in rows:
            content = ''
            if item.notice_content:
                try:
                    content = item.notice_content.decode('utf-8', errors='ignore')
                except Exception:
                    content = ''
            notices.append(
                {
                    'id': item.notice_id,
                    'title': item.notice_title,
                    'content': content[:120],
                    'createTime': item.create_time,
                    'remark': item.remark,
                }
            )
        return notices

    @classmethod
    def _resolve_period(cls, period_type: str | None) -> tuple[datetime | None, datetime | None]:
        now = datetime.now()
        period = (period_type or 'month').lower()
        if period == 'today':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            return start, end
        if period == 'yesterday':
            end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            start = end - timedelta(days=1)
            return start, end
        if period == 'week':
            start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
            return start, end
        if period == '7days':
            return now - timedelta(days=7), now
        if period == '30days':
            return now - timedelta(days=30), now
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
