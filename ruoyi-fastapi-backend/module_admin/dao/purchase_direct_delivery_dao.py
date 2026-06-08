from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery, PurchaseDirectDeliveryConfirm
from module_admin.entity.vo.purchase_direct_delivery_vo import PurchaseDirectDeliveryModel, PurchaseDirectDeliveryPageQueryModel
from utils.page_util import PageUtil


class PurchaseDirectDeliveryDao:
    """Data access for purchase direct delivery."""

    @classmethod
    async def get_by_id(cls, db: AsyncSession, direct_delivery_id: int) -> PurchaseDirectDelivery | None:
        result = await db.execute(
            select(PurchaseDirectDelivery).where(
                PurchaseDirectDelivery.id == direct_delivery_id,
                PurchaseDirectDelivery.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: PurchaseDirectDeliveryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(PurchaseDirectDelivery)
            .where(
                PurchaseDirectDelivery.delivery_no.like(f'%{query_object.delivery_no}%')
                if query_object.delivery_no
                else True,
                PurchaseDirectDelivery.purchase_order_id == query_object.purchase_order_id
                if query_object.purchase_order_id is not None
                else True,
                PurchaseDirectDelivery.purchase_order_detail_id == query_object.purchase_order_detail_id
                if query_object.purchase_order_detail_id is not None
                else True,
                PurchaseDirectDelivery.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                PurchaseDirectDelivery.material_supplier_id == query_object.material_supplier_id
                if query_object.material_supplier_id is not None
                else True,
                PurchaseDirectDelivery.outsource_processor_id == query_object.outsource_processor_id
                if query_object.outsource_processor_id is not None
                else True,
                PurchaseDirectDelivery.status == query_object.status if query_object.status else True,
                PurchaseDirectDelivery.is_deleted == 0,
            )
            .order_by(PurchaseDirectDelivery.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, direct_delivery: PurchaseDirectDeliveryModel) -> PurchaseDirectDelivery:
        db_direct_delivery = PurchaseDirectDelivery(
            **direct_delivery.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_direct_delivery)
        await db.flush()
        return db_direct_delivery

    @classmethod
    async def edit(cls, db: AsyncSession, direct_delivery: dict) -> None:
        await db.execute(
            update(PurchaseDirectDelivery)
            .where(PurchaseDirectDelivery.id == direct_delivery.get('id'))
            .values(**direct_delivery)
        )

    @classmethod
    async def delete(cls, db: AsyncSession, direct_delivery_ids: list[int]) -> None:
        await db.execute(delete(PurchaseDirectDelivery).where(PurchaseDirectDelivery.id.in_(direct_delivery_ids)))


class PurchaseDirectDeliveryConfirmDao:
    """Data access for purchase direct delivery confirmation logs."""

    @classmethod
    async def add(cls, db: AsyncSession, confirm_log: dict) -> PurchaseDirectDeliveryConfirm:
        db_confirm_log = PurchaseDirectDeliveryConfirm(**confirm_log)
        db.add(db_confirm_log)
        await db.flush()
        return db_confirm_log
