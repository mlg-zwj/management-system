from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.work_order_vo import (
    WorkOrderModel,
    WorkOrderPageQueryModel,
    DeleteWorkOrderModel,
)


class WorkOrderService:
    """
    工单管理服务层
    """

    @classmethod
    async def get_work_order_list_services(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkOrderModel]:
        work_order_list_result = await WorkOrderDao.get_work_order_list(db, query_object, is_page)
        return work_order_list_result

    @classmethod
    async def add_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        await WorkOrderDao.add_work_order_dao(db, work_order)
        await db.commit()

    @classmethod
    async def edit_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        work_order_dict = work_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await WorkOrderDao.edit_work_order_dao(db, work_order_dict)
        await db.commit()

    @classmethod
    async def delete_work_order_services(cls, db: AsyncSession, delete_work_order: DeleteWorkOrderModel) -> None:
        work_order_id_list = delete_work_order.ids.split(',') if delete_work_order.ids else []
        if work_order_id_list:
            await WorkOrderDao.delete_work_order_dao(db, [int(work_order_id) for work_order_id in work_order_id_list])
            await db.commit()

    @classmethod
    async def get_work_order_detail_services(cls, db: AsyncSession, work_order_id: int) -> WorkOrder | None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        return work_order
