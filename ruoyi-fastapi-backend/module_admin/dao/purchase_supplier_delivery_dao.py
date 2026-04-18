from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryPageQueryModel,
)
from utils.page_util import PageUtil


class PurchaseSupplierDeliveryDao:
    """Data access for supplier delivery."""

    @classmethod
    async def get_by_id(cls, db: AsyncSession, delivery_id: int) -> PurchaseSupplierDelivery | None:
        result = await db.execute(
            select(PurchaseSupplierDelivery).where(
                PurchaseSupplierDelivery.id == delivery_id,
                PurchaseSupplierDelivery.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: PurchaseSupplierDeliveryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(PurchaseSupplierDelivery)
            .where(
                PurchaseSupplierDelivery.delivery_no.like(f'%{query_object.delivery_no}%')
                if query_object.delivery_no
                else True,
                PurchaseSupplierDelivery.purchase_order_id == query_object.purchase_order_id
                if query_object.purchase_order_id is not None
                else True,
                PurchaseSupplierDelivery.partner_id == query_object.partner_id
                if query_object.partner_id is not None
                else True,
                PurchaseSupplierDelivery.status == query_object.status if query_object.status else True,
                PurchaseSupplierDelivery.is_deleted == 0,
            )
            .order_by(PurchaseSupplierDelivery.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, delivery: PurchaseSupplierDeliveryModel) -> PurchaseSupplierDelivery:
        db_delivery = PurchaseSupplierDelivery(
            **delivery.model_dump(exclude={'id', 'created_at', 'updated_at', 'detail_list'}, exclude_none=True)
        )
        db.add(db_delivery)
        await db.flush()
        return db_delivery

    @classmethod
    async def edit(cls, db: AsyncSession, delivery: dict) -> None:
        if 'detail_list' in delivery:
            del delivery['detail_list']
        await db.execute(update(PurchaseSupplierDelivery).where(PurchaseSupplierDelivery.id == delivery.get('id')).values(**delivery))

    @classmethod
    async def delete(cls, db: AsyncSession, delivery_ids: list[int]) -> None:
        await db.execute(delete(PurchaseSupplierDelivery).where(PurchaseSupplierDelivery.id.in_(delivery_ids)))


class PurchaseSupplierDeliveryDetailDao:
    """Data access for supplier delivery detail."""

    @classmethod
    async def get_by_id(cls, db: AsyncSession, detail_id: int) -> PurchaseSupplierDeliveryDetail | None:
        result = await db.execute(select(PurchaseSupplierDeliveryDetail).where(PurchaseSupplierDeliveryDetail.id == detail_id))
        return result.scalars().first()

    @classmethod
    async def get_list_by_delivery_id(cls, db: AsyncSession, delivery_id: int) -> list[PurchaseSupplierDeliveryDetail]:
        result = await db.execute(
            select(PurchaseSupplierDeliveryDetail)
            .where(PurchaseSupplierDeliveryDetail.delivery_id == delivery_id)
            .order_by(PurchaseSupplierDeliveryDetail.id)
        )
        return result.scalars().all()

    @classmethod
    async def add(cls, db: AsyncSession, detail: PurchaseSupplierDeliveryDetailModel) -> PurchaseSupplierDeliveryDetail:
        db_detail = PurchaseSupplierDeliveryDetail(
            **detail.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_detail)
        await db.flush()
        return db_detail

    @classmethod
    async def edit(cls, db: AsyncSession, detail: dict) -> None:
        await db.execute(
            update(PurchaseSupplierDeliveryDetail)
            .where(PurchaseSupplierDeliveryDetail.id == detail.get('id'))
            .values(**detail)
        )

    @classmethod
    async def delete_by_delivery_id(cls, db: AsyncSession, delivery_id: int) -> None:
        await db.execute(delete(PurchaseSupplierDeliveryDetail).where(PurchaseSupplierDeliveryDetail.delivery_id == delivery_id))
