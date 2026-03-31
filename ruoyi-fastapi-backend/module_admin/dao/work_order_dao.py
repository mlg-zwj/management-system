from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.work_order_vo import WorkOrderModel, WorkOrderPageQueryModel
from utils.page_util import PageUtil


class WorkOrderDao:
    """
    工单管理数据库操作层
    """

    @classmethod
    async def get_work_order_by_id(cls, db: AsyncSession, work_order_id: int) -> WorkOrder | None:
        work_order_info = (
            await db.execute(select(WorkOrder).where(WorkOrder.id == work_order_id))
        ).scalars().first()
        return work_order_info

    @classmethod
    async def get_work_order_list(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(WorkOrder)
            .where(
                WorkOrder.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                WorkOrder.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                WorkOrder.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                WorkOrder.part_id == query_object.part_id if query_object.part_id is not None else True,
                WorkOrder.operation_id == query_object.operation_id if query_object.operation_id is not None else True,
                WorkOrder.equipment_id == query_object.equipment_id if query_object.equipment_id is not None else True,
                WorkOrder.worker_id == query_object.worker_id if query_object.worker_id is not None else True,
                WorkOrder.status == query_object.status if query_object.status is not None else True,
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
    async def edit_work_order_dao(cls, db: AsyncSession, work_order: dict) -> None:
        await db.execute(
            update(WorkOrder).where(WorkOrder.id == work_order.get('id')).values(**work_order)
        )

    @classmethod
    async def delete_work_order_dao(cls, db: AsyncSession, work_order_ids: list[int]) -> None:
        await db.execute(delete(WorkOrder).where(WorkOrder.id.in_(work_order_ids)))
