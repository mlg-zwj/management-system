from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel, PurchaseOrderDetailPageQueryModel
from utils.page_util import PageUtil


class PurchaseOrderDetailDao:
    """
    采购订单明细数据库操作层
    """

    @classmethod
    async def get_purchase_order_detail_by_id(cls, db: AsyncSession, purchase_order_detail_id: int) -> PurchaseOrderDetail | None:
        purchase_order_detail_info = (
            await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.id == purchase_order_detail_id))
        ).scalars().first()
        return purchase_order_detail_info

    @classmethod
    async def get_purchase_order_detail_list_by_order_id(
        cls, db: AsyncSession, order_id: int
    ) -> list[PurchaseOrderDetail]:
        result = await db.execute(
            select(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == order_id).order_by(PurchaseOrderDetail.id)
        )
        return result.scalars().all()

    @classmethod
    async def get_purchase_order_detail_list(
        cls, db: AsyncSession, query_object: PurchaseOrderDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(PurchaseOrderDetail)
            .where(
                PurchaseOrderDetail.order_id == query_object.order_id if query_object.order_id is not None else True,
                PurchaseOrderDetail.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                PurchaseOrderDetail.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                PurchaseOrderDetail.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
            )
            .order_by(PurchaseOrderDetail.id.asc())
            .distinct()
        )
        purchase_order_detail_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_order_detail_list

    @classmethod
    async def add_purchase_order_detail_dao(cls, db: AsyncSession, purchase_order_detail: PurchaseOrderDetailModel) -> PurchaseOrderDetail:
        db_purchase_order_detail = PurchaseOrderDetail(
            **purchase_order_detail.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_purchase_order_detail)
        await db.flush()
        return db_purchase_order_detail

    @classmethod
    async def edit_purchase_order_detail_dao(cls, db: AsyncSession, purchase_order_detail: dict) -> None:
        await db.execute(
            update(PurchaseOrderDetail).where(PurchaseOrderDetail.id == purchase_order_detail.get('id')).values(**purchase_order_detail)
        )

    @classmethod
    async def delete_purchase_order_detail_dao(cls, db: AsyncSession, purchase_order_detail_ids: list[int]) -> None:
        await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.id.in_(purchase_order_detail_ids)))
