"""采购会话 workflow 的外部边缘依赖。"""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.db.session import async_session_factory
from backend.app.modules.procurement.adapters import (
    conversation_workflow as procurement_conversation_workflow,
)
from backend.app.modules.procurement.handlers import external_order_workflow
from backend.app.modules.procurement.handlers import local_order_publish
from backend.app.services.procurement_supplier_inquiries import (
    ProcurementSupplierInquiryService,
)


async def publish_local_purchase_order_from_file(**kwargs: Any) -> dict[str, Any]:
    transaction = await local_order_publish.publish_purchase_order_from_file(
        async_session_factory,
        **kwargs,
        default_quote_ttl_hours=external_order_workflow.DEFAULT_QUOTE_TTL_HOURS,
        default_reply_timeout_minutes=(
            external_order_workflow.DEFAULT_REPLY_TIMEOUT_MINUTES
        ),
    )
    return transaction.result


def procurement_supplier_inquiry_service() -> ProcurementSupplierInquiryService:
    return ProcurementSupplierInquiryService(async_session_factory)


def supplier_inquiry_payload(
    *,
    inquiry_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return procurement_conversation_workflow.supplier_inquiry_payload(
        inquiry_id=inquiry_id,
        payload=payload,
    )


async def send_supplier_inquiry(
    *,
    inquiry_id: str,
    payload: dict[str, Any],
    webhook_url: str,
    timeout: float = 30.0,
) -> str | None:
    _ = inquiry_id
    url = webhook_url.strip()
    if not url:
        return None
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
    except Exception as exc:
        return str(exc)
    return None
