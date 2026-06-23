from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_supplier_delivery_dao import PurchaseSupplierDeliveryExceptionDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDeliveryDetail
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionActionModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
    PurchaseSupplierDeliveryPageQueryModel,
    SupplierExceptionSubmitModel,
    SupplierMoldQueryModel,
)


class PurchaseSupplierDeliveryExceptionService:
    """供应商发货异常列表与处理动作。"""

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
    async def get_delivery_exception_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryExceptionPageQueryModel,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel | list[dict]:
        exception_dao = cls._facade_module_attr(
            cls._delivery_service(delivery_service),
            'PurchaseSupplierDeliveryExceptionDao',
            PurchaseSupplierDeliveryExceptionDao,
        )
        return await exception_dao.get_list(db, query_object, is_page)

    @classmethod
    async def action_delivery_exception_services(
        cls,
        db: AsyncSession,
        exception_id: int,
        payload: PurchaseSupplierDeliveryExceptionActionModel,
        user_id: int | None,
        *,
        delivery_service=None,
    ) -> None:
        service = cls._delivery_service(delivery_service)
        exception_dao = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryExceptionDao',
            PurchaseSupplierDeliveryExceptionDao,
        )
        exception_row = await exception_dao.get_by_id(db, exception_id)
        if not exception_row:
            raise ValueError('发货异常记录不存在')
        process_status = service._clean_text(payload.process_status)
        if process_status not in {'processing', 'closed'}:
            raise ValueError('异常状态仅支持更新为 processing 或 closed')
        await exception_dao.edit(
            db,
            {
                'id': exception_id,
                'process_status': process_status,
                'process_remark': service._clean_text(payload.process_remark) or None,
                'updated_by': user_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def submit_supplier_exception_services(
        cls,
        db: AsyncSession,
        payload: SupplierExceptionSubmitModel,
        partner_id: int,
        user_id: int | None,
        *,
        delivery_service=None,
    ) -> dict:
        service = cls._delivery_service(delivery_service)
        purchase_order = await service._get_order_for_partner(db, int(payload.order_id), int(partner_id))
        order_detail = None
        if payload.order_detail_id is not None:
            order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, int(payload.order_detail_id))
            if not order_detail or int(order_detail.order_id or 0) != int(payload.order_id):
                raise ValueError('采购订单明细不存在或不属于当前订单')
        else:
            detail_rows = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, int(payload.order_id))
            order_detail = detail_rows[0] if detail_rows else None
        if not order_detail:
            raise ValueError('采购订单缺少可关联的明细')

        reason = service._clean_text(payload.reason)
        if not reason:
            raise ValueError('异常或延期原因不能为空')
        exception_type = service._clean_text(payload.exception_type) or 'delay'
        remark_parts = [reason]
        if payload.requested_delivery_date:
            remark_parts.append(f'申请交期：{payload.requested_delivery_date:%Y-%m-%d}')
        if payload.remark:
            remark_parts.append(service._clean_text(payload.remark))

        exception_row = await PurchaseSupplierDeliveryExceptionDao.add(
            db,
            PurchaseSupplierDeliveryExceptionModel(
                delivery_id=0,
                delivery_detail_id=0,
                purchase_order_id=int(payload.order_id),
                purchase_order_no=purchase_order.get('order_no'),
                purchase_order_detail_id=int(order_detail.id),
                partner_id=int(partner_id),
                partner_name=purchase_order.get('partner_name'),
                material_id=getattr(order_detail, 'material_id', None),
                material_no=getattr(order_detail, 'material_no', None),
                material_name=getattr(order_detail, 'material_name', None),
                exception_qty=payload.affected_qty or 0,
                exception_type=exception_type,
                remark='；'.join(item for item in remark_parts if item),
                process_status='created',
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )
        if exception_type == 'delay' and payload.requested_delivery_date:
            await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
                db,
                {
                    'id': int(order_detail.id),
                    'latest_expected_date': payload.requested_delivery_date,
                    'delay_flag': 1,
                    'delay_reason': reason,
                    'updated_at': datetime.now(),
                },
            )
        await db.commit()
        return {'exceptionId': int(exception_row.id), 'processStatus': exception_row.process_status}

    @classmethod
    async def get_supplier_mold_query_services(
        cls,
        db: AsyncSession,
        query: SupplierMoldQueryModel,
        partner_id: int,
        *,
        delivery_service=None,
    ) -> dict:
        service = cls._delivery_service(delivery_service)
        mold_no = service._clean_text(query.mold_no)
        if not mold_no:
            raise ValueError('模具号不能为空')
        page_size = max(min(int(query.page_size or 50), 200), 1)

        order_query = PurchaseOrderPageQueryModel(
            page_num=1,
            page_size=page_size,
            mold_no=mold_no,
            partner_id=partner_id,
        )
        orders = await service.get_supplier_order_list_services(db, order_query, partner_id, is_page=True)

        delivery_ids_result = await db.execute(
            select(PurchaseSupplierDeliveryDetail.delivery_id)
            .where(PurchaseSupplierDeliveryDetail.mold_no.like(f'%{mold_no}%'))
            .distinct()
        )
        delivery_ids = [int(row[0]) for row in delivery_ids_result.all() if row[0] is not None]
        delivery_query = PurchaseSupplierDeliveryPageQueryModel(
            page_num=1,
            page_size=page_size,
            partner_id=partner_id,
        )
        deliveries = await service.get_delivery_list_services(db, delivery_query, is_page=True)
        delivery_rows = [
            row for row in (deliveries.rows or [])
            if (row.get('id') in delivery_ids) or (mold_no in str(row.get('moldNo') or row.get('mold_no') or ''))
        ][:page_size]

        exception_query = PurchaseSupplierDeliveryExceptionPageQueryModel(
            page_num=1,
            page_size=page_size,
            partner_id=partner_id,
        )
        exceptions = await service.get_delivery_exception_list_services(db, exception_query, is_page=True)
        exception_rows = []
        for row in exceptions.rows or []:
            detail_id = row.get('purchaseOrderDetailId') or row.get('purchase_order_detail_id')
            if detail_id:
                detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, int(detail_id))
                if detail and mold_no in str(getattr(detail, 'mold_no', '') or ''):
                    exception_rows.append(row)
                    continue
            if mold_no in str(row.get('moldNo') or row.get('mold_no') or ''):
                exception_rows.append(row)

        return {
            'moldNo': mold_no,
            'orders': orders.rows or [],
            'deliveries': delivery_rows,
            'exceptions': exception_rows[:page_size],
        }
