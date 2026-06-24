"""采购订单仓储级查询 helper。"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Iterable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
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


async def close_orders_by_business_keys(
    session_factory: Callable[[], AsyncSession],
    keys: Iterable[str],
    *,
    status: str = "cancelled",
    reason: str = "erp_request_deleted",
) -> int:
    normalized_keys = {normalized for key in keys if (normalized := _normalize_key(key))}
    if not normalized_keys:
        return 0

    now = datetime.now(UTC)
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementPurchaseOrder).where(
                or_(
                    func.lower(ProcurementPurchaseOrder.request_key).in_(normalized_keys),
                    func.lower(ProcurementPurchaseOrder.external_order_id).in_(normalized_keys),
                    func.lower(ProcurementPurchaseOrder.order_no).in_(normalized_keys),
                    func.lower(ProcurementPurchaseOrder.request_no).in_(normalized_keys),
                ),
            )
        )
        orders = list(result.scalars().all())
        if not orders:
            return 0
        changed = 0
        for order in orders:
            order_changed = False
            if order.status != status or order.closed_at is None or order.closed_reason != reason:
                order.status = status
                order.closed_at = now
                order.closed_reason = reason
                order_changed = True
            for assignment in await assignments_for_order(session, order.id):
                if (
                    assignment.status != status
                    or assignment.closed_at is None
                    or assignment.closed_reason != reason
                ):
                    assignment.status = status
                    assignment.closed_at = now
                    assignment.closed_reason = reason
                    order_changed = True
            if order_changed:
                changed += 1
        await session.commit()
        return changed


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


def _normalize_key(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text.lower() if text else None
