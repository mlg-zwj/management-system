from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_delivery_plan_do import (
    OutsourceDeliveryCompanyConfirm,
    OutsourceDeliveryReceipt,
    PurchaseDeliveryPlan,
    PurchaseVirtualStockFlow,
)


class PurchaseDeliveryPlanDao:
    @staticmethod
    async def get_by_id(db: AsyncSession, plan_id: int) -> PurchaseDeliveryPlan | None:
        return await db.scalar(
            select(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.id == plan_id, PurchaseDeliveryPlan.is_deleted != 1)
        )

    @staticmethod
    async def get_active_quantity_by_order_detail_id(db: AsyncSession, order_detail_id: int) -> Decimal:
        value = await db.scalar(
            select(func.coalesce(func.sum(PurchaseDeliveryPlan.planned_quantity), 0)).where(
                PurchaseDeliveryPlan.purchase_order_detail_id == order_detail_id,
                PurchaseDeliveryPlan.status != 'cancelled',
                PurchaseDeliveryPlan.is_deleted != 1,
            )
        )
        return Decimal(str(value or 0))

    @staticmethod
    async def add_plan(db: AsyncSession, plan: PurchaseDeliveryPlan) -> PurchaseDeliveryPlan:
        db.add(plan)
        await db.flush()
        return plan

    @staticmethod
    async def get_list(db: AsyncSession, query_object, is_page: bool = False):
        stmt = select(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.is_deleted != 1)
        if getattr(query_object, 'purchase_order_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.purchase_order_id == query_object.purchase_order_id)
        if getattr(query_object, 'purchase_order_detail_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.purchase_order_detail_id == query_object.purchase_order_detail_id)
        if getattr(query_object, 'supplier_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.supplier_id == query_object.supplier_id)
        if getattr(query_object, 'receiver_partner_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.receiver_partner_id == query_object.receiver_partner_id)
        if getattr(query_object, 'receive_mode', None):
            stmt = stmt.where(PurchaseDeliveryPlan.receive_mode == query_object.receive_mode)
        if getattr(query_object, 'status', None):
            stmt = stmt.where(PurchaseDeliveryPlan.status == query_object.status)
        stmt = stmt.order_by(PurchaseDeliveryPlan.id.desc())

        if not is_page:
            result = await db.execute(stmt)
            return result.scalars().all()

        total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
        page_num = int(getattr(query_object, 'page_num', 1) or 1)
        page_size = int(getattr(query_object, 'page_size', 10) or 10)
        result = await db.execute(stmt.offset((page_num - 1) * page_size).limit(page_size))
        total_count = total or 0
        return PageModel(
            rows=list(result.scalars().all()),
            pageNum=page_num,
            pageSize=page_size,
            total=total_count,
            hasNext=total_count > page_num * page_size,
        )

    @staticmethod
    async def edit_plan(db: AsyncSession, payload: dict) -> None:
        plan_id = payload.pop('id')
        await db.execute(update(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.id == plan_id).values(**payload))


class OutsourceDeliveryReceiptDao:
    @staticmethod
    async def add(db: AsyncSession, receipt: OutsourceDeliveryReceipt) -> OutsourceDeliveryReceipt:
        db.add(receipt)
        await db.flush()
        return receipt

    @staticmethod
    async def get_by_id(db: AsyncSession, receipt_id: int) -> OutsourceDeliveryReceipt | None:
        return await db.scalar(
            select(OutsourceDeliveryReceipt).where(
                OutsourceDeliveryReceipt.id == receipt_id,
                OutsourceDeliveryReceipt.is_deleted != 1,
            )
        )


class OutsourceDeliveryCompanyConfirmDao:
    @staticmethod
    async def add(db: AsyncSession, confirm: OutsourceDeliveryCompanyConfirm) -> OutsourceDeliveryCompanyConfirm:
        db.add(confirm)
        await db.flush()
        return confirm


class PurchaseVirtualStockFlowDao:
    @staticmethod
    async def add(db: AsyncSession, flow: PurchaseVirtualStockFlow) -> PurchaseVirtualStockFlow:
        db.add(flow)
        await db.flush()
        return flow
