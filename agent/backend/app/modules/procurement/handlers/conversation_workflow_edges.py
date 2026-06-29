"""采购会话 workflow 的外部边缘依赖。"""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.modules.procurement.adapters import (
    conversation_workflow as procurement_conversation_workflow,
)
from backend.app.db.session import async_session_factory
from backend.app.services.procurement_supplier_inquiries import (
    ProcurementSupplierInquiryService,
)


async def publish_local_purchase_order_from_file(**kwargs: Any) -> dict[str, Any]:
    del kwargs
    raise ValueError("Agent local purchase order projection has been deleted; use ERP procurement execution APIs.")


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
