from typing import Any

from sqlalchemy import BigInteger, case, cast, delete, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.work_order_vo import (
    WorkOrderCandidateQueryModel,
    ScheduleFailureItemModel,
    ScheduleWritebackItemModel,
    WorkOrderModel,
    WorkOrderPageQueryModel,
)
from utils.page_util import PageUtil


class WorkOrderDao:
    """
    工单管理数据库操作层
    """

    @staticmethod
    def _stock_quantity_expr():
        return func.coalesce(Material.stock_quantity, Bom.stock_quantity, 0)

    @staticmethod
    def _base_shortage_quantity_expr(quantity_expr, stock_quantity_expr):
        return func.greatest(0, func.coalesce(quantity_expr, 0) - func.coalesce(stock_quantity_expr, 0))

    @classmethod
    def _bom_shortage_quantity_expr(cls):
        stock_quantity_expr = cls._stock_quantity_expr()
        current_quantity_expr = func.coalesce(Bom.quantity, 0)
        cumulative_quantity_expr = func.sum(current_quantity_expr).over(
            partition_by=Bom.material_id,
            order_by=Bom.id.asc(),
        )
        previous_cumulative_quantity_expr = cumulative_quantity_expr - current_quantity_expr
        cumulative_shortage_expr = cls._base_shortage_quantity_expr(cumulative_quantity_expr, stock_quantity_expr)
        previous_shortage_expr = cls._base_shortage_quantity_expr(previous_cumulative_quantity_expr, stock_quantity_expr)
        return cumulative_shortage_expr - previous_shortage_expr

    @classmethod
    def _build_bom_shortage_rows_subquery(cls):
        shortage_quantity_expr = cls._bom_shortage_quantity_expr()
        return (
            select(
                Bom.id.label('bom_id'),
                Bom.part_id.label('part_id'),
                Bom.mold_id.label('mold_id'),
                Bom.bom_no.label('bom_no'),
                shortage_quantity_expr.label('shortage_quantity'),
            )
            .select_from(Bom)
            .outerjoin(Material, Bom.material_id == Material.id)
            .where(Bom.is_deleted == 0)
            .subquery()
        )

    @classmethod
    def _build_part_bom_summary_query(cls, part_ids: list[int] | None = None):
        shortage_rows_subquery = cls._build_bom_shortage_rows_subquery()
        part_id_column = shortage_rows_subquery.c.part_id
        shortage_item_count_expr = func.sum(
            case((func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0) > 0, 1), else_=0)
        )
        query = (
            select(
                part_id_column.label('part_id'),
                func.count(shortage_rows_subquery.c.bom_id).label('bom_count'),
                shortage_item_count_expr.label('shortage_item_count'),
                func.coalesce(
                    func.sum(func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0)),
                    0,
                ).label('total_shortage_quantity'),
                func.max(shortage_rows_subquery.c.bom_no).label('bom_version'),
            )
            .where(part_id_column.is_not(None))
            .group_by(part_id_column)
        )
        if part_ids is not None:
            query = query.where(part_id_column.in_(part_ids))
        return query

    @classmethod
    def _build_mold_bom_summary_query(cls, mold_ids: list[int] | None = None):
        shortage_rows_subquery = cls._build_bom_shortage_rows_subquery()
        mold_id_column = shortage_rows_subquery.c.mold_id
        shortage_item_count_expr = func.sum(
            case((func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0) > 0, 1), else_=0)
        )
        query = (
            select(
                mold_id_column.label('mold_id'),
                func.count(shortage_rows_subquery.c.bom_id).label('bom_count'),
                shortage_item_count_expr.label('shortage_item_count'),
                func.coalesce(
                    func.sum(func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0)),
                    0,
                ).label('total_shortage_quantity'),
                func.max(shortage_rows_subquery.c.bom_no).label('bom_version'),
            )
            .where(mold_id_column.is_not(None), shortage_rows_subquery.c.part_id.is_(None))
            .group_by(mold_id_column)
        )
        if mold_ids is not None:
            query = query.where(mold_id_column.in_(mold_ids))
        return query

    @classmethod
    async def get_work_order_by_id(cls, db: AsyncSession, work_order_id: int) -> WorkOrder | None:
        work_order_info = (
            await db.execute(select(WorkOrder).where(WorkOrder.id == work_order_id))
        ).scalars().first()
        return work_order_info

    @classmethod
    async def get_work_order_by_order_no(cls, db: AsyncSession, order_no: str) -> WorkOrder | None:
        if not order_no:
            return None
        work_order_info = (
            await db.execute(select(WorkOrder).where(WorkOrder.order_no == order_no, WorkOrder.is_deleted == 0))
        ).scalars().first()
        return work_order_info

    @classmethod
    async def get_work_order_list_by_ids(cls, db: AsyncSession, work_order_ids: list[int]) -> list[WorkOrder]:
        if not work_order_ids:
            return []
        result = await db.execute(
            select(WorkOrder).where(WorkOrder.id.in_(work_order_ids), WorkOrder.is_deleted == 0)
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        work_order_columns = [getattr(WorkOrder, column.name) for column in WorkOrder.__table__.columns]
        query = (
            select(*work_order_columns, Part.quantity.label('part_quantity'))
            .outerjoin(Part, Part.id == WorkOrder.part_id)
            .where(
                WorkOrder.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                WorkOrder.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                WorkOrder.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                WorkOrder.part_id == query_object.part_id if query_object.part_id is not None else True,
                WorkOrder.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                WorkOrder.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                WorkOrder.process_id == query_object.process_id if query_object.process_id is not None else True,
                WorkOrder.operation_id == query_object.operation_id if query_object.operation_id is not None else True,
                WorkOrder.equipment_id == query_object.equipment_id if query_object.equipment_id is not None else True,
                WorkOrder.worker_id == query_object.worker_id if query_object.worker_id is not None else True,
                WorkOrder.status == query_object.status if query_object.status is not None else True,
                WorkOrder.schedule_status == query_object.schedule_status
                if query_object.schedule_status is not None
                else True,
                WorkOrder.is_deleted == 0,
            )
            .order_by(WorkOrder.priority.desc(), WorkOrder.id.desc())
            .distinct()
        )
        work_order_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return work_order_list

    @classmethod
    async def add_work_order_dao(cls, db: AsyncSession, work_order: WorkOrderModel) -> WorkOrder:
        db_work_order = WorkOrder(
            **work_order.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_work_order)
        await db.flush()
        return db_work_order

    @classmethod
    async def batch_add_work_order_dao(cls, db: AsyncSession, work_orders: list[WorkOrderModel]) -> list[WorkOrder]:
        db_work_orders: list[WorkOrder] = []
        for work_order in work_orders:
            db_work_order = WorkOrder(
                **work_order.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
            )
            db.add(db_work_order)
            db_work_orders.append(db_work_order)
        await db.flush()
        return db_work_orders

    @classmethod
    async def edit_work_order_dao(cls, db: AsyncSession, work_order: dict) -> None:
        await db.execute(
            update(WorkOrder).where(WorkOrder.id == work_order.get('id')).values(**work_order)
        )

    @classmethod
    async def delete_work_order_dao(cls, db: AsyncSession, work_order_ids: list[int]) -> None:
        await db.execute(delete(WorkOrder).where(WorkOrder.id.in_(work_order_ids)))

    @classmethod
    async def count_today_work_orders(cls, db: AsyncSession, date_prefix: str) -> int:
        result = await db.execute(select(func.count('*')).where(WorkOrder.order_no.like(f'WO{date_prefix}%')))
        return result.scalar() or 0

    @classmethod
    async def count_order_by_prefix(cls, db: AsyncSession, prefix: str) -> int:
        result = await db.execute(select(func.count('*')).where(WorkOrder.order_no.like(f'{prefix}%')))
        return result.scalar() or 0

    @classmethod
    async def get_open_work_orders_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[WorkOrder]:
        if not part_ids:
            return []
        query = select(WorkOrder).where(
            WorkOrder.part_id.in_(part_ids),
            WorkOrder.is_deleted == 0,
            WorkOrder.status.not_in([3, 4]),
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list_by_part_id(cls, db: AsyncSession, part_id: int) -> list[WorkOrder]:
        result = await db.execute(
            select(WorkOrder)
            .where(WorkOrder.part_id == part_id, WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.operation_sequence.asc().nullslast(), WorkOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[WorkOrder]:
        result = await db.execute(
            select(WorkOrder)
            .where(WorkOrder.mold_id == mold_id, WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.part_id.asc().nullslast(), WorkOrder.operation_sequence.asc().nullslast(), WorkOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_candidates(
        cls, db: AsyncSession, query_object: WorkOrderCandidateQueryModel
    ) -> list[dict[str, Any]]:
        process_id_expr = case(
            (or_(Part.process_id.is_(None), Part.process_id == ''), None),
            else_=cast(Part.process_id, BigInteger),
        )
        part_bom_summary_subquery = cls._build_part_bom_summary_query().subquery()
        mold_bom_summary_subquery = cls._build_mold_bom_summary_query().subquery()
        operation_count_subquery = (
            select(
                Part.id.label('part_id'),
                func.count('*').label('operation_count'),
            )
            .select_from(Part)
            .join(ProcessOperation, ProcessOperation.process_id == process_id_expr)
            .where(Part.is_deleted == 0, Part.process_id.is_not(None), Part.process_id != '')
            .group_by(Part.id)
            .subquery()
        )
        remaining_quantity_expr = case(
            (func.coalesce(Part.quantity, 0) - func.coalesce(Part.completed_quantity, 0) > 0,
             func.coalesce(Part.quantity, 0) - func.coalesce(Part.completed_quantity, 0)),
            else_=0,
        )

        query = (
            select(
                Part.id.label('part_id'),
                Part.part_no,
                Part.part_name,
                remaining_quantity_expr.label('part_quantity'),
                func.coalesce(Part.completed_quantity, 0).label('completed_quantity'),
                remaining_quantity_expr.label('remaining_quantity'),
                process_id_expr.label('process_id'),
                Part.process_name,
                Mold.id.label('mold_id'),
                Mold.mold_no,
                Mold.mold_name,
                Mold.priority.label('mold_priority'),
                Mold.material_complete,
                Mold.material_complete_date,
                Mold.planned_end_time,
                func.coalesce(operation_count_subquery.c.operation_count, 0).label('operation_count'),
                func.coalesce(part_bom_summary_subquery.c.bom_version, mold_bom_summary_subquery.c.bom_version).label(
                    'bom_version'
                ),
                func.coalesce(part_bom_summary_subquery.c.bom_count, mold_bom_summary_subquery.c.bom_count, 0).label(
                    'bom_count'
                ),
                func.coalesce(
                    part_bom_summary_subquery.c.shortage_item_count,
                    mold_bom_summary_subquery.c.shortage_item_count,
                    0,
                ).label('shortage_item_count'),
                func.coalesce(
                    part_bom_summary_subquery.c.total_shortage_quantity,
                    mold_bom_summary_subquery.c.total_shortage_quantity,
                    0,
                ).label('total_shortage_quantity'),
                case(
                    (part_bom_summary_subquery.c.part_id.is_not(None), literal('part')),
                    (mold_bom_summary_subquery.c.mold_id.is_not(None), literal('mold')),
                    else_=None,
                ).label('bom_scope'),
                case(
                    (part_bom_summary_subquery.c.part_id.is_not(None), literal('零件BOM')),
                    (mold_bom_summary_subquery.c.mold_id.is_not(None), literal('模具公共BOM')),
                    else_=literal('未配置BOM'),
                ).label('bom_scope_label'),
            )
            .join(Mold, Mold.id == Part.mold_id)
            .outerjoin(operation_count_subquery, operation_count_subquery.c.part_id == Part.id)
            .outerjoin(part_bom_summary_subquery, part_bom_summary_subquery.c.part_id == Part.id)
            .outerjoin(mold_bom_summary_subquery, mold_bom_summary_subquery.c.mold_id == Part.mold_id)
            .where(
                Part.is_deleted == 0,
                Mold.is_deleted == 0,
                Part.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                Part.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                Mold.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
            )
            .order_by(Mold.priority.desc().nullslast(), Mold.id.desc(), Part.id.desc())
        )
        return await PageUtil.paginate(db, query, 1, 1000, False)

    @classmethod
    async def get_part_bom_summary_by_part_ids(
        cls, db: AsyncSession, part_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not part_ids:
            return {}

        query = cls._build_part_bom_summary_query(part_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['part_id']): row for row in rows if row.get('part_id') is not None}

    @classmethod
    async def get_mold_bom_summary_by_mold_ids(
        cls, db: AsyncSession, mold_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not mold_ids:
            return {}

        query = cls._build_mold_bom_summary_query(mold_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['mold_id']): row for row in rows if row.get('mold_id') is not None}

    @classmethod
    async def get_pending_schedule_work_orders(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query_object.schedule_status = 0
        return await cls.get_work_order_list(db, query_object, is_page)

    @classmethod
    async def batch_writeback_schedule_dao(
        cls, db: AsyncSession, items: list[ScheduleWritebackItemModel], operator_id: int | None = None
    ) -> None:
        for item in items:
            update_data = {
                'id': item.order_id,
                'schedule_id': item.schedule_id,
                'schedule_no': item.schedule_no,
                'schedule_batch_no': item.schedule_batch_no,
                'schedule_version': item.schedule_version,
                'equipment_id': item.equipment_id,
                'equipment_no': item.equipment_no,
                'equipment_name': item.equipment_name,
                'worker_id': item.worker_id,
                'worker_name': item.worker_name,
                'plan_start_time': item.plan_start_time,
                'plan_end_time': item.plan_end_time,
                'priority': item.priority,
                'remark': item.remark,
                'schedule_status': 1,
                'conflict_flag': 0,
                'conflict_reason': None,
                'schedule_feedback_time': func.now(),
                'updated_by': operator_id,
            }
            await cls.edit_work_order_dao(db, update_data)

    @classmethod
    async def batch_writeback_schedule_failure_dao(
        cls, db: AsyncSession, items: list[ScheduleFailureItemModel], operator_id: int | None = None
    ) -> None:
        for item in items:
            update_data = {
                'id': item.order_id,
                'schedule_batch_no': item.schedule_batch_no,
                'schedule_version': item.schedule_version,
                'remark': item.remark,
                'status': 2,
                'schedule_status': 2,
                'conflict_flag': 1,
                'conflict_reason': item.conflict_reason,
                'schedule_feedback_time': func.now(),
                'updated_by': operator_id,
            }
            await cls.edit_work_order_dao(db, update_data)
