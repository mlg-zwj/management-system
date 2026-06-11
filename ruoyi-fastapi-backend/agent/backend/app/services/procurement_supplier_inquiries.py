"""供应商询单持久化和载荷序列化服务。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementSupplierInquiry

UTC = timezone.utc


@dataclass(slots=True)
class ProcurementSupplierInquiryService:
    """管理外发供应商询单状态和供应商回复。"""

    session_factory: Callable[[], AsyncSession]

    async def create(
        self,
        *,
        session_id: str | UUID,
        trace_id: str,
        payload: dict[str, Any],
        resume_state: dict[str, Any],
    ) -> ProcurementSupplierInquiry:
        supplier = payload.get("currentSupplier")
        supplier = supplier if isinstance(supplier, dict) else {}
        row = ProcurementSupplierInquiry(
            session_id=UUID(str(session_id)),
            request_id=_int_or_none(payload.get("requestId")),
            request_no=_str_or_none(payload.get("requestNo")),
            group_id=int(payload.get("groupId") or 0),
            group_name=_str_or_none(payload.get("groupName")),
            supplier_id=_int_or_none(supplier.get("supplierId")),
            supplier_name=_str_or_none(supplier.get("supplierName")),
            status="pending",
            trace_id=trace_id,
            payload=payload,
            resume_state=resume_state,
        )
        async with self.session_factory() as session:
            session.add(row)
            await session.commit()
            await session.refresh(row)
        return row

    async def get(self, inquiry_id: str | UUID) -> ProcurementSupplierInquiry | None:
        async with self.session_factory() as session:
            return await session.get(ProcurementSupplierInquiry, UUID(str(inquiry_id)))

    async def mark_sent(self, inquiry_id: str | UUID) -> ProcurementSupplierInquiry | None:
        return await self._patch_status(inquiry_id, "sent", sent_at=datetime.now(UTC))

    async def mark_send_failed(
        self,
        inquiry_id: str | UUID,
        *,
        error: str,
    ) -> ProcurementSupplierInquiry | None:
        row = await self.get(inquiry_id)
        if row is None:
            return None
        payload = {**dict(row.payload), "sendError": error}
        async with self.session_factory() as session:
            row = await session.get(ProcurementSupplierInquiry, UUID(str(inquiry_id)))
            if row is None:
                return None
            row.status = "send_failed"
            row.payload = payload
            await session.commit()
            await session.refresh(row)
            return row

    async def record_reply(
        self,
        inquiry_id: str | UUID,
        *,
        reply: dict[str, Any],
    ) -> ProcurementSupplierInquiry | None:
        status = "accepted" if reply.get("accepted") is True else "rejected"
        async with self.session_factory() as session:
            row = await session.get(ProcurementSupplierInquiry, UUID(str(inquiry_id)))
            if row is None:
                return None
            row.status = status
            row.reply = reply
            row.replied_at = datetime.now(UTC)
            await session.commit()
            await session.refresh(row)
            return row

    async def _patch_status(
        self,
        inquiry_id: str | UUID,
        status: str,
        **fields: Any,
    ) -> ProcurementSupplierInquiry | None:
        async with self.session_factory() as session:
            row = await session.get(ProcurementSupplierInquiry, UUID(str(inquiry_id)))
            if row is None:
                return None
            row.status = status
            for key, value in fields.items():
                setattr(row, key, value)
            await session.commit()
            await session.refresh(row)
            return row


def supplier_inquiry_payload(row: ProcurementSupplierInquiry) -> dict[str, Any]:
    payload = row.payload if isinstance(row.payload, dict) else {}
    requires_price = payload.get("requiresPrice") is not False
    question = (
        "询价单已包含价格，请确认是否接单；如可接单，请回复预计交货日期或工期天数。"
        if not requires_price
        else "请补充报价并确认是否接单；如可接单，请回复最终价格和预计交货日期或工期天数。"
    )
    return {
        "inquiryId": str(row.id),
        "sessionId": str(row.session_id),
        "requestId": row.request_id,
        "requestNo": row.request_no,
        "groupId": row.group_id,
        "groupName": row.group_name,
        "supplierId": row.supplier_id,
        "supplierName": row.supplier_name,
        "details": payload.get("groupDetails") or payload.get("details") or [],
        "question": question,
        "requiresPrice": requires_price,
        "inquiryMode": payload.get("inquiryMode")
        or ("quote_required" if requires_price else "acceptance_only"),
        "suggestedPrice": payload.get("suggestedPrice"),
        "finalConfirmedPrice": payload.get("finalConfirmedPrice") or payload.get("suggestedPrice"),
        "priceDetection": payload.get("priceDetection"),
        "replyApi": f"/api/procurement/supplier-inquiries/{row.id}/reply",
        "status": row.status,
        "payload": payload,
        "reply": row.reply,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "sentAt": row.sent_at.isoformat() if row.sent_at else None,
        "repliedAt": row.replied_at.isoformat() if row.replied_at else None,
    }


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)
