from typing import Any

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel, PurchaseOrderPageQueryModel
from utils.page_util import PageUtil


class PurchaseOrderDao:
    """
    采购订单数据库操作层
    """

    @classmethod
    async def get_purchase_order_by_id(cls, db: AsyncSession, purchase_order_id: int) -> dict[str, Any] | None:
        result = await db.execute(
            select(
                PurchaseOrder.id,
                PurchaseOrder.order_no,
                PurchaseOrder.request_id,
                PurchaseOrder.request_no,
                PurchaseOrder.partner_id,
                PurchaseOrder.partner_name,
                PurchaseOrder.contact_person,
                PurchaseOrder.contact_phone,
                PurchaseOrder.total_amount,
                PurchaseOrder.status,
                PurchaseOrder.order_date,
                PurchaseOrder.expected_date,
                PurchaseOrder.payment_status,
                PurchaseOrder.payment_amount,
                PurchaseOrder.buyer_id,
                PurchaseOrder.buyer_name,
                SysUser.phonenumber.label('buyer_phone'),
                PurchaseOrder.remark,
                PurchaseOrder.created_at,
                PurchaseOrder.updated_at,
                PurchaseOrder.is_deleted,
                PurchaseOrder.created_by,
                PurchaseOrder.updated_by,
            )
            .outerjoin(SysUser, PurchaseOrder.buyer_id == SysUser.user_id)
            .where(PurchaseOrder.id == purchase_order_id)
        )
        row = result.first()
        return dict(row._mapping) if row else None

    @classmethod
    async def get_purchase_order_list(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        detail_subquery = (
            select(
                PurchaseOrderDetail.order_id,
                func.max(PurchaseOrderDetail.mold_no).label('mold_no'),
            )
            .group_by(PurchaseOrderDetail.order_id)
            .subquery()
        )
        query = (
            select(
                PurchaseOrder.id,
                PurchaseOrder.order_no,
                PurchaseOrder.request_id,
                PurchaseOrder.request_no,
                detail_subquery.c.mold_no.label('mold_no'),
                PurchaseOrder.partner_id,
                PurchaseOrder.partner_name,
                PurchaseOrder.contact_person,
                PurchaseOrder.contact_phone,
                PurchaseOrder.total_amount,
                PurchaseOrder.status,
                PurchaseOrder.order_date,
                PurchaseOrder.expected_date,
                PurchaseOrder.payment_status,
                PurchaseOrder.payment_amount,
                PurchaseOrder.buyer_id,
                PurchaseOrder.buyer_name,
                SysUser.phonenumber.label('buyer_phone'),
                PurchaseOrder.remark,
                PurchaseOrder.created_at,
                PurchaseOrder.updated_at,
                PurchaseOrder.is_deleted,
                PurchaseOrder.created_by,
                PurchaseOrder.updated_by,
            )
            .outerjoin(detail_subquery, PurchaseOrder.id == detail_subquery.c.order_id)
            .outerjoin(SysUser, PurchaseOrder.buyer_id == SysUser.user_id)
            .where(
                PurchaseOrder.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                PurchaseOrder.request_no.like(f'%{query_object.request_no}%') if query_object.request_no else True,
                PurchaseOrder.partner_id == query_object.partner_id if query_object.partner_id is not None else True,
                PurchaseOrder.status == query_object.status if query_object.status is not None else True,
                PurchaseOrder.buyer_id == query_object.buyer_id if query_object.buyer_id is not None else True,
                exists(
                    select(1).where(
                        PurchaseOrderDetail.order_id == PurchaseOrder.id,
                        PurchaseOrderDetail.mold_no.like(f'%{query_object.mold_no}%'),
                    )
                )
                if query_object.mold_no
                else True,
                PurchaseOrder.is_deleted == 0,
            )
            .order_by(PurchaseOrder.id.desc())
            .distinct()
        )
        purchase_order_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_order_list

    @classmethod
    async def add_purchase_order_dao(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        db_purchase_order = PurchaseOrder(
            **purchase_order.model_dump(exclude={'id', 'created_at', 'updated_at', 'buyer_phone', 'detail_list'}, exclude_none=True)
        )
        db.add(db_purchase_order)
        await db.flush()
        return db_purchase_order

    @classmethod
    async def edit_purchase_order_dao(cls, db: AsyncSession, purchase_order: dict) -> None:
        if 'buyer_phone' in purchase_order:
            del purchase_order['buyer_phone']
        if 'detail_list' in purchase_order:
            del purchase_order['detail_list']
        await db.execute(
            update(PurchaseOrder).where(PurchaseOrder.id == purchase_order.get('id')).values(**purchase_order)
        )

    @classmethod
    async def delete_purchase_order_dao(cls, db: AsyncSession, purchase_order_ids: list[int]) -> None:
        await db.execute(delete(PurchaseOrder).where(PurchaseOrder.id.in_(purchase_order_ids)))
