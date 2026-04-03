from datetime import datetime, time
from typing import Any

from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.vo.repair_order_vo import RepairOrderModel, RepairOrderPageQueryModel
from utils.page_util import PageUtil


class RepairOrderDao:
    """
    Repair order data access.
    """

    DB_COLUMN_NAMES = {column.name for column in RepairOrder.__table__.columns}
    MUTABLE_COLUMN_NAMES = DB_COLUMN_NAMES - {'id'}

    @classmethod
    def _filter_db_columns(cls, payload: dict[str, Any], *, include_id: bool = False) -> dict[str, Any]:
        allowed_columns = cls.DB_COLUMN_NAMES if include_id else cls.MUTABLE_COLUMN_NAMES
        return {key: value for key, value in payload.items() if key in allowed_columns}

    @classmethod
    async def get_repair_order_by_id(cls, db: AsyncSession, repair_order_id: int) -> RepairOrder | None:
        repair_order = (
            await db.execute(select(RepairOrder).where(RepairOrder.id == repair_order_id, RepairOrder.is_deleted == 0))
        ).scalars().first()
        return repair_order

    @classmethod
    async def get_repair_order_by_no(cls, db: AsyncSession, repair_no: str) -> RepairOrder | None:
        repair_order = (
            await db.execute(select(RepairOrder).where(RepairOrder.repair_no == repair_no, RepairOrder.is_deleted == 0))
        ).scalars().first()
        return repair_order

    @classmethod
    async def get_repair_order_list(
        cls, db: AsyncSession, query_object: RepairOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(RepairOrder)
            .where(
                RepairOrder.repair_no.like(f'%{query_object.repair_no}%') if query_object.repair_no else True,
                RepairOrder.target_level == query_object.target_level if query_object.target_level is not None else True,
                RepairOrder.project_id == query_object.project_id if query_object.project_id is not None else True,
                RepairOrder.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                RepairOrder.part_id == query_object.part_id if query_object.part_id is not None else True,
                RepairOrder.process_id == query_object.process_id if query_object.process_id else True,
                RepairOrder.operation_id == query_object.operation_id if query_object.operation_id is not None else True,
                RepairOrder.abnormal_stage == query_object.abnormal_stage if query_object.abnormal_stage is not None else True,
                RepairOrder.current_node == query_object.current_node if query_object.current_node else True,
                RepairOrder.status == query_object.status if query_object.status is not None else True,
                RepairOrder.created_by == query_object.created_by if query_object.created_by is not None else True,
                RepairOrder.responsible_dept_id == query_object.responsible_dept_id
                if query_object.responsible_dept_id is not None
                else True,
                RepairOrder.is_schedule_locked == query_object.is_schedule_locked
                if query_object.is_schedule_locked is not None
                else True,
                RepairOrder.created_at.between(
                    datetime.combine(datetime.strptime(query_object.begin_time, '%Y-%m-%d'), time(0, 0, 0)),
                    datetime.combine(datetime.strptime(query_object.end_time, '%Y-%m-%d'), time(23, 59, 59)),
                )
                if query_object.begin_time and query_object.end_time
                else True,
                RepairOrder.is_deleted == 0,
            )
            .order_by(RepairOrder.id.desc())
            .distinct()
        )
        repair_order_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return repair_order_list

    @classmethod
    async def add_repair_order_dao(cls, db: AsyncSession, repair_order: RepairOrderModel) -> RepairOrder:
        db_repair_order = RepairOrder(
            **cls._filter_db_columns(repair_order.model_dump(exclude={'id'}, exclude_none=True))
        )
        db.add(db_repair_order)
        await db.flush()
        return db_repair_order

    @classmethod
    async def edit_repair_order_dao(cls, db: AsyncSession, repair_order: dict) -> None:
        update_values = cls._filter_db_columns(repair_order, include_id=False)
        await db.execute(update(RepairOrder).where(RepairOrder.id == repair_order.get('id')).values(**update_values))

    @classmethod
    async def delete_repair_order_dao(cls, db: AsyncSession, repair_order_ids: list[int]) -> None:
        await db.execute(update(RepairOrder).where(RepairOrder.id.in_(repair_order_ids)).values(is_deleted=1))

    @classmethod
    async def get_repair_order_summary_by_dimension(
        cls, db: AsyncSession, *, dimension: str, entity_ids: list[int]
    ) -> list[dict[str, Any]]:
        if not entity_ids:
            return []

        dimension_column = RepairOrder.project_id if dimension == 'project' else RepairOrder.part_id
        result = await db.execute(
            select(
                dimension_column.label('entity_id'),
                func.count(RepairOrder.id).label('total_count'),
                func.coalesce(func.sum(case((RepairOrder.status.in_([1, 2, 3, 4]), 1), else_=0)), 0).label(
                    'active_count'
                ),
                func.coalesce(func.sum(case((RepairOrder.status.in_([2, 3, 4]), 1), else_=0)), 0).label(
                    'pending_count'
                ),
                func.coalesce(func.sum(case((RepairOrder.status == 1, 1), else_=0)), 0).label('draft_count'),
                func.coalesce(func.sum(case((RepairOrder.status == 2, 1), else_=0)), 0).label(
                    'pending_approval_count'
                ),
                func.coalesce(func.sum(case((RepairOrder.status == 3, 1), else_=0)), 0).label('processing_count'),
                func.coalesce(func.sum(case((RepairOrder.status == 4, 1), else_=0)), 0).label(
                    'pending_acceptance_count'
                ),
                func.coalesce(func.sum(case((RepairOrder.status == 5, 1), else_=0)), 0).label('completed_count'),
                func.coalesce(func.sum(case((RepairOrder.status == 6, 1), else_=0)), 0).label('closed_count'),
            )
            .where(RepairOrder.is_deleted == 0, dimension_column.in_(entity_ids))
            .group_by(dimension_column)
        )
        return [dict(item) for item in result.mappings().all()]
