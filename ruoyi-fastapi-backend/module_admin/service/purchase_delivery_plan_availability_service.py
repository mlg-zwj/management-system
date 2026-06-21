from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseDeliveryPlan
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)


class PurchaseDeliveryPlanAvailabilityService:
    """供应商可发货计划只读查询。"""

    PENDING_SHIP = 'pending_ship'
    COMPANY_WAREHOUSE = 'company_warehouse'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _same_text(cls, left: str | None, right: str | None) -> bool:
        return cls._clean_text(left).upper() == cls._clean_text(right).upper()

    @staticmethod
    def _to_decimal(value: Decimal | int | float | str | None) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

    @classmethod
    async def get_outsource_receive_site_match_map(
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
    async def get_default_factory_receive_site(cls, db: AsyncSession):
        receive_site_list = await ReceiveSiteDao.list_by_type_status(db, site_type='factory', status='active')
        for site in receive_site_list:
            if cls._same_text(getattr(site, 'site_code', None), 'FACTORY-DEFAULT'):
                return site
        return receive_site_list[0] if receive_site_list else None

    @classmethod
    async def get_supplier_delivered_quantity_map(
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
        delivered_quantity_map = await cls.get_supplier_delivered_quantity_map(
            db,
            {
                int(row.get('order_detail_id'))
                for row in company_order_rows
                if row.get('order_detail_id') is not None
            },
        )
        factory_site = await cls.get_default_factory_receive_site(db)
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
        direct_receive_site_map = await cls.get_outsource_receive_site_match_map(db, direct_delivery_rows)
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
