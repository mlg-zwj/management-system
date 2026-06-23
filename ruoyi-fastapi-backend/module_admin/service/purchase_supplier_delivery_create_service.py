from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
)
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryModel,
)


class PurchaseSupplierDeliveryCreateService:
    """供应商创建发货单的写入主链路。"""

    @staticmethod
    def _delivery_service(delivery_service=None):
        if delivery_service is not None:
            return delivery_service
        from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

        return PurchaseSupplierDeliveryService

    @staticmethod
    def _facade_module_attr(delivery_service, name: str, fallback):
        if delivery_service is None:
            return fallback
        module_name = getattr(delivery_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def generate_delivery_no(
        cls,
        db: AsyncSession,
        *,
        delivery_service=None,
    ) -> str:
        service = cls._delivery_service(delivery_service)
        delivery_model = cls._facade_module_attr(service, 'PurchaseSupplierDelivery', PurchaseSupplierDelivery)
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PSD{today}'
        max_no = await db.scalar(
            select(func.max(delivery_model.delivery_no)).where(delivery_model.delivery_no.like(f'{prefix}%'))
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def get_direct_delivery_by_id(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        *,
        delivery_service=None,
    ) -> PurchaseDirectDelivery | None:
        service = cls._delivery_service(delivery_service)
        direct_delivery_model = cls._facade_module_attr(service, 'PurchaseDirectDelivery', PurchaseDirectDelivery)
        return (
            await db.execute(
                select(direct_delivery_model).where(
                    direct_delivery_model.id == direct_delivery_id,
                    func.coalesce(direct_delivery_model.is_deleted, 0) != 1,
                    direct_delivery_model.status != service.CANCELLED,
                )
            )
        ).scalars().first()

    @classmethod
    async def validate_direct_delivery_detail(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        partner_id: int,
        direct_delivery_cache: dict[int, PurchaseDirectDelivery],
        *,
        delivery_service=None,
    ) -> PurchaseDirectDelivery:
        service = cls._delivery_service(delivery_service)
        direct_delivery_model = cls._facade_module_attr(service, 'PurchaseDirectDelivery', PurchaseDirectDelivery)
        order_detail_dao = cls._facade_module_attr(service, 'PurchaseOrderDetailDao', PurchaseOrderDetailDao)

        source_direct_delivery_id = int(detail.source_direct_delivery_id or 0)
        if source_direct_delivery_id <= 0:
            raise ValueError('委外直发明细必须绑定来源直送单')
        direct_delivery = direct_delivery_cache.get(source_direct_delivery_id)
        if direct_delivery is None:
            direct_delivery = await service._get_direct_delivery_by_id(db, source_direct_delivery_id)
            if direct_delivery is None:
                raise ValueError('来源委外直送单不存在、已删除或已取消')
            direct_delivery_cache[source_direct_delivery_id] = direct_delivery
        if int(direct_delivery.material_supplier_id or 0) != int(partner_id):
            raise ValueError('来源委外直送单供应商与当前账号不一致')
        if int(direct_delivery.purchase_order_detail_id or 0) != int(detail.purchase_order_detail_id or 0):
            raise ValueError('发货明细与来源委外直送单的采购明细不一致')
        if delivery.receive_site_id is not None and direct_delivery.receive_site_id is not None:
            if int(delivery.receive_site_id) != int(direct_delivery.receive_site_id):
                raise ValueError('委外直发明细收货点与发货单收货点不一致')

        shipped_qty_map = await service._get_direct_supplier_delivery_qty_map(db, [source_direct_delivery_id])
        available_qty = round(float(direct_delivery.delivery_qty or 0) - shipped_qty_map.get(source_direct_delivery_id, 0.0), 3)
        delivery_qty = round(float(detail.delivery_qty or 0), 3)
        if delivery_qty <= 0:
            raise ValueError('发货数量必须大于0')

        # 额外校验：采购明细整体剩余，防止撤单改发本厂后重新下单导致重复发货。
        purchase_order_detail_id = int(direct_delivery.purchase_order_detail_id or 0)
        if purchase_order_detail_id > 0:
            supplier_delivered_qty = await service._get_delivered_quantity(db, purchase_order_detail_id)
            other_direct_occupied_qty = float(
                await db.scalar(
                    select(func.coalesce(func.sum(direct_delivery_model.delivery_qty), 0))
                    .select_from(direct_delivery_model)
                    .where(
                        direct_delivery_model.purchase_order_detail_id == purchase_order_detail_id,
                        direct_delivery_model.status != service.CANCELLED,
                        direct_delivery_model.id != source_direct_delivery_id,
                        func.coalesce(direct_delivery_model.is_deleted, 0) != 1,
                    )
                ) or 0
            )
            order_detail_obj = await order_detail_dao.get_purchase_order_detail_by_id(db, purchase_order_detail_id)
            order_detail_qty = float(getattr(order_detail_obj, 'quantity', 0) or 0) if order_detail_obj else 0
            overall_remaining = max(order_detail_qty - supplier_delivered_qty - other_direct_occupied_qty, 0)
            effective_available = min(available_qty, overall_remaining)
        else:
            effective_available = available_qty

        if delivery_qty > effective_available:
            material_name = direct_delivery.material_name or direct_delivery.material_no or source_direct_delivery_id
            raise ValueError(f'物料[{material_name}]本次委外发货数量不能超过剩余可发数量 {effective_available:g}')

        if delivery.receive_site_id is None and direct_delivery.receive_site_id is not None:
            delivery.receive_site_id = int(direct_delivery.receive_site_id)
        delivery.receive_site_name = delivery.receive_site_name or direct_delivery.receive_site_name
        delivery.receive_site_type = delivery.receive_site_type or direct_delivery.receive_site_type or 'outsource'
        delivery.receiver_partner_id = delivery.receiver_partner_id or direct_delivery.outsource_processor_id
        delivery.receiver_partner_name = (
            delivery.receiver_partner_name
            or direct_delivery.external_receiver_name
            or direct_delivery.outsource_processor_name
        )
        delivery.receiver_address = delivery.receiver_address or direct_delivery.external_receiver_address

        detail.receive_mode = service.DIRECT_TO_OUTSOURCE
        detail.receive_site_id = delivery.receive_site_id
        detail.purchase_order_id = int(direct_delivery.purchase_order_id)
        detail.purchase_order_no = direct_delivery.purchase_order_no
        detail.material_id = direct_delivery.material_id
        detail.material_no = direct_delivery.material_no
        detail.material_name = direct_delivery.material_name
        detail.specification = direct_delivery.specification
        detail.unit = direct_delivery.unit
        detail.mold_no = direct_delivery.mold_no
        detail.part_no = None
        detail.received_qty = 0
        return direct_delivery

    @classmethod
    async def fill_delivery_detail_snapshot(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        purchase_order: dict,
        *,
        delivery_service=None,
    ) -> PurchaseOrderDetail:
        service = cls._delivery_service(delivery_service)
        direct_delivery_model = cls._facade_module_attr(service, 'PurchaseDirectDelivery', PurchaseDirectDelivery)
        order_detail_dao = cls._facade_module_attr(service, 'PurchaseOrderDetailDao', PurchaseOrderDetailDao)

        if detail.purchase_order_detail_id is None:
            raise ValueError('发货明细必须选择采购订单明细')
        order_detail = await order_detail_dao.get_purchase_order_detail_by_id(db, int(detail.purchase_order_detail_id))
        if not order_detail:
            raise ValueError('采购订单明细不存在')
        if int(order_detail.order_id or 0) != int(purchase_order.get('id') or 0):
            raise ValueError('发货明细不属于当前采购订单')

        delivery_qty = float(detail.delivery_qty or 0)
        if delivery_qty <= 0:
            raise ValueError('发货数量必须大于0')
        delivered_qty = await service._get_delivered_quantity(db, int(order_detail.id))
        direct_occupied_qty = float(
            await db.scalar(
                select(func.coalesce(func.sum(direct_delivery_model.delivery_qty), 0))
                .select_from(direct_delivery_model)
                .where(
                    direct_delivery_model.purchase_order_detail_id == int(order_detail.id),
                    direct_delivery_model.status != service.CANCELLED,
                    func.coalesce(direct_delivery_model.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        order_qty = float(order_detail.quantity or 0)
        available_qty = max(order_qty - delivered_qty - direct_occupied_qty, 0)
        if delivery_qty > available_qty:
            material_name = order_detail.material_name or order_detail.material_no or order_detail.id
            raise ValueError(f'物料[{material_name}]本次发货数量不能超过剩余可发数量 {available_qty:g}')

        if detail.source_direct_delivery_id is not None:
            raise ValueError('本厂收货明细不能绑定委外直送来源')
        detail.receive_mode = service.COMPANY_WAREHOUSE
        detail.receive_site_id = delivery.receive_site_id
        detail.purchase_order_id = int(order_detail.order_id)
        detail.purchase_order_no = purchase_order.get('order_no') or order_detail.order_no
        detail.material_id = order_detail.material_id
        detail.material_no = order_detail.material_no
        detail.material_name = order_detail.material_name
        detail.specification = order_detail.specification
        detail.unit = order_detail.unit
        detail.mold_no = order_detail.mold_no
        if order_detail.part_id is not None:
            part_no_map = await service._get_part_no_map(db, {int(order_detail.part_id)})
            detail.part_no = part_no_map.get(int(order_detail.part_id))
        detail.received_qty = 0
        return order_detail

    @classmethod
    async def add_delivery_services(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        partner_id: int,
        user_id: int | None,
        *,
        delivery_service=None,
    ) -> PurchaseSupplierDelivery:
        service = cls._delivery_service(delivery_service)
        delivery_dao = cls._facade_module_attr(service, 'PurchaseSupplierDeliveryDao', PurchaseSupplierDeliveryDao)
        delivery_detail_dao = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryDetailDao',
            PurchaseSupplierDeliveryDetailDao,
        )
        order_detail_dao = cls._facade_module_attr(service, 'PurchaseOrderDetailDao', PurchaseOrderDetailDao)
        direct_delivery_model = cls._facade_module_attr(service, 'PurchaseDirectDelivery', PurchaseDirectDelivery)

        detail_list = delivery.detail_list or []
        if not detail_list:
            raise ValueError('发货单至少需要一条明细')

        if not service._clean_text(delivery.receive_mode):
            raise ValueError('新增发货单必须选择收货方式和送货去向')
        delivery.receive_mode = service._normalize_receive_mode(delivery.receive_mode)
        if delivery.receive_mode not in {service.COMPANY_WAREHOUSE, service.DIRECT_TO_OUTSOURCE}:
            raise ValueError('收货方式仅支持本厂收货或委外直发')
        if delivery.receive_mode == service.COMPANY_WAREHOUSE:
            factory_destination = await service._get_default_factory_destination(db)
            delivery.receive_site_id = delivery.receive_site_id or factory_destination.get('receive_site_id')
            delivery.receive_site_name = delivery.receive_site_name or factory_destination.get('receive_site_name')
            delivery.receive_site_type = delivery.receive_site_type or factory_destination.get('receive_site_type')
            delivery.receiver_partner_id = delivery.receiver_partner_id or factory_destination.get('receiver_partner_id')
            delivery.receiver_partner_name = delivery.receiver_partner_name or factory_destination.get('receiver_partner_name')
            delivery.receiver_address = delivery.receiver_address or factory_destination.get('receiver_address')

        seen_detail_keys: set[tuple[int, int | None]] = set()
        destination_keys: set[str] = set()
        source_direct_delivery_ids: set[int] = set()
        direct_delivery_cache: dict[int, PurchaseDirectDelivery] = {}
        order_cache: dict[int, dict] = {}
        order_ids_in_delivery: list[int] = []
        order_nos_in_delivery: list[str | None] = []

        delivery.partner_id = partner_id
        delivery.delivery_no = delivery.delivery_no or await service.generate_delivery_no(db)
        delivery.delivery_time = delivery.delivery_time or datetime.now()
        delivery.status = service.SHIPPING
        delivery.received_qty = 0
        delivery.is_deleted = 0
        delivery.created_by = user_id

        total_qty = 0.0
        for detail in detail_list:
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            if order_detail_id <= 0:
                raise ValueError('发货明细必须选择采购订单明细')
            detail_receive_mode = service._normalize_receive_mode(detail.receive_mode or delivery.receive_mode)
            if detail_receive_mode != delivery.receive_mode:
                raise ValueError('发货明细收货方式必须与发货单一致')
            source_direct_delivery_id = int(detail.source_direct_delivery_id or 0) or None
            if delivery.receive_mode == service.COMPANY_WAREHOUSE and source_direct_delivery_id is not None:
                raise ValueError('本厂收货明细不能绑定委外直送来源')
            if delivery.receive_mode == service.DIRECT_TO_OUTSOURCE and source_direct_delivery_id is None:
                raise ValueError('委外直发明细必须绑定来源直送单')
            detail_key = (order_detail_id, source_direct_delivery_id if delivery.receive_mode == service.DIRECT_TO_OUTSOURCE else None)
            if detail_key in seen_detail_keys:
                raise ValueError('同一采购订单明细不能在同一张发货单内重复发货')
            seen_detail_keys.add(detail_key)

            order_detail = await order_detail_dao.get_purchase_order_detail_by_id(db, order_detail_id)
            if not order_detail or order_detail.order_id is None:
                raise ValueError('采购订单明细不存在')
            order_id = int(order_detail.order_id)
            purchase_order = order_cache.get(order_id)
            if purchase_order is None:
                purchase_order = await service._get_order_for_partner(db, order_id, partner_id)
                if int(purchase_order.get('status') or 0) == 4:
                    raise ValueError('采购订单已取消，不能发货')
                if int(purchase_order.get('status') or 0) not in (1, 2, 3):
                    raise ValueError('只有待到货或部分到货的采购订单才能发货')
                if int(purchase_order.get('supplier_confirm_status') or 0) != 1:
                    raise ValueError('供应商未确认接单，不能发货')
                order_cache[order_id] = purchase_order
            if delivery.receive_mode == service.DIRECT_TO_OUTSOURCE:
                direct_delivery = await service._validate_direct_delivery_detail(
                    db,
                    delivery,
                    detail,
                    partner_id,
                    direct_delivery_cache,
                )
                destination_key = service._destination_key(
                    service.DIRECT_TO_OUTSOURCE,
                    direct_delivery.receive_site_id,
                    direct_delivery.outsource_processor_id,
                    direct_delivery.external_receiver_name or direct_delivery.outsource_processor_name,
                    direct_delivery.external_receiver_address,
                )
                source_direct_delivery_ids.add(int(direct_delivery.id))
            else:
                purchase_order_receive_mode = purchase_order.get('receive_mode', purchase_order.get('receiveMode'))
                if service._normalize_receive_mode(purchase_order_receive_mode) == service.DIRECT_TO_OUTSOURCE:
                    raise ValueError('采购订单为委外直送，不能按本厂收货发货')
                await service._fill_delivery_detail_snapshot(db, delivery, detail, purchase_order)
                destination_key = service._destination_key(
                    service.COMPANY_WAREHOUSE,
                    delivery.receive_site_id,
                    delivery.receiver_partner_id,
                    delivery.receiver_partner_name,
                    delivery.receiver_address,
                )
            destination_keys.add(destination_key)
            if len(destination_keys) > 1:
                raise ValueError('同一张发货单只能包含同一个送货去向')
            total_qty += float(detail.delivery_qty or 0)
            order_ids_in_delivery.append(order_id)
            order_nos_in_delivery.append(purchase_order.get('order_no'))

        if delivery.receive_mode == service.DIRECT_TO_OUTSOURCE:
            if not delivery.receive_site_name and not delivery.receiver_partner_name and not delivery.receiver_address:
                raise ValueError('委外直发必须有收货点或收货方快照')
            delivery.source_direct_delivery_id = next(iter(source_direct_delivery_ids)) if len(source_direct_delivery_ids) == 1 else None

        primary_order_id = order_ids_in_delivery[0] if order_ids_in_delivery else None
        primary_order = order_cache.get(primary_order_id) if primary_order_id is not None else None
        delivery.purchase_order_id = primary_order_id
        delivery.purchase_order_no = service._build_delivery_order_summary(order_nos_in_delivery)
        delivery.partner_name = primary_order.get('partner_name') if primary_order else delivery.partner_name
        # 采购订单 expected_date 在业务上就是本次订单交期；供应商发货未填写预计到货时沿用交期。
        if delivery.expected_arrival_time is None and primary_order:
            delivery.expected_arrival_time = primary_order.get('expected_date') or primary_order.get('expectedDate')
        delivery.delivery_qty = round(total_qty, 3)

        db_delivery = await delivery_dao.add(db, delivery)
        await service.ensure_delivery_qr_code(db, db_delivery)
        delivery.id = int(db_delivery.id)
        for detail in detail_list:
            detail.delivery_id = int(db_delivery.id)
            detail.delivery_no = db_delivery.delivery_no
            await delivery_detail_dao.add(db, detail)
        if source_direct_delivery_ids:
            await db.execute(
                update(direct_delivery_model)
                .where(direct_delivery_model.id.in_(sorted(source_direct_delivery_ids)))
                .values(
                    supplier_delivery_time=delivery.delivery_time,
                    logistics_no=delivery.logistics_no,
                    updated_at=datetime.now(),
                    updated_by=user_id,
                )
            )
            # 同步 EntrustMaterialShipment 状态：pending -> shipped
            external_order_nos = set()
            for dd in direct_delivery_cache.values():
                ext_no = getattr(dd, 'external_order_no', None)
                if ext_no:
                    external_order_nos.add(ext_no)
            if external_order_nos:
                from module_entrust.entity.do.entrust_do import EntrustMaterialShipment, EntrustOutsourceOrder

                order_ids_result = await db.execute(
                    select(EntrustOutsourceOrder.id).where(
                        EntrustOutsourceOrder.order_no.in_(external_order_nos)
                    )
                )
                entrust_order_ids = [row[0] for row in order_ids_result.all()]
                if entrust_order_ids:
                    await db.execute(
                        update(EntrustMaterialShipment)
                        .where(
                            EntrustMaterialShipment.order_id.in_(entrust_order_ids),
                            EntrustMaterialShipment.source_type == 'purchase_direct',
                            EntrustMaterialShipment.delivery_status == 'pending',
                        )
                        .values(delivery_status='shipped')
                    )
        setattr(db_delivery, 'detail_list', detail_list)
        await service._create_warehouse_delivery_notice(db, db_delivery)
        await db.commit()
        return db_delivery
