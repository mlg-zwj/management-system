"""采购订单仓储级查询 helper。"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder

UTC = timezone.utc
AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
NextQueuedSupplier = Callable[
    [AsyncSession, UUID],
    Awaitable[ProcurementOrderSupplier | None],
]


async def get_order_by_request_key(
    session: AsyncSession,
    request_key: str,
) -> ProcurementPurchaseOrder | None:
    result = await session.execute(
        select(ProcurementPurchaseOrder).where(ProcurementPurchaseOrder.request_key == request_key)
    )
    return result.scalar_one_or_none()


async def assignments_for_order(
    session: AsyncSession,
    order_id: UUID,
) -> list[ProcurementOrderSupplier]:
    result = await session.execute(
        select(ProcurementOrderSupplier).where(
            ProcurementOrderSupplier.purchase_order_id == order_id
        )
    )
    return list(result.scalars().all())


async def next_queued_supplier(
    session: AsyncSession,
    order_id: UUID,
) -> ProcurementOrderSupplier | None:
    result = await session.execute(
        select(ProcurementOrderSupplier).where(
            ProcurementOrderSupplier.purchase_order_id == order_id,
            ProcurementOrderSupplier.status == "queued",
        )
    )
    queued = list(result.scalars().all())
    if not queued:
        return None
    queued.sort(
        key=lambda item: (
            _int_or_none(_dict(item.payload).get("supplierPriorityIndex")) or 10_000,
            item.created_at or datetime.min.replace(tzinfo=UTC),
        )
    )
    return queued[0]


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None
