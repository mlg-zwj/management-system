from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_supplier_delivery_dao import PurchaseSupplierDeliveryExceptionDao
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionActionModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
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
