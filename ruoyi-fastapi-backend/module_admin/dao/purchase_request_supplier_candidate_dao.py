from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_supplier_candidate_do import (
    PurchaseRequestSupplierCandidate,
    PurchaseRequestSupplierMatchRule,
)


class PurchaseRequestSupplierCandidateDao:
    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_request_supplier_match_rule (
                    id BIGSERIAL PRIMARY KEY,
                    material_category VARCHAR(50),
                    material_id BIGINT,
                    supplier_id BIGINT NOT NULL,
                    supplier_name VARCHAR(200),
                    priority BIGINT DEFAULT 100,
                    status VARCHAR(20) DEFAULT 'active',
                    remark VARCHAR(500),
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT now(),
                    updated_by BIGINT,
                    updated_at TIMESTAMP
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_request_supplier_candidate (
                    id BIGSERIAL PRIMARY KEY,
                    request_id BIGINT,
                    request_detail_id BIGINT NOT NULL,
                    material_id BIGINT,
                    material_category VARCHAR(50),
                    partner_id BIGINT NOT NULL,
                    partner_name VARCHAR(200),
                    match_score NUMERIC(10, 2) DEFAULT 0,
                    rank_score NUMERIC(10, 2) DEFAULT 0,
                    total_score NUMERIC(10, 2) DEFAULT 0,
                    match_reason VARCHAR(500),
                    source_type VARCHAR(50),
                    rank_no BIGINT,
                    is_final SMALLINT DEFAULT 0,
                    rule_version VARCHAR(50),
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT now(),
                    updated_at TIMESTAMP
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_supplier_candidate_detail_partner
                ON purchase_request_supplier_candidate (request_detail_id, partner_id)
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_candidate_detail_id
                ON purchase_request_supplier_candidate (request_detail_id)
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_match_rule_category
                ON purchase_request_supplier_match_rule (material_category)
                """
            )
        )

    @classmethod
    async def list_candidates_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> list[PurchaseRequestSupplierCandidate]:
        await cls.ensure_schema(db)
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
        await cls.ensure_schema(db)
        await db.execute(
            delete(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id
            )
        )

    @classmethod
    async def add_candidate(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierCandidate:
        await cls.ensure_schema(db)
        db_obj = PurchaseRequestSupplierCandidate(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def list_rules(
        cls, db: AsyncSession, material_category: str | None, material_id: int | None
    ) -> list[PurchaseRequestSupplierMatchRule]:
        await cls.ensure_schema(db)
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
