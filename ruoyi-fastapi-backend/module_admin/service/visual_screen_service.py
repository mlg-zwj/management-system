from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.project_do import Project
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.work_order_vo import WorkOrderCandidateQueryModel
from module_admin.service.work_order_service import WorkOrderService


class VisualScreenService:
    """Production operations visual screen service."""

    STATUS_LABELS = {
        0: '待开工',
        1: '进行中',
        2: '已暂停',
        3: '已完工',
        4: '已关闭',
        5: '待质检',
    }

    STATUS_TONES = {
        0: 'info',
        1: 'primary',
        2: 'warning',
        3: 'success',
        4: 'danger',
        5: 'warning',
    }

    RISK_PRIORITY = ['overdue', 'abnormal', 'reschedule', 'designImpact', 'rework', 'paused', 'schedulePending']
    RISK_TITLES = {
        'overdue': '超期风险',
        'abnormal': '异常挂起',
        'reschedule': '重排申请',
        'designImpact': '设变影响',
        'rework': '返工跟踪',
        'paused': '暂停工单',
        'schedulePending': '待排产',
    }

    @classmethod
    async def get_visual_screen_overview_services(
        cls, db: AsyncSession, period_type: str | None = None
    ) -> dict[str, Any]:
        board_overview = await WorkOrderService.get_work_order_board_overview_services(db, period_type)
        generated_at = datetime.now()

        summary = dict(board_overview.get('summary') or {})
        period_conditions = cls._period_conditions(period_type)
        summary['pausedWorkOrders'] = await cls._count_work_orders(
            db, [WorkOrder.is_deleted == 0, WorkOrder.status == 2, *period_conditions]
        )
        summary['closedWorkOrders'] = await cls._count_work_orders(
            db, [WorkOrder.is_deleted == 0, WorkOrder.status == 4, *period_conditions]
        )
        summary['pendingQualityWorkOrders'] = await cls._count_work_orders(
            db, [WorkOrder.is_deleted == 0, WorkOrder.status == 5, *period_conditions]
        )
        summary['overdueWorkOrders'] = await cls._count_work_orders(
            db, cls._risk_conditions('overdue') + period_conditions
        )

        return {
            'generatedAt': generated_at,
            'periodType': board_overview.get('periodType') or period_type or 'month',
            'summary': summary,
            'execution': board_overview.get('execution') or {},
            'abnormal': board_overview.get('abnormal') or {},
            'statusDistribution': await cls._build_status_distribution(db, period_type),
            'trend': await cls._build_trend(db),
            'cascade': await cls._build_cascade(db, period_type),
            'broadcast': {
                'todoItems': board_overview.get('todoItems') or [],
                'latestActions': board_overview.get('latestActions') or [],
                'notices': board_overview.get('notices') or [],
            },
        }

    @classmethod
    async def get_visual_screen_risk_list_services(
        cls, db: AsyncSession, limit: int = 20, period_type: str | None = None
    ) -> dict[str, Any]:
        now = datetime.now()
        limit = max(1, min(int(limit or 20), 50))
        period_conditions = cls._period_conditions(period_type)
        rows = (
            await db.execute(
                select(WorkOrder)
                .where(
                    WorkOrder.is_deleted == 0,
                    cls._risk_or_condition(),
                    *period_conditions,
                )
                .order_by(WorkOrder.priority.desc(), WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
                .limit(limit)
            )
        ).scalars().all()

        risk_rows = [cls._build_risk_row(item, now) for item in rows]
        risk_rows = [item for item in risk_rows if item is not None]
        summary = await cls._build_risk_summary(db, period_type)
        return {
            'generatedAt': now,
            'periodType': period_type or 'month',
            'summary': summary,
            'riskMatrix': await cls._build_risk_matrix(db, summary, period_type),
            'blockSource': await cls._build_block_source(db, period_type),
            'rows': risk_rows,
        }

    @classmethod
    async def _count_work_orders(cls, db: AsyncSession, conditions: list[Any]) -> int:
        return await WorkOrderService._count_work_orders(db, conditions)

    @classmethod
    async def _build_cascade(cls, db: AsyncSession, period_type: str | None = None) -> dict[str, Any]:
        period_conditions = cls._period_conditions(period_type)
        rows = (
            await db.execute(
                select(
                    Project.contract_no,
                    Project.project_no,
                    Project.project_name,
                    WorkOrder.mold_id,
                    WorkOrder.mold_no,
                    Mold.mold_name,
                    WorkOrder.part_id,
                    WorkOrder.part_no,
                    WorkOrder.part_name,
                    func.count(WorkOrder.id).label('work_order_count'),
                    func.sum(case((WorkOrder.status == 1, 1), else_=0)).label('in_progress_count'),
                    func.sum(case((WorkOrder.status == 3, 1), else_=0)).label('completed_count'),
                    func.sum(case((WorkOrder.schedule_status == 0, 1), else_=0)).label('pending_schedule_count'),
                    func.sum(case((WorkOrder.abnormal_status > 0, 1), else_=0)).label('abnormal_count'),
                )
                .select_from(WorkOrder)
                .outerjoin(Project, Project.project_no == WorkOrder.project_no)
                .outerjoin(Mold, Mold.id == WorkOrder.mold_id)
                .where(WorkOrder.is_deleted == 0, *period_conditions)
                .group_by(
                    Project.contract_no,
                    Project.project_no,
                    Project.project_name,
                    WorkOrder.mold_id,
                    WorkOrder.mold_no,
                    Mold.mold_name,
                    WorkOrder.part_id,
                    WorkOrder.part_no,
                    WorkOrder.part_name,
                )
                .order_by(func.count(WorkOrder.id).desc())
                .limit(80)
            )
        ).mappings().all()

        contracts: dict[str, dict[str, Any]] = {}
        for row in rows:
            contract_no = row.get('contract_no') or '未关联合同'
            project_no = row.get('project_no') or '未关联项目'
            mold_no = row.get('mold_no') or '未关联模具'
            part_no = row.get('part_no') or '未关联零件'
            contract = contracts.setdefault(
                contract_no,
                {
                    'key': f'contract:{contract_no}',
                    'level': 'contract',
                    'label': contract_no,
                    'workOrderCount': 0,
                    'inProgressCount': 0,
                    'completedCount': 0,
                    'pendingScheduleCount': 0,
                    'abnormalCount': 0,
                    'projects': {},
                },
            )
            project = contract['projects'].setdefault(
                project_no,
                {
                    'key': f'{contract["key"]}:project:{project_no}',
                    'level': 'project',
                    'label': project_no,
                    'name': row.get('project_name') or '',
                    'workOrderCount': 0,
                    'inProgressCount': 0,
                    'completedCount': 0,
                    'pendingScheduleCount': 0,
                    'abnormalCount': 0,
                    'molds': {},
                },
            )
            mold = project['molds'].setdefault(
                mold_no,
                {
                    'key': f'{project["key"]}:mold:{mold_no}',
                    'level': 'mold',
                    'label': mold_no,
                    'id': row.get('mold_id'),
                    'name': row.get('mold_name') or '',
                    'workOrderCount': 0,
                    'inProgressCount': 0,
                    'completedCount': 0,
                    'pendingScheduleCount': 0,
                    'abnormalCount': 0,
                    'parts': {},
                },
            )
            part = mold['parts'].setdefault(
                part_no,
                {
                    'key': f'{mold["key"]}:part:{part_no}',
                    'level': 'part',
                    'label': part_no,
                    'id': row.get('part_id'),
                    'name': row.get('part_name') or '',
                    'workOrderCount': 0,
                    'inProgressCount': 0,
                    'completedCount': 0,
                    'pendingScheduleCount': 0,
                    'abnormalCount': 0,
                },
            )
            counts = {
                'workOrderCount': int(row.get('work_order_count') or 0),
                'inProgressCount': int(row.get('in_progress_count') or 0),
                'completedCount': int(row.get('completed_count') or 0),
                'pendingScheduleCount': int(row.get('pending_schedule_count') or 0),
                'abnormalCount': int(row.get('abnormal_count') or 0),
            }
            for target in (contract, project, mold, part):
                for key, value in counts.items():
                    target[key] += value

        def sort_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return sorted(items, key=lambda item: int(item.get('workOrderCount') or 0), reverse=True)

        contract_items: list[dict[str, Any]] = []
        for contract in contracts.values():
            projects = []
            for project in contract.pop('projects').values():
                molds = []
                for mold in project.pop('molds').values():
                    mold['parts'] = sort_items(list(mold.pop('parts').values()))
                    molds.append(mold)
                project['molds'] = sort_items(molds)
                projects.append(project)
            contract['projects'] = sort_items(projects)
            contract_items.append(contract)

        return {
            'periodType': period_type or 'month',
            'contracts': sort_items(contract_items),
        }

    @classmethod
    async def _build_risk_summary(cls, db: AsyncSession, period_type: str | None = None) -> list[dict[str, Any]]:
        summary = []
        period_conditions = cls._period_conditions(period_type)
        for risk_type in cls.RISK_PRIORITY:
            summary.append(
                {
                    'riskType': risk_type,
                    'label': cls.RISK_TITLES[risk_type],
                    'count': await cls._count_work_orders(db, cls._risk_conditions(risk_type) + period_conditions),
                }
            )
        return summary

    @classmethod
    async def _build_risk_matrix(
        cls, db: AsyncSession, summary: list[dict[str, Any]], period_type: str | None = None
    ) -> list[list[dict[str, Any]]]:
        count_map = {item['riskType']: int(item.get('count') or 0) for item in summary}
        period_conditions = cls._period_conditions(period_type)
        pending_quality = await cls._count_work_orders(
            db, [WorkOrder.is_deleted == 0, WorkOrder.status == 5] + period_conditions
        )
        outsource_pending = await cls._count_work_orders(
            db, [WorkOrder.is_deleted == 0, WorkOrder.source_type == 'outsource'] + period_conditions
        )
        return [
            [
                {
                    'title': '受设变影响',
                    'count': count_map.get('designImpact', 0),
                    'desc': '图纸/BOM 变更待同步',
                    'level': 'is-mid',
                },
                {
                    'title': '齐套阻塞',
                    'count': count_map.get('schedulePending', 0),
                    'desc': '待排产/齐套前置阻塞',
                    'level': 'is-warn',
                },
                {
                    'title': '异常挂起',
                    'count': count_map.get('abnormal', 0),
                    'desc': '设备 / 工艺 / 质量异常',
                    'level': 'is-high',
                },
            ],
            [
                {
                    'title': '返工工单',
                    'count': count_map.get('rework', 0),
                    'desc': '整修闭环待完成',
                    'level': 'is-low',
                },
                {
                    'title': '即将延期',
                    'count': count_map.get('overdue', 0),
                    'desc': '已超期或交期风险工单',
                    'level': 'is-warn',
                },
                {
                    'title': '待处理重排',
                    'count': count_map.get('reschedule', 0),
                    'desc': '计划调整待确认',
                    'level': 'is-low',
                },
            ],
            [
                {
                    'title': '排产待确认',
                    'count': count_map.get('schedulePending', 0),
                    'desc': '资源窗口待锁定',
                    'level': 'is-low',
                },
                {
                    'title': '质检排队',
                    'count': pending_quality,
                    'desc': '待检工单排队中',
                    'level': 'is-low',
                },
                {
                    'title': '外协待回厂',
                    'count': outsource_pending,
                    'desc': '外协件到厂节拍波动',
                    'level': 'is-low',
                },
            ],
        ]

    @classmethod
    async def _build_block_source(cls, db: AsyncSession, period_type: str | None = None) -> dict[str, Any]:
        candidates = await WorkOrderService.get_work_order_candidate_list_services(db, WorkOrderCandidateQueryModel())
        total_parts = len(candidates)
        complete_parts = 0
        blocked_part_keys: set[str] = set()
        missing_nc_program = 0
        missing_material = 0
        for index, item in enumerate(candidates):
            order_key = str(
                getattr(item, 'part_id', None)
                or getattr(item, 'partId', None)
                or getattr(item, 'part_no', None)
                or getattr(item, 'partNo', None)
                or index
            )
            block_code = str(getattr(item, 'block_code', None) or getattr(item, 'blockCode', None) or '').strip()
            nc_status = str(
                getattr(item, 'nc_program_status', None) or getattr(item, 'ncProgramStatus', None) or ''
            ).strip()
            selectable = bool(getattr(item, 'selectable', False))
            shortage_item_count = int(getattr(item, 'shortage_item_count', None) or getattr(item, 'shortageItemCount', 0) or 0)
            simulated_plan_quantity = float(
                getattr(item, 'simulated_plan_quantity', None) or getattr(item, 'simulatedPlanQuantity', 0) or 0
            )
            remaining_quantity = float(getattr(item, 'remaining_quantity', None) or getattr(item, 'remainingQuantity', 0) or 0)
            if block_code == 'missing_program' or nc_status == 'missing_program':
                missing_nc_program += 1
                blocked_part_keys.add(order_key)
            if block_code == 'material_shortage' or (shortage_item_count > 0 and simulated_plan_quantity < remaining_quantity):
                missing_material += 1
                blocked_part_keys.add(order_key)
            if selectable and nc_status != 'missing_program' and not (
                block_code == 'material_shortage' or (shortage_item_count > 0 and simulated_plan_quantity < remaining_quantity)
            ):
                complete_parts += 1
        blocked_parts = len(blocked_part_keys)
        items = [
            {'name': '齐套零件', 'value': complete_parts},
            {'name': '缺少物料', 'value': missing_material},
            {'name': '缺少NC程序', 'value': missing_nc_program},
        ]
        return {
            'total': total_parts,
            'partTotal': total_parts,
            'completeParts': complete_parts,
            'blockedParts': blocked_parts,
            'items': items,
        }

    @classmethod
    def _risk_or_condition(cls) -> Any:
        return or_(*(and_(*cls._risk_conditions(risk_type)[1:]) for risk_type in cls.RISK_PRIORITY))

    @classmethod
    def _period_conditions(cls, period_type: str | None) -> list[Any]:
        start_time, end_time = WorkOrderService._resolve_board_period(period_type)
        conditions: list[Any] = []
        if start_time:
            conditions.append(WorkOrder.created_at >= start_time)
        if end_time:
            conditions.append(WorkOrder.created_at <= end_time)
        return conditions

    @classmethod
    def _risk_conditions(cls, risk_type: str) -> list[Any]:
        deadline_expr = func.coalesce(WorkOrder.required_end_time, WorkOrder.plan_end_time)
        base_conditions: list[Any] = [WorkOrder.is_deleted == 0]
        condition_map = {
            'overdue': and_(WorkOrder.status.notin_([3, 4]), deadline_expr < datetime.now()),
            'abnormal': WorkOrder.abnormal_status > 0,
            'reschedule': WorkOrder.reschedule_request_status == 1,
            'designImpact': WorkOrder.design_change_impact_flag == 1,
            'rework': WorkOrder.is_rework_order == 1,
            'paused': WorkOrder.status == 2,
            'schedulePending': WorkOrder.schedule_status == 0,
        }
        condition = condition_map.get(risk_type)
        return base_conditions + ([condition] if condition is not None else [])

    @classmethod
    async def _build_status_distribution(cls, db: AsyncSession, period_type: str | None = None) -> list[dict[str, Any]]:
        period_conditions = cls._period_conditions(period_type)
        rows = (
            await db.execute(
                select(WorkOrder.status, func.count(WorkOrder.id))
                .where(WorkOrder.is_deleted == 0, *period_conditions)
                .group_by(WorkOrder.status)
            )
        ).all()
        counter = {int(status if status is not None else -1): int(count or 0) for status, count in rows}
        distribution: list[dict[str, Any]] = []
        for status in [0, 1, 2, 5, 3, 4]:
            distribution.append(
                {
                    'status': status,
                    'label': cls.STATUS_LABELS.get(status, '未知'),
                    'value': counter.get(status, 0),
                    'tone': cls.STATUS_TONES.get(status, 'info'),
                }
            )
        return distribution

    @classmethod
    async def _build_trend(cls, db: AsyncSession, days: int = 7) -> dict[str, Any]:
        days = max(3, min(days, 31))
        today = date.today()
        start_day = today - timedelta(days=days - 1)
        next_day = today + timedelta(days=1)

        start_rows = (
            await db.execute(
                select(func.date(WorkOrder.actual_start_time), func.count(WorkOrder.id))
                .where(
                    WorkOrder.is_deleted == 0,
                    WorkOrder.actual_start_time >= start_day,
                    WorkOrder.actual_start_time < next_day,
                )
                .group_by(func.date(WorkOrder.actual_start_time))
            )
        ).all()
        finish_rows = (
            await db.execute(
                select(func.date(WorkOrder.actual_end_time), func.count(WorkOrder.id))
                .where(
                    WorkOrder.is_deleted == 0,
                    WorkOrder.actual_end_time >= start_day,
                    WorkOrder.actual_end_time < next_day,
                )
                .group_by(func.date(WorkOrder.actual_end_time))
            )
        ).all()
        report_rows = (
            await db.execute(
                select(func.date(WorkReport.created_at), func.coalesce(func.sum(WorkReport.work_hours), 0))
                .where(WorkReport.created_at >= start_day, WorkReport.created_at < next_day)
                .group_by(func.date(WorkReport.created_at))
            )
        ).all()

        started_map = {cls._normalize_group_day(day): int(count or 0) for day, count in start_rows}
        completed_map = {cls._normalize_group_day(day): int(count or 0) for day, count in finish_rows}
        report_map = {cls._normalize_group_day(day): float(hours or 0) for day, hours in report_rows}

        labels: list[str] = []
        started: list[int] = []
        completed: list[int] = []
        report_hours: list[float] = []
        for offset in range(days):
            current_day = start_day + timedelta(days=offset)
            labels.append(current_day.strftime('%m-%d'))
            started.append(started_map.get(current_day, 0))
            completed.append(completed_map.get(current_day, 0))
            report_hours.append(round(report_map.get(current_day, 0), 2))

        return {
            'labels': labels,
            'started': started,
            'completed': completed,
            'reportHours': report_hours,
        }

    @classmethod
    def _normalize_group_day(cls, value: Any) -> date:
        if isinstance(value, date):
            return value
        if isinstance(value, datetime):
            return value.date()
        return datetime.fromisoformat(str(value)).date()

    @classmethod
    def _build_risk_row(cls, work_order: WorkOrder, now: datetime) -> dict[str, Any] | None:
        tags: list[str] = []
        deadline = work_order.required_end_time or work_order.plan_end_time
        overdue_seconds = 0.0
        if deadline and work_order.status not in {3, 4} and deadline < now:
            overdue_seconds = (now - deadline).total_seconds()
            tags.append('overdue')
        if int(work_order.abnormal_status or 0) > 0:
            tags.append('abnormal')
        if int(work_order.reschedule_request_status or 0) == 1:
            tags.append('reschedule')
        if int(work_order.design_change_impact_flag or 0) == 1:
            tags.append('designImpact')
        if int(work_order.is_rework_order or 0) == 1:
            tags.append('rework')
        if int(work_order.status or -1) == 2:
            tags.append('paused')
        if int(work_order.schedule_status or -1) == 0:
            tags.append('schedulePending')

        if not tags:
            return None

        risk_type = next((item for item in cls.RISK_PRIORITY if item in tags), tags[0])
        delay_hours = round(overdue_seconds / 3600, 1) if overdue_seconds else 0
        return {
            'workOrderId': work_order.id,
            'orderNo': work_order.order_no,
            'projectNo': work_order.project_no,
            'moldNo': work_order.mold_no,
            'partNo': work_order.part_no,
            'partName': work_order.part_name,
            'currentStep': cls.STATUS_LABELS.get(int(work_order.status or 0), '未知'),
            'status': int(work_order.status or 0) if work_order.status is not None else None,
            'scheduleStatus': int(work_order.schedule_status or 0) if work_order.schedule_status is not None else None,
            'riskType': risk_type,
            'riskLabel': cls.RISK_TITLES.get(risk_type, '重点跟踪'),
            'level': cls._resolve_risk_level(risk_type, delay_hours),
            'reason': cls._resolve_risk_reason(work_order, risk_type, delay_hours),
            'delayHours': delay_hours,
            'delayText': f'超期 {delay_hours:.1f} 小时' if delay_hours else '',
            'deadline': deadline,
            'updatedAt': work_order.updated_at,
            'priority': int(work_order.priority or 0),
            'tags': [{'riskType': item, 'label': cls.RISK_TITLES.get(item, item)} for item in tags],
            'routePath': '/production/workOrder',
            'routeLabel': '工单管理',
        }

    @classmethod
    def _resolve_risk_level(cls, risk_type: str, delay_hours: float) -> str:
        if risk_type in {'overdue', 'abnormal'}:
            return 'high' if delay_hours >= 24 or risk_type == 'abnormal' else 'medium'
        if risk_type in {'reschedule', 'designImpact'}:
            return 'medium'
        return 'attention'

    @classmethod
    def _resolve_risk_reason(cls, work_order: WorkOrder, risk_type: str, delay_hours: float) -> str:
        if risk_type == 'overdue':
            deadline = work_order.required_end_time or work_order.plan_end_time
            if deadline:
                return f'要求完成时间已超期，当前超出 {delay_hours:.1f} 小时'
            return '工单已超出计划节点'
        if risk_type == 'abnormal':
            return work_order.conflict_reason or work_order.remark or '工单异常挂起，需人工处理'
        if risk_type == 'reschedule':
            return work_order.reschedule_request_reason or '工单已提交重排申请，等待处理'
        if risk_type == 'designImpact':
            return work_order.design_change_impact_note or '工单存在设变影响，需确认执行策略'
        if risk_type == 'rework':
            return '返工工单需重点跟踪交期与质量闭环'
        if risk_type == 'paused':
            return work_order.conflict_reason or '工单已暂停，需确认恢复条件'
        return '工单尚未完成排产回写，需尽快安排资源'
