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
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_delivery_plan_do import (
    OutsourceDeliveryCompanyConfirm,
    OutsourceDeliveryReceipt,
    PurchaseDeliveryPlan,
    PurchaseVirtualStockFlow,
)
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.purchase_delivery_plan_vo import (
    OutsourceDeliveryCompanyConfirmModel,
    OutsourceDeliveryReceiptModel,
    PurchaseDeliveryPlanSplitModel,
)
from common.vo import PageModel
from utils.common_util import CamelCaseUtil


class PurchaseDeliveryPlanService:
    """Service for purchase delivery execution split."""

    PENDING_SHIP = 'pending_ship'
    SUPPLIER_SHIPPED = 'supplier_shipped'
    COMPANY_RECEIVED = 'company_received'
    PROCESSOR_RECEIVED = 'processor_received'
    COMPANY_PENDING_CONFIRM = 'company_pending_confirm'
    COMPANY_CONFIRMED = 'company_confirmed'
    VIRTUAL_INBOUND_CREATED = 'virtual_inbound_created'
    VIRTUAL_OUTBOUND_CREATED = 'virtual_outbound_created'
    CLOSED = 'closed'
    CANCELLED = 'cancelled'

    COMPANY_WAREHOUSE = 'company_warehouse'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'

    VIRTUAL_PURCHASE_INBOUND = 'virtual_purchase_inbound'
    VIRTUAL_OUTSOURCE_OUTBOUND = 'virtual_outsource_outbound'

    _fallback_plan_sequence = 0
    _fallback_no_sequences: dict[str, int] = {}

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _same_text(cls, left: str | None, right: str | None) -> bool:
        return cls._clean_text(left).upper() == cls._clean_text(right).upper()

    @classmethod
    async def _get_outsource_receive_site_match_map(
        cls,
        db: AsyncSession,
        direct_delivery_rows: list[PurchaseDirectDelivery],
    ) -> dict[int, dict[str, str | int | None]]:
        if not direct_delivery_rows:
            return {}
        receive_site_list = await ReceiveSiteDao.list_by_type_status(db, site_type='outsource', status='active')
        if not receive_site_list:
            return {}

        match_map: dict[int, dict[str, str | int | None]] = {}
        for row in direct_delivery_rows:
            receiver_name = row.external_receiver_name or row.outsource_processor_name
            receiver_address = row.external_receiver_address
            for site in receive_site_list:
                site_id = site.get('id') if isinstance(site, dict) else getattr(site, 'id', None)
                site_name = site.get('site_name') if isinstance(site, dict) else getattr(site, 'site_name', None)
                site_type = site.get('site_type') if isinstance(site, dict) else getattr(site, 'site_type', None)
                site_address = site.get('address') if isinstance(site, dict) else getattr(site, 'address', None)
                if cls._same_text(receiver_address, site_address) or cls._same_text(receiver_name, site_name):
                    match_map[int(row.id)] = {
                        'receiveSiteId': int(site_id) if site_id is not None else None,
                        'receiveSiteName': site_name,
                        'receiveSiteType': site_type,
                        'addressSnapshot': site_address or receiver_address,
                    }
                    break
        return match_map

    @classmethod
    async def _get_default_factory_receive_site(cls, db: AsyncSession):
        receive_site_list = await ReceiveSiteDao.list_by_type_status(db, site_type='factory', status='active')
        for site in receive_site_list:
            if cls._same_text(getattr(site, 'site_code', None), 'FACTORY-DEFAULT'):
                return site
        return receive_site_list[0] if receive_site_list else None

    @classmethod
    async def _get_supplier_delivered_quantity_map(
        cls,
        db: AsyncSession,
        order_detail_ids: set[int],
    ) -> dict[int, Decimal]:
        normalized_ids = sorted({int(item) for item in order_detail_ids if item is not None})
        if not normalized_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(
                        func.sum(
                            PurchaseSupplierDeliveryDetail.delivery_qty
                            - func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)
                        ),
                        0,
                    ).label('delivered_quantity'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(normalized_ids),
                    PurchaseSupplierDelivery.status != 'cancelled',
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
                .group_by(PurchaseSupplierDeliveryDetail.purchase_order_detail_id)
            )
        ).mappings().all()
        return {
            int(row.get('order_detail_id')): cls._to_decimal(row.get('delivered_quantity'))
            for row in rows
            if row.get('order_detail_id') is not None
        }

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
    async def _generate_plan_no(cls, db: AsyncSession) -> str:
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
    async def split_order_detail_services(
        cls,
        db: AsyncSession,
        payload: PurchaseDeliveryPlanSplitModel,
        operator_id: int | None,
    ) -> None:
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db, int(payload.purchase_order_detail_id)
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
                plan_no=await cls._generate_plan_no(db),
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

    @classmethod
    async def get_plan_list_services(cls, db: AsyncSession, query_object, is_page: bool = False):
        result = await PurchaseDeliveryPlanDao.get_list(db, query_object, is_page)
        rows = result.rows if isinstance(result, PageModel) else result
        enriched_rows = await cls._enrich_plan_rows(db, rows)
        if isinstance(result, PageModel):
            result.rows = enriched_rows
            return result
        return enriched_rows

    @classmethod
    async def _enrich_plan_rows(cls, db: AsyncSession, rows: list) -> list[dict]:
        plan_ids = [int(row.id) for row in rows if getattr(row, 'id', None) is not None]
        receipt_map = await OutsourceDeliveryReceiptDao.get_latest_by_plan_ids(db, plan_ids)
        confirm_map = await OutsourceDeliveryCompanyConfirmDao.get_latest_by_plan_ids(db, plan_ids)
        flow_ids: list[int] = []
        for confirm in confirm_map.values():
            if confirm.virtual_inbound_flow_id is not None:
                flow_ids.append(int(confirm.virtual_inbound_flow_id))
            if confirm.virtual_outbound_flow_id is not None:
                flow_ids.append(int(confirm.virtual_outbound_flow_id))
        flow_map = await PurchaseVirtualStockFlowDao.get_by_ids(db, flow_ids)

        enriched_rows: list[dict] = []
        for row in rows:
            item = CamelCaseUtil.transform_result(row)
            plan_id = int(row.id)
            receipt = receipt_map.get(plan_id)
            confirm = confirm_map.get(plan_id)
            inbound_flow = (
                flow_map.get(int(confirm.virtual_inbound_flow_id))
                if confirm and confirm.virtual_inbound_flow_id is not None
                else None
            )
            outbound_flow = (
                flow_map.get(int(confirm.virtual_outbound_flow_id))
                if confirm and confirm.virtual_outbound_flow_id is not None
                else None
            )
            item.update(
                {
                    'receiptId': getattr(receipt, 'id', None),
                    'receiptNo': getattr(receipt, 'receipt_no', None),
                    'receiptStatus': getattr(receipt, 'receipt_status', None),
                    'receiptReceivedQuantity': getattr(receipt, 'received_quantity', None),
                    'receiptQualifiedQuantity': getattr(receipt, 'qualified_quantity', None),
                    'receiptTime': getattr(receipt, 'received_time', None),
                    'companyConfirmId': getattr(confirm, 'id', None),
                    'companyConfirmNo': getattr(confirm, 'confirm_no', None),
                    'purchaseInPrice': getattr(confirm, 'purchase_in_price', None),
                    'outsourceOutPrice': getattr(confirm, 'outsource_out_price', None),
                    'priceDiffAmount': getattr(confirm, 'price_diff_amount', None),
                    'virtualInboundFlowId': getattr(inbound_flow, 'id', None),
                    'virtualInboundFlowNo': getattr(inbound_flow, 'flow_no', None),
                    'virtualOutboundFlowId': getattr(outbound_flow, 'id', None),
                    'virtualOutboundFlowNo': getattr(outbound_flow, 'flow_no', None),
                }
            )
            enriched_rows.append(item)
        return enriched_rows

    @classmethod
    async def get_supplier_available_plan_list_services(cls, db: AsyncSession, partner_id: int, query) -> list[dict]:
        result = await db.execute(
            select(PurchaseDeliveryPlan).where(
                PurchaseDeliveryPlan.supplier_id == partner_id,
                PurchaseDeliveryPlan.status == cls.PENDING_SHIP,
                PurchaseDeliveryPlan.is_deleted != 1,
            )
        )
        rows = result.scalars().all()
        available_rows = [
            {
                'id': row.id,
                'planNo': row.plan_no,
                'purchaseOrderId': row.purchase_order_id,
                'purchaseOrderNo': row.purchase_order_no,
                'purchaseOrderDetailId': row.purchase_order_detail_id,
                'materialNo': row.material_no,
                'materialName': row.material_name,
                'plannedQuantity': float(row.planned_quantity or 0),
                'receiveMode': row.receive_mode,
                'receiveSiteName': row.receive_site_name,
                'receiverPartnerName': row.receiver_partner_name,
                'addressSnapshot': row.address_snapshot,
                'status': row.status,
            }
            for row in rows
        ]
        planned_detail_ids = {
            int(row.purchase_order_detail_id)
            for row in rows
            if row.purchase_order_detail_id is not None
        }

        company_order_rows = (
            await db.execute(
                select(
                    PurchaseOrder.id.label('order_id'),
                    PurchaseOrder.order_no.label('order_no'),
                    PurchaseOrder.receive_party_name.label('receive_party_name'),
                    PurchaseOrder.contact_person.label('contact_person'),
                    PurchaseOrder.contact_phone.label('contact_phone'),
                    PurchaseOrderDetail.id.label('order_detail_id'),
                    PurchaseOrderDetail.material_id.label('material_id'),
                    PurchaseOrderDetail.material_no.label('material_no'),
                    PurchaseOrderDetail.material_name.label('material_name'),
                    PurchaseOrderDetail.specification.label('specification'),
                    PurchaseOrderDetail.unit.label('unit'),
                    PurchaseOrderDetail.mold_id.label('mold_id'),
                    PurchaseOrderDetail.mold_no.label('mold_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                    PurchaseOrderDetail.part_name.label('part_name'),
                    PurchaseOrderDetail.quantity.label('quantity'),
                )
                .select_from(PurchaseOrderDetail)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                .where(
                    PurchaseOrder.partner_id == partner_id,
                    PurchaseOrder.receive_mode == cls.COMPANY_WAREHOUSE,
                    PurchaseOrder.supplier_confirm_status == 1,
                    PurchaseOrder.status.in_([1, 2, 3]),
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrderDetail.id.not_in(planned_detail_ids) if planned_detail_ids else True,
                )
            )
        ).mappings().all()
        delivered_quantity_map = await cls._get_supplier_delivered_quantity_map(
            db,
            {
                int(row.get('order_detail_id'))
                for row in company_order_rows
                if row.get('order_detail_id') is not None
            },
        )
        factory_site = await cls._get_default_factory_receive_site(db)
        factory_site_id = getattr(factory_site, 'id', None) if factory_site else None
        factory_site_name = getattr(factory_site, 'site_name', None) if factory_site else None
        factory_site_type = getattr(factory_site, 'site_type', None) if factory_site else 'factory'
        factory_address = getattr(factory_site, 'address', None) if factory_site else None
        factory_contact = getattr(factory_site, 'contact_name', None) if factory_site else None
        factory_phone = getattr(factory_site, 'contact_phone', None) if factory_site else None
        for row in company_order_rows:
            order_detail_id = int(row.get('order_detail_id') or 0)
            if order_detail_id <= 0:
                continue
            remaining_quantity = cls._to_decimal(row.get('quantity')) - delivered_quantity_map.get(order_detail_id, Decimal('0'))
            if remaining_quantity <= 0:
                continue
            receive_site_name = factory_site_name or row.get('receive_party_name') or '本公司'
            available_rows.append(
                {
                    'id': -100000000 - order_detail_id,
                    'planNo': f"AUTO-COMPANY-{order_detail_id}",
                    'purchaseOrderId': row.get('order_id'),
                    'purchaseOrderNo': row.get('order_no'),
                    'purchaseOrderDetailId': order_detail_id,
                    'materialNo': row.get('material_no'),
                    'materialName': row.get('material_name'),
                    'plannedQuantity': float(remaining_quantity),
                    'receiveMode': cls.COMPANY_WAREHOUSE,
                    'receiveSiteId': factory_site_id,
                    'receiveSiteName': receive_site_name,
                    'receiveSiteType': factory_site_type or 'factory',
                    'receiverPartnerName': row.get('receive_party_name') or receive_site_name,
                    'addressSnapshot': factory_address or '',
                    'contactSnapshot': factory_contact or row.get('contact_person'),
                    'phoneSnapshot': factory_phone or row.get('contact_phone'),
                    'status': cls.PENDING_SHIP,
                }
            )
        existing_direct_keys = {
            (
                int(row.purchase_order_detail_id or 0),
                str(row.receive_mode or ''),
                str(row.receiver_partner_name or ''),
                str(row.address_snapshot or ''),
            )
            for row in rows
            if int(row.purchase_order_detail_id or 0) > 0 and str(row.receive_mode or '') == cls.DIRECT_TO_OUTSOURCE
        }

        direct_delivery_rows = (
            await db.execute(
                select(PurchaseDirectDelivery)
                .select_from(PurchaseDirectDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseDirectDelivery.purchase_order_id)
                .where(
                    PurchaseDirectDelivery.material_supplier_id == partner_id,
                    PurchaseDirectDelivery.status == 'shipping',
                    PurchaseDirectDelivery.supplier_delivery_time.is_(None),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseOrder.receive_mode == cls.DIRECT_TO_OUTSOURCE,
                    func.coalesce(PurchaseOrder.is_deleted, 0) != 1,
                )
            )
        ).scalars().all()
        direct_receive_site_map = await cls._get_outsource_receive_site_match_map(db, direct_delivery_rows)
        for row in direct_delivery_rows:
            dedupe_key = (
                int(row.purchase_order_detail_id or 0),
                cls.DIRECT_TO_OUTSOURCE,
                str(row.external_receiver_name or row.outsource_processor_name or ''),
                str(row.external_receiver_address or ''),
            )
            if dedupe_key in existing_direct_keys:
                continue
            matched_site = direct_receive_site_map.get(int(row.id), {})
            available_rows.append(
                {
                    'id': -int(row.id),
                    'planNo': row.external_order_no or row.delivery_no,
                    'purchaseOrderId': row.purchase_order_id,
                    'purchaseOrderNo': row.purchase_order_no,
                    'purchaseOrderDetailId': row.purchase_order_detail_id,
                    'materialNo': row.material_no,
                    'materialName': row.material_name,
                    'plannedQuantity': float(row.delivery_qty or 0),
                    'receiveMode': cls.DIRECT_TO_OUTSOURCE,
                    'receiveSiteId': getattr(row, 'receive_site_id', None) or matched_site.get('receiveSiteId'),
                    'receiveSiteName': getattr(row, 'receive_site_name', None) or matched_site.get('receiveSiteName'),
                    'receiveSiteType': getattr(row, 'receive_site_type', None) or matched_site.get('receiveSiteType') or 'outsource',
                    'receiverPartnerName': row.external_receiver_name or row.outsource_processor_name,
                    'addressSnapshot': matched_site.get('addressSnapshot') or row.external_receiver_address,
                    'status': cls.PENDING_SHIP,
                }
            )
        return available_rows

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
            await cls._ensure_confirm_virtual_flows(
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

        inbound_flow, outbound_flow = await cls._ensure_confirm_virtual_flows(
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
    async def _ensure_confirm_virtual_flows(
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
            inbound_flow = await cls._create_virtual_flow(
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
            outbound_flow = await cls._create_virtual_flow(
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
    async def _create_virtual_flow(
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
