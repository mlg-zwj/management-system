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

    @staticmethod
    async def get_latest_by_plan_ids(db: AsyncSession, plan_ids: list[int]) -> dict[int, OutsourceDeliveryReceipt]:
        if not plan_ids:
            return {}
        result = await db.execute(
            select(OutsourceDeliveryReceipt)
            .where(
                OutsourceDeliveryReceipt.delivery_plan_id.in_(plan_ids),
                OutsourceDeliveryReceipt.is_deleted != 1,
            )
            .order_by(OutsourceDeliveryReceipt.delivery_plan_id.asc(), OutsourceDeliveryReceipt.id.desc())
        )
        receipt_map: dict[int, OutsourceDeliveryReceipt] = {}
        for receipt in result.scalars().all():
            plan_id = int(receipt.delivery_plan_id)
            if plan_id not in receipt_map:
                receipt_map[plan_id] = receipt
        return receipt_map


class OutsourceDeliveryCompanyConfirmDao:
    @staticmethod
    async def add(db: AsyncSession, confirm: OutsourceDeliveryCompanyConfirm) -> OutsourceDeliveryCompanyConfirm:
        db.add(confirm)
        await db.flush()
        return confirm

    @staticmethod
    async def get_by_plan_receipt(
        db: AsyncSession,
        delivery_plan_id: int,
        receipt_id: int,
    ) -> OutsourceDeliveryCompanyConfirm | None:
        return await db.scalar(
            select(OutsourceDeliveryCompanyConfirm)
            .where(
                OutsourceDeliveryCompanyConfirm.delivery_plan_id == delivery_plan_id,
                OutsourceDeliveryCompanyConfirm.receipt_id == receipt_id,
                OutsourceDeliveryCompanyConfirm.is_deleted != 1,
            )
            .order_by(OutsourceDeliveryCompanyConfirm.id.desc())
        )

    @staticmethod
    async def get_latest_by_plan_ids(db: AsyncSession, plan_ids: list[int]) -> dict[int, OutsourceDeliveryCompanyConfirm]:
        if not plan_ids:
            return {}
        result = await db.execute(
            select(OutsourceDeliveryCompanyConfirm)
            .where(
                OutsourceDeliveryCompanyConfirm.delivery_plan_id.in_(plan_ids),
                OutsourceDeliveryCompanyConfirm.is_deleted != 1,
            )
            .order_by(
                OutsourceDeliveryCompanyConfirm.delivery_plan_id.asc(),
                OutsourceDeliveryCompanyConfirm.id.desc(),
            )
        )
        confirm_map: dict[int, OutsourceDeliveryCompanyConfirm] = {}
        for confirm in result.scalars().all():
            plan_id = int(confirm.delivery_plan_id)
            if plan_id not in confirm_map:
                confirm_map[plan_id] = confirm
        return confirm_map


class PurchaseVirtualStockFlowDao:
    @staticmethod
    async def add(db: AsyncSession, flow: PurchaseVirtualStockFlow) -> PurchaseVirtualStockFlow:
        db.add(flow)
        await db.flush()
        return flow

    @staticmethod
    async def get_by_company_confirm_and_type(
        db: AsyncSession,
        company_confirm_id: int,
        flow_type: str,
    ) -> PurchaseVirtualStockFlow | None:
        return await db.scalar(
            select(PurchaseVirtualStockFlow)
            .where(
                PurchaseVirtualStockFlow.company_confirm_id == company_confirm_id,
                PurchaseVirtualStockFlow.flow_type == flow_type,
                PurchaseVirtualStockFlow.is_deleted != 1,
            )
            .order_by(PurchaseVirtualStockFlow.id.desc())
        )

    @staticmethod
    async def get_by_ids(db: AsyncSession, flow_ids: list[int]) -> dict[int, PurchaseVirtualStockFlow]:
        normalized_ids = sorted({int(flow_id) for flow_id in flow_ids if flow_id is not None})
        if not normalized_ids:
            return {}
        result = await db.execute(
            select(PurchaseVirtualStockFlow).where(
                PurchaseVirtualStockFlow.id.in_(normalized_ids),
                PurchaseVirtualStockFlow.is_deleted != 1,
            )
        )
        return {int(flow.id): flow for flow in result.scalars().all()}
