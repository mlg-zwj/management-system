from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel


class PurchaseOrderNumberService:
    """采购订单号生成、加锁和唯一冲突重试。"""

    @staticmethod
    def _order_service(order_service=None):
        if order_service is not None:
            return order_service
        from module_admin.service.purchase_order_service import PurchaseOrderService

        return PurchaseOrderService

    @staticmethod
    def _facade_module_attr(order_service, name: str, fallback):
        if order_service is None:
            return fallback
        module_name = getattr(order_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def add_purchase_order_with_order_no_retry(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        allow_order_no_retry: bool,
        order_service=None,
    ) -> PurchaseOrder:
        service = cls._order_service(order_service)
        purchase_order_dao = cls._facade_module_attr(service, 'PurchaseOrderDao', PurchaseOrderDao)
        last_order_no = str(purchase_order.order_no or '')
        for attempt in range(service.ORDER_NO_RETRY_ATTEMPTS):
            try:
                async with db.begin_nested():
                    return await purchase_order_dao.add_purchase_order_dao(db, purchase_order)
            except IntegrityError as exc:
                if (
                    not allow_order_no_retry
                    or not service._is_order_no_unique_violation(exc)
                    or attempt >= service.ORDER_NO_RETRY_ATTEMPTS - 1
                ):
                    raise
                next_order_no = await service.generate_order_no(db)
                if service._order_no_lte(next_order_no, last_order_no):
                    next_order_no = service._increment_order_no(last_order_no)
                purchase_order.order_no = next_order_no
                last_order_no = next_order_no

        raise RuntimeError('采购订单号生成重试次数已耗尽')

    @classmethod
    def is_order_no_unique_violation(cls, exc: IntegrityError) -> bool:
        message = f'{exc} {getattr(exc, "orig", "")}'.lower()
        return (
            'uk_purchase_order_no' in message
            or 'purchase_order_order_no' in message
            or ('unique' in message and 'purchase_order' in message and 'order_no' in message)
        )

    @classmethod
    def order_no_lte(cls, left: str | None, right: str | None) -> bool:
        left_seq = cls.parse_order_no_sequence(left)
        right_seq = cls.parse_order_no_sequence(right)
        if left_seq is None or right_seq is None:
            return str(left or '') <= str(right or '')
        return left_seq <= right_seq

    @staticmethod
    def parse_order_no_sequence(order_no: str | None) -> tuple[str, int, int] | None:
        normalized = str(order_no or '').strip()
        if not normalized:
            return None
        prefix = normalized.rstrip('0123456789')
        suffix = normalized[len(prefix):]
        if not prefix or not suffix.isdigit():
            return None
        return prefix, int(suffix), len(suffix)

    @classmethod
    def increment_order_no(cls, order_no: str) -> str:
        parsed = cls.parse_order_no_sequence(order_no)
        if parsed is None:
            return order_no
        prefix, sequence, width = parsed
        return f'{prefix}{sequence + 1:0{width}d}'

    @classmethod
    async def generate_order_no(cls, db: AsyncSession, *, order_service=None) -> str:
        service = cls._order_service(order_service)
        purchase_order_model = cls._facade_module_attr(service, 'PurchaseOrder', PurchaseOrder)
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PO{today}'
        await service._lock_order_no_generation(db, prefix)
        result = await db.execute(
            select(purchase_order_model.order_no)
            .where(purchase_order_model.order_no.like(f'{prefix}%'))
            .order_by(purchase_order_model.order_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if last_no:
            suffix = last_no.replace(prefix, '', 1)
            seq = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def lock_order_no_generation(cls, db: AsyncSession, prefix: str, *, order_service=None) -> None:
        service = cls._order_service(order_service)
        if service._db_dialect_name(db) != 'postgresql':
            return
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtext(f'purchase_order:{prefix}'))))

    @staticmethod
    def db_dialect_name(db: AsyncSession) -> str | None:
        bind = getattr(db, 'bind', None)
        if bind is None and hasattr(db, 'get_bind'):
            try:
                bind = db.get_bind()
            except Exception:
                bind = None
        dialect = getattr(bind, 'dialect', None)
        name = getattr(dialect, 'name', None)
        return str(name).lower() if name else None
