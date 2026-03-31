from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_detail_vo import (
    PurchaseRequestDetailModel,
    PurchaseRequestDetailPageQueryModel,
    DeletePurchaseRequestDetailModel,
)


class PurchaseRequestDetailService:
    """
    采购申请明细服务层
    """

    @classmethod
    async def get_purchase_request_detail_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestDetailModel]:
        purchase_request_detail_list_result = await PurchaseRequestDetailDao.get_purchase_request_detail_list(db, query_object, is_page)
        return purchase_request_detail_list_result

    @classmethod
    async def add_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        await PurchaseRequestDetailDao.add_purchase_request_detail_dao(db, purchase_request_detail)
        await db.commit()

    @classmethod
    async def edit_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        purchase_request_detail_dict = purchase_request_detail.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(db, purchase_request_detail_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_request_detail_services(cls, db: AsyncSession, delete_purchase_request_detail: DeletePurchaseRequestDetailModel) -> None:
        purchase_request_detail_id_list = delete_purchase_request_detail.ids.split(',') if delete_purchase_request_detail.ids else []
        if purchase_request_detail_id_list:
            await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, [int(purchase_request_detail_id) for purchase_request_detail_id in purchase_request_detail_id_list])
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_detail_services(cls, db: AsyncSession, purchase_request_detail_id: int) -> PurchaseRequestDetail | None:
        purchase_request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, purchase_request_detail_id)
        return purchase_request_detail
