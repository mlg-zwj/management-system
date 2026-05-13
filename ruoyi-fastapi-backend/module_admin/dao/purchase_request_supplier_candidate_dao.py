from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_supplier_candidate_do import (
    PurchaseRequestGroupSupplierCandidate,
    PurchaseRequestSupplierCandidate,
    PurchaseRequestSupplierMatchRule,
)


class PurchaseRequestSupplierCandidateDao:
    @classmethod
    async def list_candidates_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> list[PurchaseRequestSupplierCandidate]:
        rows = await db.execute(
            select(PurchaseRequestSupplierCandidate)
            .where(PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id)
            .order_by(
                PurchaseRequestSupplierCandidate.rank_no.asc().nullslast(),
                PurchaseRequestSupplierCandidate.total_score.desc(),
                PurchaseRequestSupplierCandidate.id.asc(),
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def delete_candidates_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> None:
        await db.execute(
            delete(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id
            )
        )

    @classmethod
    async def delete_candidates_by_detail_ids(cls, db: AsyncSession, request_detail_ids: list[int] | set[int]) -> None:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return
        await db.execute(
            delete(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id.in_(normalized_ids)
            )
        )

    @classmethod
    async def add_candidate(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierCandidate:
        db_obj = PurchaseRequestSupplierCandidate(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def get_candidate_by_detail_partner(
        cls, db: AsyncSession, request_detail_id: int, partner_id: int
    ) -> PurchaseRequestSupplierCandidate | None:
        row = await db.execute(
            select(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id,
                PurchaseRequestSupplierCandidate.partner_id == partner_id,
            )
        )
        return row.scalars().first()

    @classmethod
    async def clear_final_flags_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> None:
        await db.execute(
            update(PurchaseRequestSupplierCandidate)
            .where(PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id)
            .values(is_final=0)
        )

    @classmethod
    async def update_candidate(cls, db: AsyncSession, candidate_id: int, payload: dict) -> None:
        await db.execute(
            update(PurchaseRequestSupplierCandidate)
            .where(PurchaseRequestSupplierCandidate.id == candidate_id)
            .values(**payload)
        )

    @classmethod
    async def list_group_candidates_by_split_group_id(
        cls, db: AsyncSession, split_group_id: int
    ) -> list[PurchaseRequestGroupSupplierCandidate]:
        rows = await db.execute(
            select(PurchaseRequestGroupSupplierCandidate)
            .where(PurchaseRequestGroupSupplierCandidate.split_group_id == int(split_group_id))
            .order_by(
                PurchaseRequestGroupSupplierCandidate.rank_no.asc().nullslast(),
                PurchaseRequestGroupSupplierCandidate.total_score.desc(),
                PurchaseRequestGroupSupplierCandidate.id.asc(),
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def delete_group_candidates_by_split_group_id(cls, db: AsyncSession, split_group_id: int) -> None:
        await db.execute(
            delete(PurchaseRequestGroupSupplierCandidate).where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(split_group_id)
            )
        )

    @classmethod
    async def add_group_candidate(cls, db: AsyncSession, payload: dict) -> PurchaseRequestGroupSupplierCandidate:
        db_obj = PurchaseRequestGroupSupplierCandidate(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def mark_group_candidate_selected(cls, db: AsyncSession, split_group_id: int, partner_id: int) -> None:
        await db.execute(
            update(PurchaseRequestGroupSupplierCandidate)
            .where(PurchaseRequestGroupSupplierCandidate.split_group_id == int(split_group_id))
            .values(status='pending')
        )
        await db.execute(
            update(PurchaseRequestGroupSupplierCandidate)
            .where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(split_group_id),
                PurchaseRequestGroupSupplierCandidate.partner_id == int(partner_id),
            )
            .values(status='selected')
        )

    @classmethod
    async def list_rules(
        cls, db: AsyncSession, material_category: str | None, material_id: int | None
    ) -> list[PurchaseRequestSupplierMatchRule]:
        query = (
            select(PurchaseRequestSupplierMatchRule)
            .where(PurchaseRequestSupplierMatchRule.status == 'active')
            .order_by(
                PurchaseRequestSupplierMatchRule.priority.asc(),
                PurchaseRequestSupplierMatchRule.id.asc(),
            )
        )
        if material_category:
            query = query.where(PurchaseRequestSupplierMatchRule.material_category == material_category)
        if material_id is not None:
            query = query.where(
                (PurchaseRequestSupplierMatchRule.material_id == material_id)
                | (PurchaseRequestSupplierMatchRule.material_id.is_(None))
            )
        rows = await db.execute(query)
        return list(rows.scalars().all())

    @classmethod
    async def get_rule_by_source(
        cls, db: AsyncSession, source_system: str, source_rule_id: int
    ) -> PurchaseRequestSupplierMatchRule | None:
        row = await db.execute(
            select(PurchaseRequestSupplierMatchRule).where(
                PurchaseRequestSupplierMatchRule.source_system == source_system,
                PurchaseRequestSupplierMatchRule.source_rule_id == source_rule_id,
            )
        )
        return row.scalars().first()

    @classmethod
    async def add_rule(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierMatchRule:
        db_obj = PurchaseRequestSupplierMatchRule(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def update_rule(cls, db: AsyncSession, rule_id: int, payload: dict) -> None:
        await db.execute(
            update(PurchaseRequestSupplierMatchRule)
            .where(PurchaseRequestSupplierMatchRule.id == rule_id)
            .values(**payload)
        )
