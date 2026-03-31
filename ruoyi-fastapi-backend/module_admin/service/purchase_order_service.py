from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.vo.purchase_order_vo import (
    PurchaseOrderModel,
    PurchaseOrderPageQueryModel,
    DeletePurchaseOrderModel,
)


class PurchaseOrderService:
    """
    采购订单服务层
    """

    @staticmethod
    async def _fill_partner_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        if not purchase_order.partner_id:
            return
        partner = await PartnerDao.get_partner_by_id(db, purchase_order.partner_id)
        if not partner:
            return
        purchase_order.partner_name = partner.partner_name
        if not purchase_order.contact_person:
            purchase_order.contact_person = partner.contact_name
        if not purchase_order.contact_phone:
            purchase_order.contact_phone = partner.contact_phone

    @classmethod
    async def get_purchase_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseOrderModel]:
        purchase_order_list_result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        return purchase_order_list_result

    @classmethod
    async def add_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        if not purchase_order.order_no:
            purchase_order.order_no = await cls.generate_order_no(db)
        await cls._fill_partner_snapshot(db, purchase_order)
        purchase_order.status = 0
        db_purchase_order = await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)
        await db.commit()
        return db_purchase_order

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PO{today}'
        result = await db.execute(
            select(PurchaseOrder.order_no)
            .where(PurchaseOrder.order_no.like(f'{prefix}%'))
            .order_by(PurchaseOrder.order_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if last_no:
            suffix = last_no.replace(prefix, '', 1)
            seq = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def edit_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await cls._fill_partner_snapshot(db, purchase_order)
        purchase_order_dict = purchase_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseOrderDao.edit_purchase_order_dao(db, purchase_order_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_order_services(cls, db: AsyncSession, delete_purchase_order: DeletePurchaseOrderModel) -> None:
        purchase_order_id_list = delete_purchase_order.ids.split(',') if delete_purchase_order.ids else []
        if purchase_order_id_list:
            await PurchaseOrderDao.delete_purchase_order_dao(db, [int(purchase_order_id) for purchase_order_id in purchase_order_id_list])
            await db.commit()

    @classmethod
    async def get_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_id: int) -> PurchaseOrder | None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        return purchase_order
