from __future__ import annotations

import os
from datetime import datetime
from decimal import Decimal
from typing import Any

import httpx

from utils.log_util import logger


class OutsourceAiAdapter:
    """HTTP boundary for pushing outsource events to the aiduihua agent service."""

    @classmethod
    def _base_url(cls) -> str:
        return os.getenv('PROCUREMENT_AI_BASE_URL', 'http://127.0.0.1:19080').strip().rstrip('/')

    @classmethod
    def _admin_token(cls) -> str:
        return os.getenv('PROCUREMENT_AI_ADMIN_TOKEN', 'change-me').strip()

    @classmethod
    async def notify_quote_submitted(cls, payload: dict[str, Any]) -> bool:
        base_url = cls._base_url()
        token = cls._admin_token()
        if not base_url:
            logger.warning('[outsource-ai] PROCUREMENT_AI_BASE_URL 未配置，跳过报价推送')
            return False
        headers = {'x-procurement-token': token} if token else None
        url = f'{base_url}/api/external/outsource-quotes/quote-submitted'
        try:
            async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
                response = await client.post(url, json=payload, headers=headers)
            if response.status_code >= 400:
                logger.warning(
                    f'[outsource-ai] 报价推送失败 HTTP {response.status_code}: {response.text[:200]}'
                )
                return False
            return True
        except httpx.RequestError as exc:
            logger.warning(f'[outsource-ai] 报价推送不可用：{exc}')
            return False

    @staticmethod
    def build_quote_notification_payload(
        *,
        quotation_id: int,
        invitation_id: int,
        inquiry_id: int | None,
        project_id: int | None,
        project_no: str | None,
        project_name: str | None,
        supplier_id: int | None,
        supplier_name: str | None,
        unit_price: Decimal | float | int | None,
        delivery_label: str | None,
        quoted_at: datetime | None,
    ) -> dict[str, Any]:
        price_value = float(unit_price) if unit_price is not None else None
        return {
            'id': f'erp-outsource-quote-{quotation_id}',
            'quotationId': quotation_id,
            'invitationId': invitation_id,
            'inquiryId': inquiry_id,
            'projectId': project_id,
            'projectNo': project_no,
            'projectName': project_name,
            'supplierId': supplier_id,
            'supplierName': supplier_name,
            'unitPrice': price_value,
            'deliveryDate': delivery_label,
            'quotedAt': quoted_at.isoformat() if quoted_at else None,
            'event': 'quote_submitted',
        }
