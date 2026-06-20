from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_delivery_plan_dao import (
    OutsourceDeliveryCompanyConfirmDao,
    OutsourceDeliveryReceiptDao,
    PurchaseDeliveryPlanDao,
    PurchaseVirtualStockFlowDao,
)
from module_admin.entity.do.purchase_delivery_plan_do import (
    OutsourceDeliveryCompanyConfirm,
    PurchaseVirtualStockFlow,
)
from module_admin.entity.vo.purchase_delivery_plan_vo import OutsourceDeliveryCompanyConfirmModel


class PurchaseDeliveryPlanCompanyConfirmService:
    """Handle company confirmation and virtual stock flows for outsource delivery plans."""

    COMPANY_PENDING_CONFIRM = 'company_pending_confirm'
    COMPANY_CONFIRMED = 'company_confirmed'
    VIRTUAL_OUTBOUND_CREATED = 'virtual_outbound_created'

    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'

    VIRTUAL_PURCHASE_INBOUND = 'virtual_purchase_inbound'
    VIRTUAL_OUTSOURCE_OUTBOUND = 'virtual_outsource_outbound'

    _fallback_no_sequences: dict[str, int] = {}

    @staticmethod
    def _to_decimal(value: Decimal | int | float | str | None) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

    @classmethod
    def calc_company_confirm_amounts(
        cls,
        *,
        quantity: Decimal | int | float | str,
        purchase_in_price: Decimal | int | float | str,
        outsource_out_price: Decimal | int | float | str,
    ) -> dict[str, Decimal]:
        qty = cls._to_decimal(quantity)
        purchase_price = cls._to_decimal(purchase_in_price)
        outsource_price = cls._to_decimal(outsource_out_price)
        money = Decimal('0.01')
        purchase_amount = (qty * purchase_price).quantize(money, rounding=ROUND_HALF_UP)
        outsource_amount = (qty * outsource_price).quantize(money, rounding=ROUND_HALF_UP)
        return {
            'purchase_in_amount': purchase_amount,
            'outsource_out_amount': outsource_amount,
            'price_diff_amount': outsource_amount - purchase_amount,
        }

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
    async def company_confirm_services(
        cls,
        db: AsyncSession,
        payload: OutsourceDeliveryCompanyConfirmModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(payload.delivery_plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        receipt = await OutsourceDeliveryReceiptDao.get_by_id(db, int(payload.receipt_id))
        if not receipt:
            raise ValueError('委外收货记录不存在')
        if int(receipt.delivery_plan_id) != int(plan.id):
            raise ValueError('委外收货记录与送货计划不匹配')
        if plan.receive_mode != cls.DIRECT_TO_OUTSOURCE:
            raise ValueError('Only direct-to-outsource plans can create virtual stock flows')
        if plan.status != cls.COMPANY_PENDING_CONFIRM:
            raise ValueError('只有待本公司复核的送货计划允许确认')

        if not payload.create_virtual_flows:
            raise ValueError('Direct-to-outsource confirmation must create virtual stock flows')

        confirmed_qty = cls._to_decimal(payload.confirmed_quantity)
        if confirmed_qty <= 0:
            raise ValueError('本公司确认数量必须大于0')
        if confirmed_qty > cls._to_decimal(receipt.received_quantity):
            raise ValueError('本公司确认数量不能超过委外商实收数量')

        existing_confirm = await OutsourceDeliveryCompanyConfirmDao.get_by_plan_receipt(
            db,
            int(plan.id),
            int(receipt.id),
        )
        if existing_confirm:
            await cls.ensure_confirm_virtual_flows(
                db,
                plan=plan,
                receipt=receipt,
                confirm=existing_confirm,
                operator_id=operator_id,
                operator_name=operator_name,
            )
            await db.commit()
            return

        amounts = cls.calc_company_confirm_amounts(
            quantity=confirmed_qty,
            purchase_in_price=payload.purchase_in_price,
            outsource_out_price=payload.outsource_out_price,
        )
        confirm = OutsourceDeliveryCompanyConfirm(
            confirm_no=await cls._generate_no(db, OutsourceDeliveryCompanyConfirm, 'confirm_no', 'ODC'),
            delivery_plan_id=plan.id,
            receipt_id=receipt.id,
            confirmed_quantity=confirmed_qty,
            qualified_quantity=payload.qualified_quantity or confirmed_qty,
            purchase_in_price=payload.purchase_in_price,
            purchase_in_amount=amounts['purchase_in_amount'],
            outsource_out_price=payload.outsource_out_price,
            outsource_out_amount=amounts['outsource_out_amount'],
            price_diff_amount=amounts['price_diff_amount'],
            price_diff_reason=payload.price_diff_reason,
            confirm_status=cls.COMPANY_CONFIRMED,
            confirmed_by=operator_id,
            confirmed_by_name=operator_name,
            confirmed_time=datetime.now(),
            remark=payload.remark,
        )
        await OutsourceDeliveryCompanyConfirmDao.add(db, confirm)

        inbound_flow, outbound_flow = await cls.ensure_confirm_virtual_flows(
            db,
            plan=plan,
            receipt=receipt,
            confirm=confirm,
            operator_id=operator_id,
            operator_name=operator_name,
        )
        confirm.virtual_inbound_flow_id = inbound_flow.id
        confirm.virtual_outbound_flow_id = outbound_flow.id

        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'confirmed_quantity': confirmed_qty,
                'status': cls.VIRTUAL_OUTBOUND_CREATED,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def ensure_confirm_virtual_flows(
        cls,
        db: AsyncSession,
        *,
        plan,
        receipt,
        confirm,
        operator_id: int | None,
        operator_name: str | None,
    ) -> tuple[PurchaseVirtualStockFlow, PurchaseVirtualStockFlow]:
        inbound_flow = None
        outbound_flow = None
        if getattr(confirm, 'virtual_inbound_flow_id', None) is not None:
            inbound_flow = (
                await PurchaseVirtualStockFlowDao.get_by_ids(db, [int(confirm.virtual_inbound_flow_id)])
            ).get(int(confirm.virtual_inbound_flow_id))
        if getattr(confirm, 'virtual_outbound_flow_id', None) is not None:
            outbound_flow = (
                await PurchaseVirtualStockFlowDao.get_by_ids(db, [int(confirm.virtual_outbound_flow_id)])
            ).get(int(confirm.virtual_outbound_flow_id))
        if inbound_flow is None:
            inbound_flow = await PurchaseVirtualStockFlowDao.get_by_company_confirm_and_type(
                db,
                int(confirm.id),
                cls.VIRTUAL_PURCHASE_INBOUND,
            )
        if outbound_flow is None:
            outbound_flow = await PurchaseVirtualStockFlowDao.get_by_company_confirm_and_type(
                db,
                int(confirm.id),
                cls.VIRTUAL_OUTSOURCE_OUTBOUND,
            )

        quantity = cls._to_decimal(confirm.confirmed_quantity)
        if inbound_flow is None:
            inbound_flow = await cls.create_virtual_flow(
                db,
                plan=plan,
                receipt_id=int(receipt.id),
                company_confirm_id=int(confirm.id),
                flow_type=cls.VIRTUAL_PURCHASE_INBOUND,
                quantity=quantity,
                unit_price=confirm.purchase_in_price,
                amount=confirm.purchase_in_amount,
                source_flow_id=None,
                operator_id=operator_id,
                operator_name=operator_name,
            )
        if outbound_flow is None:
            outbound_flow = await cls.create_virtual_flow(
                db,
                plan=plan,
                receipt_id=int(receipt.id),
                company_confirm_id=int(confirm.id),
                flow_type=cls.VIRTUAL_OUTSOURCE_OUTBOUND,
                quantity=quantity,
                unit_price=confirm.outsource_out_price,
                amount=confirm.outsource_out_amount,
                source_flow_id=inbound_flow.id,
                operator_id=operator_id,
                operator_name=operator_name,
            )
        return inbound_flow, outbound_flow

    @classmethod
    async def create_virtual_flow(
        cls,
        db: AsyncSession,
        *,
        plan,
        receipt_id: int,
        company_confirm_id: int,
        flow_type: str,
        quantity: Decimal,
        unit_price: Decimal,
        amount: Decimal,
        source_flow_id: int | None,
        operator_id: int | None,
        operator_name: str | None,
    ):
        flow = PurchaseVirtualStockFlow(
            flow_no=await cls._generate_no(db, PurchaseVirtualStockFlow, 'flow_no', 'VSF'),
            flow_type=flow_type,
            delivery_plan_id=plan.id,
            receipt_id=receipt_id,
            company_confirm_id=company_confirm_id,
            purchase_order_id=plan.purchase_order_id,
            purchase_order_detail_id=plan.purchase_order_detail_id,
            supplier_id=plan.supplier_id,
            supplier_name=plan.supplier_name,
            processor_id=plan.receiver_partner_id,
            processor_name=plan.receiver_partner_name,
            material_id=plan.material_id,
            material_no=plan.material_no,
            material_name=plan.material_name,
            specification=plan.specification,
            unit=plan.unit,
            quantity=quantity,
            unit_price=unit_price,
            amount=amount,
            source_flow_id=source_flow_id,
            status='created',
            created_by=operator_id,
            created_by_name=operator_name,
            created_at=datetime.now(),
        )
        return await PurchaseVirtualStockFlowDao.add(db, flow)
