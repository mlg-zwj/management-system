from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import DeletePurchaseSupplierDeliveryModel


class PurchaseSupplierDeliveryLifecycleService:
    """供应商发货单取消和删除生命周期操作。"""

    @classmethod
    async def cancel_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None,
        user_id: int | None,
        *,
        delivery_service,
    ) -> None:
        await delivery_service.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权取消该发货单')
        if delivery_service._clean_text(getattr(delivery, 'modify_confirm_status', None)) == delivery_service.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能取消')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('已有入库数量的发货单不能取消')
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'status': delivery_service.CANCELLED,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()

    @classmethod
    async def delete_delivery_services(
        cls,
        db: AsyncSession,
        delete_delivery: DeletePurchaseSupplierDeliveryModel,
        *,
        delivery_service,
    ) -> None:
        delivery_ids = [int(item) for item in delete_delivery.ids.split(',') if item]
        if delivery_ids:
            await delivery_service.sync_delivery_tracking(db, set(delivery_ids))
        for delivery_id in delivery_ids:
            delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
            if delivery and delivery_service._clean_text(getattr(delivery, 'modify_confirm_status', None)) == delivery_service.MODIFY_PENDING:
                raise ValueError('发货单存在待供应商确认的修改申请，不能删除')
            if delivery and (float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0):
                raise ValueError('已有入库数量的发货单不能删除')
        for delivery_id in delivery_ids:
            await PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)
            await PurchaseSupplierDeliveryExceptionDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryDao.delete(db, delivery_ids)
        await db.commit()

    @classmethod
    async def delete_supplier_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int,
        *,
        delivery_service,
    ) -> None:
        await delivery_service.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权删除该供应商发货单')
        if delivery_service._clean_text(getattr(delivery, 'modify_confirm_status', None)) == delivery_service.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能删除')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('已入库或已退回的供应商发货单不能删除')

        await PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryExceptionDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryDao.delete(db, [delivery_id])
        await db.commit()
