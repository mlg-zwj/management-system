from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_delivery_plan_dao import PurchaseDeliveryPlanDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseDeliveryPlan
from module_admin.entity.vo.purchase_delivery_plan_vo import PurchaseDeliveryPlanSplitModel


class PurchaseDeliveryPlanSplitService:
    """Create delivery plans from purchase order detail split payloads."""

    PENDING_SHIP = 'pending_ship'

    _fallback_plan_sequence = 0

    @staticmethod
    def _to_decimal(value: Decimal | int | float | str | None) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

    @classmethod
    def validate_split_quantities(
        cls,
        *,
        order_quantity: Decimal | int | float | str,
        existing_active_quantity: Decimal | int | float | str,
        new_plan_quantities: list[Decimal | int | float | str],
    ) -> None:
        order_qty = cls._to_decimal(order_quantity)
        existing_qty = cls._to_decimal(existing_active_quantity)
        new_qty = sum((cls._to_decimal(item) for item in new_plan_quantities), Decimal('0'))
        if new_qty <= 0:
            raise ValueError('送货计划数量必须大于0')
        if existing_qty + new_qty > order_qty:
            raise ValueError('送货计划数量合计不能超过采购订单明细数量')

    @classmethod
    async def generate_plan_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PDP{today}'
        max_no = None
        if hasattr(db, 'scalar'):
            max_no = await db.scalar(
                select(func.max(PurchaseDeliveryPlan.plan_no)).where(PurchaseDeliveryPlan.plan_no.like(f'{prefix}%'))
            )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        elif not max_no:
            cls._fallback_plan_sequence += 1
            sequence = cls._fallback_plan_sequence
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def split_order_detail_services(
        cls,
        db: AsyncSession,
        payload: PurchaseDeliveryPlanSplitModel,
        operator_id: int | None,
    ) -> None:
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db,
            int(payload.purchase_order_detail_id),
        )
        if not order_detail:
            raise ValueError('采购订单明细不存在')
        if order_detail.order_id is None:
            raise ValueError('采购订单明细缺少订单ID')
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, int(order_detail.order_id))
        if not purchase_order:
            raise ValueError('采购订单不存在')

        existing_qty = Decimal('0')
        if not payload.replace_existing_pending:
            existing_qty = await PurchaseDeliveryPlanDao.get_active_quantity_by_order_detail_id(
                db,
                int(order_detail.id),
            )
        cls.validate_split_quantities(
            order_quantity=order_detail.quantity or 0,
            existing_active_quantity=existing_qty,
            new_plan_quantities=[item.planned_quantity for item in payload.plans],
        )

        for item in payload.plans:
            plan = PurchaseDeliveryPlan(
                plan_no=await cls.generate_plan_no(db),
                purchase_order_id=int(order_detail.order_id),
                purchase_order_no=order_detail.order_no or purchase_order.get('order_no'),
                purchase_order_detail_id=int(order_detail.id),
                supplier_id=purchase_order.get('partner_id'),
                supplier_name=purchase_order.get('partner_name'),
                material_id=order_detail.material_id,
                material_no=order_detail.material_no,
                material_name=order_detail.material_name,
                specification=order_detail.specification,
                unit=order_detail.unit,
                mold_id=order_detail.mold_id,
                mold_no=order_detail.mold_no,
                part_id=order_detail.part_id,
                part_no=getattr(order_detail, 'part_no', None),
                part_name=order_detail.part_name,
                planned_quantity=item.planned_quantity,
                receive_mode=item.receive_mode,
                receive_site_id=item.receive_site_id,
                receive_site_name=item.receive_site_name,
                receive_site_type=item.receive_site_type,
                receiver_partner_id=item.receiver_partner_id,
                receiver_partner_name=item.receiver_partner_name,
                address_snapshot=item.address_snapshot,
                contact_snapshot=item.contact_snapshot,
                phone_snapshot=item.phone_snapshot,
                status=cls.PENDING_SHIP,
                remark=item.remark,
                created_by=operator_id,
                created_at=datetime.now(),
                is_deleted=0,
            )
            await PurchaseDeliveryPlanDao.add_plan(db, plan)
        await db.commit()
