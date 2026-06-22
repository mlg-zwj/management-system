from __future__ import annotations

from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.vo.purchase_order_vo import DeletePurchaseOrderModel, PurchaseOrderModel
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService


class PurchaseOrderMutationService:
    """采购订单编辑、删除和执行引用保护。"""

    @classmethod
    async def validate_detail_rebuild_allowed(
        cls,
        db: AsyncSession,
        detail_list: list[PurchaseOrderDetail],
    ) -> None:
        if not detail_list:
            return

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        if any(float(detail.inbound_quantity or 0) > 0 for detail in detail_list):
            raise ValueError('当前采购订单已发生入库，暂不支持直接修改明细')

        pending_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if pending_inbound_count > 0:
            raise ValueError('当前采购订单已被入库单引用，不能重建明细')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled',
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('当前采购订单已被供应商发货单引用，不能重建明细')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('当前采购订单已被直送发货记录引用，不能重建明细')

    @classmethod
    async def validate_order_delete_allowed(
        cls,
        db: AsyncSession,
        purchase_order: dict[str, Any] | None,
        detail_list: list[PurchaseOrderDetail],
    ) -> None:
        if not purchase_order:
            raise ValueError('采购订单不存在')

        order_status = int(purchase_order.get('status') or 0)
        supplier_confirm_status = int(purchase_order.get('supplier_confirm_status') or 0)

        if order_status in (2, 3):
            raise ValueError('已进入到货/入库执行阶段的采购订单不能删除')
        if supplier_confirm_status == 1:
            raise ValueError('供应商已接单的采购订单不能删除')

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        non_cancelled_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if non_cancelled_inbound_count > 0:
            raise ValueError('采购订单已被入库单引用，不能删除')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('采购订单已生成供应商发货记录，不能删除')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('采购订单已生成直送委外记录，不能删除')

    @classmethod
    async def edit_purchase_order_services(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service,
    ) -> None:
        await order_service._fill_partner_snapshot(db, purchase_order)
        await order_service._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not order_service._has_request_detail_binding(
            purchase_order
        )
        if is_direct_order:
            await order_service._validate_direct_order_relation(db, purchase_order)
            order_service._apply_direct_order_detail_context(purchase_order)

        await order_service._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await order_service._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await order_service._sync_request_order_relation_snapshot(db, purchase_order)

        original_detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(
            db, purchase_order.id
        )
        await order_service._validate_detail_rebuild_allowed(db, original_detail_list)

        purchase_order_dict = purchase_order.model_dump(
            exclude_unset=True,
            exclude={'created_at', 'updated_at', 'detail_list'},
        )
        await PurchaseOrderDao.edit_purchase_order_dao(db, purchase_order_dict)

        synced_request_detail_ids = set(request_detail_ids)
        synced_bom_ids = set(bom_ids)
        if purchase_order.detail_list is not None:
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == purchase_order.id))
            for detail in original_detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            for detail in purchase_order.detail_list:
                detail.order_id = purchase_order.id
                detail.order_no = purchase_order.order_no
                detail.id = None
                await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await order_service._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def delete_purchase_order_services(
        cls,
        db: AsyncSession,
        delete_purchase_order: DeletePurchaseOrderModel,
        *,
        order_service,
    ) -> None:
        purchase_order_id_list = delete_purchase_order.ids.split(',') if delete_purchase_order.ids else []
        if not purchase_order_id_list:
            return

        order_ids = [int(purchase_order_id) for purchase_order_id in purchase_order_id_list]
        synced_request_detail_ids: set[int] = set()
        synced_bom_ids: set[int] = set()
        for order_id in order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            await order_service._validate_order_delete_allowed(db, purchase_order, detail_list)
            for detail in detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == order_id))

        await PurchaseOrderDao.delete_purchase_order_dao(db, order_ids)
        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await order_service._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()
