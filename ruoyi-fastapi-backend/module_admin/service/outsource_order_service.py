from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from common.vo import PageModel
from module_admin.dao.outsource_order_dao import OutsourceOrderDao, OutsourceTrackingDao
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.outsource_order_vo import (
    DeleteOutsourceOrderModel,
    OutsourceOrderModel,
    OutsourceOrderPageQueryModel,
    OutsourceTrackingModel,
)


class OutsourceOrderService:
    @classmethod
    async def get_outsource_order_list_services(
        cls, db: AsyncSession, query_object: OutsourceOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OutsourceOrderModel]:
        result = await OutsourceOrderDao.get_outsource_order_list(db, query_object, is_page)
        if is_page:
            return PageModel(
                rows=[OutsourceOrderModel.model_validate(row) for row in result.rows],
                total=result.total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=result.has_next
            )
        else:
            return [OutsourceOrderModel.model_validate(row) for row in result]

    @classmethod
    async def get_outsource_order_detail_services(
        cls, db: AsyncSession, outsource_order_id: int
    ) -> OutsourceOrder | None:
        return await OutsourceOrderDao.get_outsource_order_by_id(db, outsource_order_id)

    @classmethod
    async def add_outsource_order_services(
        cls, db: AsyncSession, outsource_order: OutsourceOrderModel, created_by: int
    ) -> OutsourceOrder:
        outsource_order.created_by = created_by
        outsource_order.status = 0
        if not outsource_order.order_no:
            outsource_order.order_no = await cls.generate_order_no(db)
        if outsource_order.quantity and outsource_order.unit_price:
            outsource_order.total_amount = outsource_order.quantity * outsource_order.unit_price
        result = await OutsourceOrderDao.add_outsource_order_dao(db, outsource_order)
        await db.commit()
        return result

    @classmethod
    async def edit_outsource_order_services(
        cls, db: AsyncSession, outsource_order: OutsourceOrderModel, updated_by: int
    ) -> None:
        outsource_order.updated_by = updated_by
        save_time = outsource_order.updated_at or datetime.now()
        outsource_order.updated_at = save_time
        if outsource_order.status is not None and int(outsource_order.status) == 3:
            outsource_order.outsource_end_time = save_time
        if outsource_order.quantity and outsource_order.unit_price:
            outsource_order.total_amount = outsource_order.quantity * outsource_order.unit_price
        await OutsourceOrderDao.edit_outsource_order_dao(db, outsource_order.model_dump(exclude_none=True))
        await db.commit()

    @classmethod
    async def delete_outsource_order_services(
        cls, db: AsyncSession, delete_outsource_order: DeleteOutsourceOrderModel
    ) -> None:
        outsource_order_ids = [int(x) for x in delete_outsource_order.ids.split(',')]
        await OutsourceOrderDao.delete_outsource_order_dao(db, outsource_order_ids)
        await db.commit()

    @classmethod
    async def update_status_services(
        cls, db: AsyncSession, outsource_order_id: int, status: int, updated_by: int
    ) -> None:
        await OutsourceOrderDao.update_status_dao(db, outsource_order_id, status, updated_by)
        await db.commit()

    @classmethod
    async def send_order_services(cls, db: AsyncSession, outsource_order_id: int, updated_by: int) -> None:
        await cls.update_status_services(db, outsource_order_id, 1, updated_by)

    @classmethod
    async def complete_order_services(
        cls, db: AsyncSession, outsource_order_id: int, updated_by: int
    ) -> None:
        await cls.update_status_services(db, outsource_order_id, 3, updated_by)

    @classmethod
    async def cancel_order_services(
        cls, db: AsyncSession, outsource_order_id: int, updated_by: int
    ) -> None:
        await cls.update_status_services(db, outsource_order_id, 4, updated_by)

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'WW{today}'
        result = await db.execute(
            text(f"SELECT order_no FROM outsource_order WHERE order_no LIKE '{prefix}%' ORDER BY order_no DESC LIMIT 1")
            
        )
        last_no = result.scalar()
        if last_no:
            seq = int(last_no[-4:]) + 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def get_tracking_list_services(
        cls, db: AsyncSession, outsource_order_id: int
    ) -> list[OutsourceTrackingModel]:
        tracking_list = await OutsourceTrackingDao.get_tracking_by_order_id(db, outsource_order_id)
        return [OutsourceTrackingModel.model_validate(t) for t in tracking_list]

    @classmethod
    async def add_tracking_services(
        cls, db: AsyncSession, tracking: OutsourceTrackingModel, created_by: int
    ) -> OutsourceTracking:
        tracking.created_by = created_by
        tracking.tracking_time = datetime.now()
        if not tracking.tracker_id:
            tracking.tracker_id = created_by
        result = await OutsourceTrackingDao.add_tracking_dao(db, tracking)
        await db.commit()
        return result
