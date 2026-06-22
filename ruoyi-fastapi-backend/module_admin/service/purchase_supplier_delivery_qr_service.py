from __future__ import annotations

import secrets
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_supplier_delivery_dao import PurchaseSupplierDeliveryDao
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryQrResolveModel


class PurchaseSupplierDeliveryQrService:
    """QR token lifecycle for supplier delivery documents."""

    SCAN_URL_PREFIX = '/purchase/supplier-delivery/scan'

    @classmethod
    def build_qr_code_url(cls, token: str, version: int) -> str:
        return f'{cls.SCAN_URL_PREFIX}?token={token}&version={int(version or 1)}'

    @classmethod
    def _has_current_qr(cls, delivery: PurchaseSupplierDelivery) -> bool:
        return bool(
            getattr(delivery, 'qr_token', None)
            and getattr(delivery, 'qr_version', None)
            and getattr(delivery, 'qr_code_url', None)
        )

    @classmethod
    async def ensure_delivery_qr(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
        *,
        commit: bool = False,
    ) -> PurchaseSupplierDelivery:
        if cls._has_current_qr(delivery):
            return delivery

        for _ in range(3):
            token = secrets.token_urlsafe(24)
            version = int(getattr(delivery, 'qr_version', None) or 1)
            try:
                await PurchaseSupplierDeliveryDao.edit(
                    db,
                    {
                        'id': int(delivery.id),
                        'qr_token': token,
                        'qr_version': version,
                        'qr_code_url': cls.build_qr_code_url(token, version),
                        'qr_generated_at': datetime.now(),
                        'updated_at': datetime.now(),
                    },
                )
                await db.flush()
                delivery.qr_token = token
                delivery.qr_version = version
                delivery.qr_code_url = cls.build_qr_code_url(token, version)
                delivery.qr_generated_at = datetime.now()
                if commit:
                    await db.commit()
                return delivery
            except IntegrityError:
                await db.rollback()
        raise ValueError('生成发货单二维码失败，请重试')

    @classmethod
    async def bump_delivery_qr_version(
        cls,
        db: AsyncSession,
        delivery_id: int,
        *,
        current_token: str | None,
        current_version: int | None,
    ) -> None:
        token = current_token or secrets.token_urlsafe(24)
        version = int(current_version or 1) + 1
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': int(delivery_id),
                'qr_token': token,
                'qr_version': version,
                'qr_code_url': cls.build_qr_code_url(token, version),
                'qr_generated_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )

    @classmethod
    async def resolve_delivery_qr(
        cls,
        db: AsyncSession,
        token: str,
        version: int | None = None,
        *,
        delivery_service,
    ) -> PurchaseSupplierDeliveryQrResolveModel:
        clean_token = str(token or '').strip()
        if not clean_token:
            return PurchaseSupplierDeliveryQrResolveModel(valid=False, reason='二维码缺少 token')

        delivery = await PurchaseSupplierDeliveryDao.get_by_qr_token(db, clean_token)
        if not delivery:
            return PurchaseSupplierDeliveryQrResolveModel(valid=False, reason='二维码无效或发货单不存在')

        await cls.ensure_delivery_qr(db, delivery)
        current_version = int(getattr(delivery, 'qr_version', None) or 1)
        if version is not None and int(version) != current_version:
            return PurchaseSupplierDeliveryQrResolveModel(
                delivery=delivery,
                valid=False,
                reason='二维码版本已失效，请使用最新发货单二维码',
            )
        if delivery_service._clean_text(getattr(delivery, 'status', None)) == delivery_service.CANCELLED:
            return PurchaseSupplierDeliveryQrResolveModel(
                delivery=delivery,
                valid=False,
                reason='发货单已取消，二维码不能继续用于收货',
            )

        return PurchaseSupplierDeliveryQrResolveModel(delivery=delivery, valid=True, reason=None)
