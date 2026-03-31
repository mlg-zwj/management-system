"""
排产调度算法服务

实现自动排产功能，包括：
1. 反向排程：从交期倒推每道工序的最晚开始时间
2. 正向排程：从现在开始计算最早完成时间
3. 资源匹配：每道工序匹配可用设备
4. 冲突解决：多个工单抢同一设备时，按优先级排队
"""

from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Any
from dataclasses import dataclass, field
from enum import Enum

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.equipment_do import Equipment
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.do.equipment_unavailable_do import EquipmentUnavailable
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_do import Process
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.work_order_do import WorkOrder


class SchedulePriority(Enum):
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


@dataclass
class EquipmentTimeSlot:
    equipment_id: int
    equipment_name: str
    start_time: datetime
    end_time: datetime
    available: bool = True


@dataclass
class OperationTask:
    part_id: int
    part_no: str
    part_name: str
    mold_id: int
    mold_no: str
    mold_name: str
    operation_id: int
    operation_no: str
    operation_name: str
    process_id: int
    process_name: str
    estimated_hours: Decimal
    priority: int = 3
    delivery_date: date = None
    sequence: int = 0
    planned_start_time: datetime = None
    planned_end_time: datetime = None
    assigned_equipment_id: int = None
    assigned_equipment_name: str = None


@dataclass
class ScheduleResult:
    success: bool
    tasks: list[OperationTask] = field(default_factory=list)
    conflicts: list[dict] = field(default_factory=list)
    message: str = ""


