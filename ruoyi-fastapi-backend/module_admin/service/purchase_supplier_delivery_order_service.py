from __future__ import annotations

from datetime import datetime

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    SupplierOrderConfirmModel,
    SupplierOrderProgressModel,
)
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService


class PurchaseSupplierDeliveryOrderService:
    """供应商门户采购订单生命周期：列表、详情、接单、拒单和进度。"""

    @staticmethod
    def _delivery_service(delivery_service=None):
        if delivery_service is not None:
            return delivery_service
        from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

        return PurchaseSupplierDeliveryService

    @staticmethod
    async def _get_order_for_partner(db: AsyncSession, order_id: int, partner_id: int) -> dict:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not purchase_order:
            raise ValueError('采购订单不存在')
        if int(purchase_order.get('partner_id') or 0) != int(partner_id):
            raise ValueError('无权访问该采购订单')
        return purchase_order

    @classmethod
    async def get_supplier_order_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseOrderPageQueryModel,
        partner_id: int,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel:
        service = cls._delivery_service(delivery_service)
        query_object.partner_id = partner_id
        result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        order_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        order_display_map = await service._get_order_display_map(db, order_ids)
        pending_cancel_confirms = await SupplierProcessConfirmDao.get_pending_by_sources(
            db,
            'purchase_order',
            order_ids,
            'cancel',
        )
        pending_cancel_map = {
            int(confirm.source_id): confirm
            for confirm in pending_cancel_confirms
            if getattr(confirm, 'source_id', None) is not None
        }
        for row in rows:
            order_id = row.get('id')
            if order_id is None:
                continue
            display = order_display_map.get(int(order_id), {})
            if not row.get('moldNo') and display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
            pending_confirm = pending_cancel_map.get(int(order_id))
            if pending_confirm:
                row['pendingProcessConfirmId'] = int(pending_confirm.id)
                row['pendingProcessConfirmNo'] = pending_confirm.confirm_no
                row['pendingProcessOperationType'] = pending_confirm.operation_type
                row['pendingProcessRequestReason'] = pending_confirm.request_reason
                row['hasPendingCancelConfirm'] = True
            else:
                row['hasPendingCancelConfirm'] = False
        return result

    @classmethod
    async def get_supplier_order_detail_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        *,
        delivery_service=None,
    ) -> dict:
        service = cls._delivery_service(delivery_service)
        purchase_order = await service._get_order_for_partner(db, order_id, partner_id)
        from module_admin.service.purchase_order_service import PurchaseOrderService

        purchase_order['detail_list'] = await PurchaseOrderService.get_purchase_order_detail_list_services(db, order_id)
        detail_list = purchase_order.get('detail_list') or []
        supply_metric_map = await service._get_supply_metric_map_by_order_detail_ids(
            db,
            {
                int(detail.id)
                for detail in detail_list
                if getattr(detail, 'id', None) is not None
            },
        )
        for detail in detail_list:
            detail_id = int(detail.id) if getattr(detail, 'id', None) is not None else None
            metrics = supply_metric_map.get(detail_id or 0, {})
            supplier_delivery_quantity = round(float(metrics.get('delivery_quantity') or 0), 3)
            supplier_return_quantity = round(float(metrics.get('return_quantity') or 0), 3)
            supply_remaining_quantity = round(float(metrics.get('remaining_quantity') or 0), 3)
            detail.supplier_delivery_quantity = supplier_delivery_quantity
            detail.supplier_return_quantity = supplier_return_quantity
            detail.supply_remaining_quantity = supply_remaining_quantity
        order_display_map = await service._get_order_display_map(db, [order_id])
        display = order_display_map.get(int(order_id), {})
        if display.get('part_no'):
            purchase_order['part_no'] = display.get('part_no')
        return purchase_order

    @classmethod
    async def accept_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
        *,
        delivery_service=None,
    ) -> None:
        await cls._accept_supplier_order_no_commit(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=delivery_service,
        )
        await db.commit()

    @classmethod
    async def _accept_supplier_order_no_commit(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
        *,
        delivery_service=None,
    ) -> None:
        service = cls._delivery_service(delivery_service)
        purchase_order = await service._get_order_for_partner(db, order_id, partner_id)
        if int(purchase_order.get('status') or 0) == 4:
            raise ValueError('采购订单已取消，供应商不能接单')
        if int(purchase_order.get('supplier_confirm_status') or 0) != 0:
            raise ValueError('采购订单已处理，不能重复接单')
        if confirm_info.promised_delivery_date is None:
            raise ValueError('接单必须填写供应商承诺交期')
        now = datetime.now()
        promised_delivery_date = confirm_info.promised_delivery_date
        update_dict = {
            'id': order_id,
            'supplier_confirm_status': 1,
            'supplier_confirm_time': now,
            'supplier_promised_delivery_date': promised_delivery_date,
            'supplier_confirm_user_id': user_id,
            'supplier_confirm_user_name': user_name,
            'supplier_confirm_remark': confirm_info.remark,
            'updated_at': now,
            'updated_by': user_id,
        }
        if int(purchase_order.get('status') or 0) == 0:
            update_dict['status'] = 1
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            update_dict,
        )
        expected_date = purchase_order.get('expected_date')
        if expected_date and promised_delivery_date > expected_date:
            await db.execute(
                update(PurchaseOrderDetail)
                .where(PurchaseOrderDetail.order_id == int(order_id))
                .values(
                    latest_expected_date=promised_delivery_date,
                    delay_flag=1,
                    delay_reason=confirm_info.remark or '供应商承诺交期晚于订单要求交期',
                    updated_at=now,
                )
            )

    @classmethod
    async def reject_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
        *,
        delivery_service=None,
    ) -> None:
        await cls._reject_supplier_order_no_commit(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=delivery_service,
        )
        await db.commit()

    @classmethod
    async def _reject_supplier_order_no_commit(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
        *,
        delivery_service=None,
    ) -> None:
        service = cls._delivery_service(delivery_service)
        purchase_order = await service._get_order_for_partner(db, order_id, partner_id)
        if int(purchase_order.get('supplier_confirm_status') or 0) != 0:
            raise ValueError('采购订单已处理，不能重复拒单')
        reject_reason = service._clean_text(confirm_info.remark)
        if not reject_reason:
            raise ValueError('拒单必须填写原因')
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            {
                'id': order_id,
                'supplier_confirm_status': 2,
                'supplier_confirm_time': datetime.now(),
                'supplier_confirm_user_id': user_id,
                'supplier_confirm_user_name': user_name,
                'supplier_confirm_remark': reject_reason,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await PurchaseRejectTransferService.create_task_from_rejected_order(
            db,
            order_id=order_id,
            reject_reason=reject_reason,
            operator_id=user_id,
            operator_name=user_name,
        )

    @classmethod
    async def update_supplier_progress_services(
        cls,
        db: AsyncSession,
        order_detail_id: int,
        partner_id: int,
        progress_info: SupplierOrderProgressModel,
        user_id: int | None,
        *,
        delivery_service=None,
    ) -> None:
        service = cls._delivery_service(delivery_service)
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
        if not order_detail or order_detail.order_id is None:
            raise ValueError('采购订单明细不存在')
        purchase_order = await service._get_order_for_partner(db, int(order_detail.order_id), partner_id)

        latest_expected_date = progress_info.latest_expected_date
        order_expected_date = purchase_order.get('expected_date')
        delay_flag = 0
        if latest_expected_date and order_expected_date and latest_expected_date > order_expected_date:
            delay_flag = 1

        update_dict = {
            'id': order_detail_id,
            'updated_at': datetime.now(),
            'supplier_progress_percent': progress_info.supplier_progress_percent,
            'supplier_est_finish_time': progress_info.supplier_est_finish_time,
            'latest_expected_date': latest_expected_date,
            'delay_flag': delay_flag,
            'delay_reason': progress_info.delay_reason if delay_flag else None,
            'remark': progress_info.remark if progress_info.remark is not None else order_detail.remark,
        }
        await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
            db,
            {key: value for key, value in update_dict.items() if value is not None},
        )
        await db.commit()
