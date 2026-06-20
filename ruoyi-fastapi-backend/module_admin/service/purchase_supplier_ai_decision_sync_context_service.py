from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import PurchaseSupplierAiConversationModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService


class PurchaseSupplierAiDecisionSyncContextService:
    """供应商 AI 决策同步的外部 payload 解析和本地上下文查询。"""

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @classmethod
    def normalize_external_status(cls, value: Any) -> str:
        status = str(value or '').strip()
        event_map = {
            'order_accepted': 'order_accepted',
            'order_rejected': 'order_rejected',
            'procurement.order_accepted': 'order_accepted',
            'procurement.order_rejected': 'order_rejected',
        }
        return event_map.get(status, status)

    @classmethod
    def external_order_id(
        cls,
        external_order: dict[str, Any],
        *,
        conversation_service=None,
    ) -> str | None:
        service = cls._conversation_service(conversation_service)
        value = service._value(external_order, 'id', 'orderId', 'order_id', 'externalOrderId', 'external_order_id')
        return str(value) if value else None

    @classmethod
    def external_group_no(
        cls,
        external_order: dict[str, Any],
        fallback_model: PurchaseSupplierAiConversationModel | None,
        *,
        conversation_service=None,
    ) -> str | None:
        service = cls._conversation_service(conversation_service)
        group_no = (
            service._value(external_order, 'external_inquiry_id', 'externalInquiryId')
            or (fallback_model.external_inquiry_id if fallback_model else None)
            or (fallback_model.group_no if fallback_model else None)
        )
        if group_no:
            return str(group_no)
        request_key = str(service._value(external_order, 'request_key', 'requestKey') or '')
        match = re.search(r'(PG\d+)', request_key)
        return match.group(1) if match else None

    @classmethod
    async def get_partner_by_code(cls, db: AsyncSession, supplier_code: str | None) -> Partner | None:
        if not supplier_code:
            return None
        result = await db.execute(
            select(Partner).where(
                Partner.partner_code == str(supplier_code),
                Partner.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_group_by_no(cls, db: AsyncSession, group_no: str | None) -> PurchaseRequestSplitGroup | None:
        if not group_no:
            return None
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.group_no == str(group_no),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .order_by(PurchaseRequestSplitGroup.created_at.desc(), PurchaseRequestSplitGroup.id.desc())
        )
        return result.scalars().first()

    @classmethod
    async def external_total_amount(
        cls,
        db: AsyncSession,
        *,
        external_order: dict[str, Any],
        group: PurchaseRequestSplitGroup,
        supplier_id: int,
        conversation_service=None,
    ) -> float:
        service = cls._conversation_service(conversation_service)
        latest_quote = service._value(external_order, 'latest_quote', 'latestQuote')
        latest_quote = latest_quote if isinstance(latest_quote, dict) else {}
        candidates = [
            service._value(external_order, 'totalAmount', 'total_amount'),
            latest_quote.get('totalAmount'),
            latest_quote.get('total_amount'),
        ]
        for value in candidates:
            amount = service._number(value, default=0)
            if amount > 0:
                return amount

        items = service._value(external_order, 'items') or []
        if isinstance(items, list):
            total = 0.0
            for item in items:
                if not isinstance(item, dict):
                    continue
                line_total = service._number(item.get('totalAmount') or item.get('total_amount') or item.get('amount'), default=0)
                if line_total <= 0:
                    line_total = service._number(item.get('unitPrice') or item.get('unit_price'), default=0) * service._number(
                        item.get('quantity'),
                        default=0,
                    )
                total += line_total
            if total > 0:
                return round(total, 2)

        details = await PurchaseRequestSplitGroupDao.list_group_details(db, int(group.id))
        pricing_payload = await PurchaseDecisionService._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        fallback_total = pricing_payload.get('group_total_amount') if isinstance(pricing_payload, dict) else None
        amount = service._number(
            fallback_total
            if fallback_total is not None
            else getattr(group, 'final_confirmed_price', None) or getattr(group, 'total_amount', None),
            default=0,
        )
        return round(amount, 2)
