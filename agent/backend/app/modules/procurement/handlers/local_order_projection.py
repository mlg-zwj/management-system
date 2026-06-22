"""本地采购单投影落库事务。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload,
    purchase_order_payload,
)
from backend.app.modules.procurement.adapters.spreadsheet_imports import ParsedPurchaseOrder
from backend.app.modules.procurement.adapters.supplier_inputs import (
    local_assignment_payload,
    local_order_payload,
)

UTC = timezone.utc


@dataclass(slots=True)
class LocalOrderPublishResult:
    result: dict[str, Any]


async def publish_local_order_from_file(
    session_factory: Callable[[], AsyncSession],
    *,
    buyer_user_id: str | UUID,
    source_session_id: str | UUID,
    file_path: str | Path,
    source_file_id: str | None,
    source_filename: str | None,
    supplier_category: str | None,
    supplier_start: int | None,
    supplier_end: int | None,
    selected_category: str | None,
    parsed: ParsedPurchaseOrder,
    suppliers: list[ProcurementSupplier],
    default_quote_ttl_hours: int,
    default_reply_timeout_minutes: int,
) -> LocalOrderPublishResult:
    now = datetime.now(UTC)
    quote_expires_at = (
        None if parsed.has_price else now + timedelta(hours=default_quote_ttl_hours)
    )
    order_payload = local_order_payload(
        parsed,
        selected_category=selected_category,
        supplier_category=supplier_category,
        supplier_start=supplier_start,
        supplier_end=supplier_end,
        source_file_id=source_file_id,
        source_filename=source_filename,
        file_path=file_path,
        quote_expires_at=quote_expires_at,
        reply_timeout_minutes=default_reply_timeout_minutes,
    )
    async with session_factory() as session:
        order = ProcurementPurchaseOrder(
            source_session_id=UUID(str(source_session_id)),
            buyer_user_id=UUID(str(buyer_user_id)),
            order_no=parsed.order_no,
            request_no=parsed.request_no,
            order_type=parsed.order_type,
            price_status=parsed.price_status,
            business_stage="purchase" if parsed.has_price else "quote",
            status="awaiting_supplier_acceptance" if parsed.has_price else "quote_collecting",
            source_file_id=source_file_id,
            source_filename=source_filename,
            source_file_path=str(file_path),
            payload=order_payload,
            published_at=now,
            quote_expires_at=quote_expires_at,
        )
        session.add(order)
        await session.flush()

        assignments: list[ProcurementOrderSupplier] = []
        for index, supplier in enumerate(suppliers, start=1):
            assignment_state = local_assignment_state(
                has_price=parsed.has_price,
                priority_index=index,
                now=now,
                quote_expires_at=quote_expires_at,
            )
            assignment = ProcurementOrderSupplier(
                purchase_order_id=order.id,
                supplier_id=supplier.id,
                supplier_auth_user_id=supplier.auth_user_id,
                supplier_code=supplier.supplier_code,
                supplier_name=supplier.supplier_name,
                priority_index=index,
                status=assignment_state["status"],
                payload=local_assignment_payload(
                    parsed,
                    supplier,
                    order.id,
                    dispatch_mode=str(order_payload["dispatchMode"]),
                    priority_index=index,
                    queued_reason=assignment_state["queuedReason"],
                ),
                published_at=assignment_state["publishedAt"],
                deadline_at=assignment_state["deadlineAt"],
            )
            session.add(assignment)
            assignments.append(assignment)

        await session.commit()
        await session.refresh(order)
        for assignment in assignments:
            await session.refresh(assignment)

    return LocalOrderPublishResult(
        result={
            "order": purchase_order_payload(order),
            "assignments": [order_supplier_payload(item, order) for item in assignments],
        },
    )


def local_assignment_state(
    *,
    has_price: bool,
    priority_index: int,
    now: datetime,
    quote_expires_at: datetime | None,
) -> dict[str, Any]:
    if has_price and priority_index > 1:
        return {
            "status": "queued",
            "publishedAt": None,
            "deadlineAt": None,
            "queuedReason": "waiting_backend_round_robin_decision",
        }
    return {
        "status": "published",
        "publishedAt": now,
        "deadlineAt": None if has_price else quote_expires_at,
        "queuedReason": None,
    }
