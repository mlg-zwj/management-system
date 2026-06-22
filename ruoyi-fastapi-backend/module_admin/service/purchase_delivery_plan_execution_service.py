from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_delivery_plan_dao import (
    OutsourceDeliveryReceiptDao,
    PurchaseDeliveryPlanDao,
)
from module_admin.entity.do.purchase_delivery_plan_do import OutsourceDeliveryReceipt
from module_admin.entity.vo.purchase_delivery_plan_vo import OutsourceDeliveryReceiptModel


class PurchaseDeliveryPlanExecutionService:
    """Handle supplier shipping and outsource processor receipt for delivery plans."""

    PENDING_SHIP = 'pending_ship'
    SUPPLIER_SHIPPED = 'supplier_shipped'
    PROCESSOR_RECEIVED = 'processor_received'
    COMPANY_PENDING_CONFIRM = 'company_pending_confirm'

    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'

    _fallback_no_sequences: dict[str, int] = {}

    @staticmethod
    def _to_decimal(value: Decimal | int | float | str | None) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

    @classmethod
    async def _generate_no(cls, db: AsyncSession, model, column_name: str, prefix: str) -> str:
        today = datetime.now().strftime('%Y%m%d')
        full_prefix = f'{prefix}{today}'
        max_no = None
        if hasattr(db, 'scalar'):
            column = getattr(model, column_name)
            max_no = await db.scalar(select(func.max(column)).where(column.like(f'{full_prefix}%')))
        sequence = 1
        if max_no and len(max_no) >= len(full_prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        elif not max_no:
            cls._fallback_no_sequences[full_prefix] = cls._fallback_no_sequences.get(full_prefix, 0) + 1
            sequence = cls._fallback_no_sequences[full_prefix]
        return f'{full_prefix}{sequence:04d}'

    @classmethod
    async def processor_receipt_services(
        cls,
        db: AsyncSession,
        payload: OutsourceDeliveryReceiptModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(payload.delivery_plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        if plan.receive_mode != cls.DIRECT_TO_OUTSOURCE:
            raise ValueError('只有直送委外计划允许委外商确认收货')
        if plan.status != cls.SUPPLIER_SHIPPED:
            raise ValueError('只有供应商已发货的送货计划允许收货')

        received_qty = cls._to_decimal(payload.received_quantity)
        shipped_qty = cls._to_decimal(plan.shipped_quantity)
        if received_qty <= 0:
            raise ValueError('收货数量必须大于0')
        if received_qty > shipped_qty:
            raise ValueError('收货数量不能超过发货数量')

        receipt = OutsourceDeliveryReceipt(
            receipt_no=await cls._generate_no(db, OutsourceDeliveryReceipt, 'receipt_no', 'ODR'),
            delivery_plan_id=plan.id,
            purchase_order_id=plan.purchase_order_id,
            purchase_order_detail_id=plan.purchase_order_detail_id,
            supplier_id=plan.supplier_id,
            supplier_name=plan.supplier_name,
            processor_id=plan.receiver_partner_id,
            processor_name=plan.receiver_partner_name,
            received_quantity=received_qty,
            qualified_quantity=payload.qualified_quantity if payload.qualified_quantity is not None else received_qty,
            exception_quantity=payload.exception_quantity or Decimal('0'),
            receipt_status=cls.PROCESSOR_RECEIVED,
            receipt_voucher=payload.receipt_voucher,
            exception_remark=payload.exception_remark,
            received_by=operator_id,
            received_by_name=operator_name,
            received_time=datetime.now(),
            remark=payload.remark,
        )
        await OutsourceDeliveryReceiptDao.add(db, receipt)
        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'received_quantity': received_qty,
                'status': cls.COMPANY_PENDING_CONFIRM,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def supplier_ship_plan_services(
        cls,
        db: AsyncSession,
        *,
        plan_id: int,
        supplier_id: int,
        shipped_quantity: Decimal,
        operator_id: int | None,
        logistics_no: str | None = None,
        remark: str | None = None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        if int(plan.supplier_id or 0) != int(supplier_id):
            raise ValueError('供应商无权操作该送货计划')
        if plan.status != cls.PENDING_SHIP:
            raise ValueError('只有待发货送货计划允许供应商发货')
        ship_qty = cls._to_decimal(shipped_quantity)
        if ship_qty <= 0:
            raise ValueError('发货数量必须大于0')
        if ship_qty > cls._to_decimal(plan.planned_quantity):
            raise ValueError('发货数量不能超过计划数量')
        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'shipped_quantity': ship_qty,
                'status': cls.SUPPLIER_SHIPPED,
                'remark': remark or getattr(plan, 'remark', None),
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
