from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)


class PurchaseRequestService:
    """
    采购申请单服务层
    """

    @classmethod
    async def get_purchase_request_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestModel]:
        purchase_request_list_result = await PurchaseRequestDao.get_purchase_request_list(db, query_object, is_page)
        return purchase_request_list_result

    @classmethod
    async def add_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> int:
        db_purchase_request = await PurchaseRequestDao.add_purchase_request_dao(db, purchase_request)
        purchase_request_id = db_purchase_request.id
        await db.commit()
        return purchase_request_id

    @classmethod
    async def edit_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> None:
        purchase_request_dict = purchase_request.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseRequestDao.edit_purchase_request_dao(db, purchase_request_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_request_services(cls, db: AsyncSession, delete_purchase_request: DeletePurchaseRequestModel) -> None:
        purchase_request_id_list = delete_purchase_request.ids.split(',') if delete_purchase_request.ids else []
        if purchase_request_id_list:
            await PurchaseRequestDao.delete_purchase_request_dao(db, [int(purchase_request_id) for purchase_request_id in purchase_request_id_list])
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        return purchase_request
