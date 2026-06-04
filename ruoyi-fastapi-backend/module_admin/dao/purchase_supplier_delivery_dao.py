from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryChangeLog,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryException,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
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


class PurchaseSupplierDeliveryExceptionDao:
    """Data access for supplier delivery exceptions."""

    @classmethod
    async def get_list(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryExceptionPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(
                PurchaseSupplierDeliveryException.id,
                PurchaseSupplierDeliveryException.delivery_id,
                PurchaseSupplierDeliveryException.delivery_detail_id,
                PurchaseSupplierDeliveryException.purchase_order_id,
                PurchaseSupplierDeliveryException.purchase_order_no,
                PurchaseSupplierDeliveryException.purchase_order_detail_id,
                PurchaseSupplierDeliveryException.partner_id,
                PurchaseSupplierDeliveryException.partner_name,
                PurchaseSupplierDeliveryException.material_id,
                PurchaseSupplierDeliveryException.material_no,
                PurchaseSupplierDeliveryException.material_name,
                PurchaseSupplierDeliveryException.exception_qty,
                PurchaseSupplierDeliveryException.exception_type,
                PurchaseSupplierDeliveryException.remark,
                PurchaseSupplierDeliveryException.process_status,
                PurchaseSupplierDeliveryException.process_remark,
                PurchaseSupplierDeliveryException.created_by,
                PurchaseSupplierDeliveryException.created_at,
                PurchaseSupplierDeliveryException.updated_by,
                PurchaseSupplierDeliveryException.updated_at,
                PurchaseSupplierDelivery.delivery_no,
                PurchaseSupplierDelivery.logistics_no,
                PurchaseSupplierDelivery.delivery_time,
                PurchaseSupplierDelivery.expected_arrival_time,
            )
            .select_from(PurchaseSupplierDeliveryException)
            .outerjoin(
                PurchaseSupplierDelivery,
                PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryException.delivery_id,
            )
            .where(
                PurchaseSupplierDeliveryException.delivery_id == query_object.delivery_id
                if query_object.delivery_id is not None
                else True,
                PurchaseSupplierDeliveryException.partner_id == query_object.partner_id
                if query_object.partner_id is not None
                else True,
                PurchaseSupplierDeliveryException.process_status == query_object.process_status
                if query_object.process_status
                else True,
                PurchaseSupplierDeliveryException.exception_type == query_object.exception_type
                if query_object.exception_type
                else True,
                PurchaseSupplierDelivery.delivery_no.like(f'%{query_object.delivery_no}%')
                if query_object.delivery_no
                else True,
                PurchaseSupplierDeliveryException.purchase_order_no.like(f'%{query_object.purchase_order_no}%')
                if query_object.purchase_order_no
                else True,
                PurchaseSupplierDeliveryException.material_name.like(f'%{query_object.material_name}%')
                if query_object.material_name
                else True,
            )
            .order_by(PurchaseSupplierDeliveryException.id.desc())
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def get_list_by_delivery_id(cls, db: AsyncSession, delivery_id: int) -> list[PurchaseSupplierDeliveryException]:
        result = await db.execute(
            select(PurchaseSupplierDeliveryException)
            .where(PurchaseSupplierDeliveryException.delivery_id == delivery_id)
            .order_by(PurchaseSupplierDeliveryException.id.asc())
        )
        return result.scalars().all()

    @classmethod
    async def add(
        cls, db: AsyncSession, exception_row: PurchaseSupplierDeliveryExceptionModel
    ) -> PurchaseSupplierDeliveryException:
        db_exception = PurchaseSupplierDeliveryException(
            **exception_row.model_dump(exclude={'id', 'created_at'}, exclude_none=True)
        )
        db.add(db_exception)
        await db.flush()
        return db_exception

    @classmethod
    async def edit(cls, db: AsyncSession, exception_row: dict) -> None:
        await db.execute(
            update(PurchaseSupplierDeliveryException)
            .where(PurchaseSupplierDeliveryException.id == exception_row.get('id'))
            .values(**exception_row)
        )

    @classmethod
    async def get_by_id(cls, db: AsyncSession, exception_id: int) -> PurchaseSupplierDeliveryException | None:
        result = await db.execute(
            select(PurchaseSupplierDeliveryException).where(PurchaseSupplierDeliveryException.id == exception_id)
        )
        return result.scalars().first()

    @classmethod
    async def delete_by_delivery_id(cls, db: AsyncSession, delivery_id: int) -> None:
        await db.execute(delete(PurchaseSupplierDeliveryException).where(PurchaseSupplierDeliveryException.delivery_id == delivery_id))


class PurchaseSupplierDeliveryChangeLogDao:
    """Data access for supplier delivery edit audit logs."""

    @classmethod
    async def add(cls, db: AsyncSession, data: dict) -> PurchaseSupplierDeliveryChangeLog:
        db_log = PurchaseSupplierDeliveryChangeLog(**data)
        db.add(db_log)
        await db.flush()
        return db_log
