from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.purchase_order_detail_vo import (
    PurchaseOrderDetailModel,
    PurchaseOrderDetailPageQueryModel,
    DeletePurchaseOrderDetailModel,
)


class PurchaseOrderDetailService:
    """
    采购订单明细服务层
    """

    @classmethod
    async def get_purchase_order_detail_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseOrderDetailModel]:
        purchase_order_detail_list_result = await PurchaseOrderDetailDao.get_purchase_order_detail_list(db, query_object, is_page)
        return purchase_order_detail_list_result

    @classmethod
    async def add_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_detail: PurchaseOrderDetailModel) -> None:
        await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, purchase_order_detail)
        await db.commit()

    @classmethod
    async def edit_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_detail: PurchaseOrderDetailModel) -> None:
        purchase_order_detail_dict = purchase_order_detail.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(db, purchase_order_detail_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_order_detail_services(cls, db: AsyncSession, delete_purchase_order_detail: DeletePurchaseOrderDetailModel) -> None:
        purchase_order_detail_id_list = delete_purchase_order_detail.ids.split(',') if delete_purchase_order_detail.ids else []
        if purchase_order_detail_id_list:
            await PurchaseOrderDetailDao.delete_purchase_order_detail_dao(db, [int(purchase_order_detail_id) for purchase_order_detail_id in purchase_order_detail_id_list])
            await db.commit()

    @classmethod
    async def get_purchase_order_detail_detail_services(cls, db: AsyncSession, purchase_order_detail_id: int) -> PurchaseOrderDetail | None:
        purchase_order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, purchase_order_detail_id)
        return purchase_order_detail
