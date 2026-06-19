from __future__ import annotations

import sys

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.notification_recipient_service import NotificationRecipientService


class PurchaseSupplierDeliveryNoticeService:
    """供应商发货后的到货确认提醒。"""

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
    async def create_warehouse_delivery_notice(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
        *,
        delivery_service=None,
    ) -> None:
        service = cls._delivery_service(delivery_service)
        message_center_service = cls._facade_module_attr(service, 'MessageCenterService', MessageCenterService)
        recipient_ids = await service._resolve_delivery_notice_recipient_ids(db, delivery)
        if not recipient_ids:
            return
        delivery_qty = round(float(getattr(delivery, 'delivery_qty', 0) or 0), 3)
        order_no = getattr(delivery, 'purchase_order_no', None) or '-'
        delivery_no = getattr(delivery, 'delivery_no', None) or '-'
        partner_name = getattr(delivery, 'partner_name', None) or '供应商'
        expected_arrival_time = getattr(delivery, 'expected_arrival_time', None)
        expected_text = expected_arrival_time.strftime('%Y-%m-%d') if expected_arrival_time else '未填写'
        title = f'供应商发货-{delivery_no}'
        content = (
            f'{partner_name} 已提交采购订单 {order_no} 的发货单 {delivery_no}，'
            f'本次发货数量 {delivery_qty:g}，预计到货 {expected_text}。请仓库确认实际到货数量。'
        )
        await message_center_service.create_targeted_business_notice(
            db,
            title=title,
            content=content,
            module_name='供应商发货',
            business_type='purchase_supplier_delivery',
            business_id=int(delivery.id),
            business_no=delivery_no,
            operator_name=partner_name,
            operation_type='supplier_ship',
            operation_type_label='供应商发货',
            operation_status='shipping',
            operation_status_label='待到货确认',
            recipient_user_ids=recipient_ids,
            message_type='business',
            action_label='确认到货',
            route_path='/purchase/arrival-confirm/index',
            route_query={
                'deliveryId': str(getattr(delivery, 'id', '') or ''),
                'deliveryNo': delivery_no,
                'autoOpen': '1',
                'from': 'message',
            },
        )

    @classmethod
    async def resolve_delivery_notice_recipient_ids(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
        *,
        delivery_service=None,
    ) -> list[int]:
        service = cls._delivery_service(delivery_service)
        purchase_order_dao = cls._facade_module_attr(service, 'PurchaseOrderDao', PurchaseOrderDao)
        notification_recipient_service = cls._facade_module_attr(
            service,
            'NotificationRecipientService',
            NotificationRecipientService,
        )
        extra_user_ids: list[int] = []
        order_ids = {
            int(order_id)
            for order_id in [
                getattr(delivery, 'purchase_order_id', None),
                *[
                    getattr(item, 'purchase_order_id', None)
                    for item in getattr(delivery, 'detail_list', []) or []
                ],
            ]
            if order_id not in (None, '')
        }
        for order_id in sorted(order_ids):
            order = await purchase_order_dao.get_purchase_order_by_id(db, order_id)
            buyer_id = order.get('buyer_id') if order else None
            if buyer_id not in (None, ''):
                extra_user_ids.append(int(buyer_id))

        recipient_ids = set(
            await notification_recipient_service.resolve_warehouse_recipient_ids(
                db,
                extra_user_ids=extra_user_ids,
            )
        )
        if service._clean_text(getattr(delivery, 'receive_mode', None)) == service.DIRECT_TO_OUTSOURCE:
            processor_ids = await notification_recipient_service.resolve_processor_partner_user_ids(
                db,
                getattr(delivery, 'receiver_partner_id', None),
            )
            recipient_ids.update(processor_ids)
        return sorted(recipient_ids)