class ProductionSchedulingAlgorithm:
    """
    排产调度算法
    """

    WORK_START_HOUR = 8
    WORK_END_HOUR = 20
    WORK_HOURS_PER_DAY = 12

    @classmethod
    async def get_scheduling_data(
        cls,
        db: AsyncSession,
        mold_ids: list[int] = None
    ) -> dict[str, Any]:
        """
        获取排产所需的基础数据
        """
        result = {
            'molds': [],
            'parts': [],
            'process_operations': [],
            'equipment': [],
            'equipment_operations': [],
            'unavailable_periods': [],
        }

        molds_query = select(Mold).where(Mold.is_deleted == 0, Mold.status.in_(['pending', 'in_progress']))
        if mold_ids:
            molds_query = molds_query.where(Mold.id.in_(mold_ids))
        molds_result = await db.execute(molds_query)
        result['molds'] = list(molds_result.scalars().all())

        mold_id_list = [m.id for m in result['molds']]
        if not mold_id_list:
            return result

        parts_result = await db.execute(
            select(Part).where(Part.mold_id.in_(mold_id_list), Part.is_deleted == 0)
        )
        result['parts'] = list(parts_result.scalars().all())

        part_id_list = [p.id for p in result['parts']]
        process_ids = [p.process_id for p in result['parts'] if p.process_id]

        if process_ids:
            process_ops_result = await db.execute(
                select(ProcessOperation).where(
                    ProcessOperation.process_id.in_(process_ids),
                    ProcessOperation.is_deleted == 0
                ).order_by(ProcessOperation.sequence)
            )
            result['process_operations'] = list(process_ops_result.scalars().all())

        equipment_result = await db.execute(
            select(Equipment).where(Equipment.is_deleted == 0, Equipment.status == 'idle')
        )
        result['equipment'] = list(equipment_result.scalars().all())

        equipment_ids = [e.id for e in result['equipment']]
        if equipment_ids:
            eq_ops_result = await db.execute(
                select(EquipmentOperation).where(
                    EquipmentOperation.equipment_id.in_(equipment_ids),
                    EquipmentOperation.is_supported == 1,
                    EquipmentOperation.is_deleted == 0
                )
            )
            result['equipment_operations'] = list(eq_ops_result.scalars().all())

            unavailable_result = await db.execute(
                select(EquipmentUnavailable).where(
                    EquipmentUnavailable.equipment_id.in_(equipment_ids),
                    EquipmentUnavailable.is_deleted == 0,
                    EquipmentUnavailable.end_time > datetime.now()
                )
            )
            result['unavailable_periods'] = list(unavailable_result.scalars().all())

        return result

    @classmethod
    def build_operation_tasks(
        cls,
        scheduling_data: dict[str, Any]
    ) -> list[OperationTask]:
        """
        构建工序任务列表
        """
        tasks = []
        parts = scheduling_data['parts']
        process_operations = scheduling_data['process_operations']
        molds = {m.id: m for m in scheduling_data['molds']}

        for part in parts:
            mold = molds.get(part.mold_id)
            if not mold:
                continue

            part_ops = [po for po in process_operations if po.process_id == part.process_id]
            part_ops.sort(key=lambda x: x.sequence or 0)

            for seq, po in enumerate(part_ops):
                task = OperationTask(
                    part_id=part.id,
                    part_no=part.part_no,
                    part_name=part.part_name,
                    mold_id=mold.id,
                    mold_no=mold.mold_no,
                    mold_name=mold.mold_name,
                    operation_id=po.operation_id,
                    operation_no=po.operation_no or '',
                    operation_name=po.operation_name or '',
                    process_id=part.process_id,
                    process_name='',
                    estimated_hours=Decimal(str(po.estimated_hours or 2)),
                    priority=cls._calculate_priority(mold),
                    delivery_date=mold.delivery_date,
                    sequence=seq,
                )
                tasks.append(task)

        tasks.sort(key=lambda t: (t.priority, t.delivery_date or date.max))
        return tasks

    @classmethod
    def _calculate_priority(cls, mold) -> int:
        """
        计算优先级
        """
        if mold.urgency == 3:
            return SchedulePriority.URGENT.value
        elif mold.urgency == 2:
            return SchedulePriority.HIGH.value
        else:
            return SchedulePriority.NORMAL.value

    @classmethod
    def find_available_equipment(
        cls,
        operation_id: int,
        scheduling_data: dict[str, Any],
        start_time: datetime,
        duration_hours: Decimal
    ) -> tuple[int, str] | None:
        """
        查找可用的设备
        """
        equipment_ops = scheduling_data['equipment_operations']
        equipment_list = scheduling_data['equipment']
        unavailable_periods = scheduling_data['unavailable_periods']

        compatible_equipment = [
            eq_op for eq_op in equipment_ops
            if eq_op.operation_id == operation_id
        ]

        if not compatible_equipment:
            return None

        equipment_map = {e.id: e for e in equipment_list}

        for eq_op in compatible_equipment:
            equipment = equipment_map.get(eq_op.equipment_id)
            if not equipment:
                continue

            end_time = start_time + timedelta(hours=float(duration_hours))

            conflicts = [
                u for u in unavailable_periods
                if u.equipment_id == equipment.id
                and u.start_time < end_time
                and u.end_time > start_time
            ]

            if not conflicts:
                return (equipment.id, equipment.equipment_name)

        return None

    @classmethod
    def adjust_to_work_hours(cls, dt: datetime) -> datetime:
        """
        调整时间到工作时间范围内
        """
        if dt.hour < cls.WORK_START_HOUR:
            return dt.replace(hour=cls.WORK_START_HOUR, minute=0, second=0)
        elif dt.hour >= cls.WORK_END_HOUR:
            next_day = dt + timedelta(days=1)
            return next_day.replace(hour=cls.WORK_START_HOUR, minute=0, second=0)
        return dt

    @classmethod
    def calculate_end_time(
        cls,
        start_time: datetime,
        duration_hours: Decimal
    ) -> datetime:
        """
        计算结束时间（考虑工作时间）
        """
        current = start_time
        remaining_hours = float(duration_hours)

        while remaining_hours > 0:
            current = cls.adjust_to_work_hours(current)

            hours_available = cls.WORK_END_HOUR - current.hour
            hours_available = min(hours_available, remaining_hours)

            current = current + timedelta(hours=hours_available)
            remaining_hours -= hours_available

            if remaining_hours > 0:
                next_day = current + timedelta(days=1)
                current = next_day.replace(hour=cls.WORK_START_HOUR, minute=0, second=0)

        return current

    @classmethod
    async def auto_schedule(
        cls,
        db: AsyncSession,
        mold_ids: list[int] = None,
        start_time: datetime = None
    ) -> ScheduleResult:
        """
        自动排产

        Args:
            db: 数据库会话
            mold_ids: 要排产的模具ID列表，为空则排产所有待排产模具
            start_time: 排产开始时间，默认为当前时间

        Returns:
            ScheduleResult: 排产结果
        """
        if start_time is None:
            start_time = datetime.now()

        start_time = cls.adjust_to_work_hours(start_time)

        scheduling_data = await cls.get_scheduling_data(db, mold_ids)

        if not scheduling_data['molds']:
            return ScheduleResult(
                success=False,
                message='没有待排产的模具'
            )

        if not scheduling_data['parts']:
            return ScheduleResult(
                success=False,
                message='没有找到零件信息'
            )

        tasks = cls.build_operation_tasks(scheduling_data)

        if not tasks:
            return ScheduleResult(
                success=False,
                message='没有需要排产的工序任务'
            )

        equipment_schedule: dict[int, list[tuple[datetime, datetime]]] = {}
        for eq in scheduling_data['equipment']:
            equipment_schedule[eq.id] = []

        conflicts = []
        scheduled_tasks = []

        for task in tasks:
            current_start = start_time

            if task.sequence > 0:
                prev_tasks = [t for t in scheduled_tasks if t.part_id == task.part_id and t.sequence == task.sequence - 1]
                if prev_tasks:
                    current_start = max(current_start, prev_tasks[0].planned_end_time)

            current_start = cls.adjust_to_work_hours(current_start)

            equipment_result = cls.find_available_equipment(
                task.operation_id,
                scheduling_data,
                current_start,
                task.estimated_hours
            )

            if not equipment_result:
                conflicts.append({
                    'part_no': task.part_no,
                    'operation_name': task.operation_name,
                    'reason': '没有可用的设备'
                })
                continue

            equipment_id, equipment_name = equipment_result

            eq_schedule = equipment_schedule.get(equipment_id, [])
            for slot_start, slot_end in eq_schedule:
                if current_start < slot_end and current_start + timedelta(hours=float(task.estimated_hours)) > slot_start:
                    current_start = cls.adjust_to_work_hours(slot_end)

            end_time = cls.calculate_end_time(current_start, task.estimated_hours)

            task.planned_start_time = current_start
            task.planned_end_time = end_time
            task.assigned_equipment_id = equipment_id
            task.assigned_equipment_name = equipment_name

            equipment_schedule[equipment_id].append((current_start, end_time))

            scheduled_tasks.append(task)

        return ScheduleResult(
            success=len(conflicts) == 0,
            tasks=scheduled_tasks,
            conflicts=conflicts,
            message=f'成功排产 {len(scheduled_tasks)} 个工序任务' + (f'，{len(conflicts)} 个冲突' if conflicts else '')
        )

    @classmethod
    async def backward_schedule(
        cls,
        db: AsyncSession,
        mold_ids: list[int] = None,
        delivery_date: date = None
    ) -> ScheduleResult:
        """
        反向排程（从交期倒推）

        Args:
            db: 数据库会话
            mold_ids: 要排产的模具ID列表
            delivery_date: 交期，默认使用模具的交期

        Returns:
            ScheduleResult: 排产结果
        """
        scheduling_data = await cls.get_scheduling_data(db, mold_ids)

        if not scheduling_data['molds']:
            return ScheduleResult(success=False, message='没有待排产的模具')

        tasks = cls.build_operation_tasks(scheduling_data)

        if not tasks:
            return ScheduleResult(success=False, message='没有需要排产的工序任务')

        scheduled_tasks = []
        conflicts = []

        parts_tasks: dict[int, list[OperationTask]] = {}
        for task in tasks:
            if task.part_id not in parts_tasks:
                parts_tasks[task.part_id] = []
            parts_tasks[task.part_id].append(task)

        for part_id, part_tasks in parts_tasks.items():
            part_tasks.sort(key=lambda t: t.sequence, reverse=True)

            target_date = delivery_date or part_tasks[0].delivery_date
            if not target_date:
                conflicts.append({
                    'part_no': part_tasks[0].part_no,
                    'reason': '没有交期信息'
                })
                continue

            current_end = datetime.combine(target_date, datetime.min.time()).replace(
                hour=cls.WORK_END_HOUR
            )

            for task in part_tasks:
                duration_hours = float(task.estimated_hours)
                remaining = duration_hours

                current_start = current_end
                while remaining > 0:
                    current_start = current_start - timedelta(hours=1)
                    if current_start.hour < cls.WORK_START_HOUR:
                        current_start = current_start - timedelta(days=1)
                        current_start = current_start.replace(hour=cls.WORK_END_HOUR)
                    elif current_start.hour >= cls.WORK_END_HOUR:
                        current_start = current_start.replace(hour=cls.WORK_END_HOUR)
                    else:
                        remaining -= 1

                equipment_result = cls.find_available_equipment(
                    task.operation_id,
                    scheduling_data,
                    current_start,
                    task.estimated_hours
                )

                if equipment_result:
                    task.planned_start_time = current_start
                    task.planned_end_time = current_end
                    task.assigned_equipment_id = equipment_result[0]
                    task.assigned_equipment_name = equipment_result[1]
                    scheduled_tasks.append(task)
                    current_end = current_start
                else:
                    conflicts.append({
                        'part_no': task.part_no,
                        'operation_name': task.operation_name,
                        'reason': '没有可用的设备'
                    })

        return ScheduleResult(
            success=len(conflicts) == 0,
            tasks=scheduled_tasks,
            conflicts=conflicts,
            message=f'反向排程完成，成功 {len(scheduled_tasks)} 个任务'
        )

    @classmethod
    def generate_gantt_data(
        cls,
        tasks: list[OperationTask]
    ) -> dict[str, Any]:
        """
        生成甘特图数据
        """
        equipment_tasks: dict[str, list[dict]] = {}

        for task in tasks:
            if task.assigned_equipment_name not in equipment_tasks:
                equipment_tasks[task.assigned_equipment_name] = []

            equipment_tasks[task.assigned_equipment_name].append({
                'id': f'{task.part_id}_{task.operation_id}',
                'part_no': task.part_no,
                'part_name': task.part_name,
                'mold_no': task.mold_no,
                'operation_name': task.operation_name,
                'start': task.planned_start_time.isoformat() if task.planned_start_time else None,
                'end': task.planned_end_time.isoformat() if task.planned_end_time else None,
                'priority': task.priority,
            })

        return {
            'equipment': [
                {
                    'name': eq_name,
                    'tasks': eq_tasks
                }
                for eq_name, eq_tasks in equipment_tasks.items()
            ],
            'total_tasks': len(tasks),
            'start_time': min(t.planned_start_time for t in tasks if t.planned_start_time).isoformat() if tasks else None,
            'end_time': max(t.planned_end_time for t in tasks if t.planned_end_time).isoformat() if tasks else None,
        }
