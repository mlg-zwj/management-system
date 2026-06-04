from __future__ import annotations

from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision


class PurchaseRequestDetailScrapDecisionDao:
    @classmethod
    async def get_active_by_detail_id(
        cls, db: AsyncSession, request_detail_id: int
    ) -> PurchaseRequestDetailScrapDecision | None:
        result = await db.execute(
            select(PurchaseRequestDetailScrapDecision)
            .where(
                PurchaseRequestDetailScrapDecision.request_detail_id == request_detail_id,
                PurchaseRequestDetailScrapDecision.status == 'active',
            )
            .order_by(PurchaseRequestDetailScrapDecision.id.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def get_active_by_detail_ids(
        cls, db: AsyncSession, request_detail_ids: list[int]
    ) -> list[PurchaseRequestDetailScrapDecision]:
        if not request_detail_ids:
            return []
        result = await db.execute(
            select(PurchaseRequestDetailScrapDecision)
            .where(
                PurchaseRequestDetailScrapDecision.request_detail_id.in_(request_detail_ids),
                PurchaseRequestDetailScrapDecision.status == 'active',
            )
            .order_by(PurchaseRequestDetailScrapDecision.id.desc())
        )
        latest_map: dict[int, PurchaseRequestDetailScrapDecision] = {}
        for row in result.scalars().all():
            detail_id = int(row.request_detail_id)
            if detail_id not in latest_map:
                latest_map[detail_id] = row
        return list(latest_map.values())

    @classmethod
    async def get_latest_by_detail_ids(
        cls, db: AsyncSession, request_detail_ids: list[int]
    ) -> list[PurchaseRequestDetailScrapDecision]:
        if not request_detail_ids:
            return []
        result = await db.execute(
            select(PurchaseRequestDetailScrapDecision)
            .where(PurchaseRequestDetailScrapDecision.request_detail_id.in_(request_detail_ids))
            .order_by(PurchaseRequestDetailScrapDecision.id.desc())
        )
        latest_map: dict[int, PurchaseRequestDetailScrapDecision] = {}
        for row in result.scalars().all():
            detail_id = int(row.request_detail_id)
            if detail_id not in latest_map:
                latest_map[detail_id] = row
        return list(latest_map.values())

    @classmethod
    async def add(cls, db: AsyncSession, entity: PurchaseRequestDetailScrapDecision) -> PurchaseRequestDetailScrapDecision:
        db.add(entity)
        await db.flush()
        return entity

    @classmethod
    async def update_values(cls, db: AsyncSession, decision_id: int, payload: dict[str, Any]) -> None:
        await db.execute(
            update(PurchaseRequestDetailScrapDecision)
            .where(PurchaseRequestDetailScrapDecision.id == decision_id)
            .values(**payload)
        )
