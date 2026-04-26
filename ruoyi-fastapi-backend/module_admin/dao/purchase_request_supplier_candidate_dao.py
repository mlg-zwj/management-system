from sqlalchemy import delete, select, text, update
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
                    keyword_text TEXT,
                    is_exact SMALLINT DEFAULT 0,
                    start_date DATE,
                    end_date DATE,
                    force_split SMALLINT DEFAULT 0,
                    legacy_category_name VARCHAR(200),
                    source_system VARCHAR(50),
                    source_rule_id BIGINT,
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
                    price_score NUMERIC(10, 2) DEFAULT 0,
                    delivery_score NUMERIC(10, 2) DEFAULT 0,
                    quality_score NUMERIC(10, 2) DEFAULT 0,
                    cooperation_score NUMERIC(10, 2) DEFAULT 0,
                    manual_adjust_score NUMERIC(10, 2) DEFAULT 0,
                    rank_score NUMERIC(10, 2) DEFAULT 0,
                    total_score NUMERIC(10, 2) DEFAULT 0,
                    match_reason VARCHAR(500),
                    source_type VARCHAR(50),
                    rank_no BIGINT,
                    is_final SMALLINT DEFAULT 0,
                    rule_version VARCHAR(50),
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT now(),
                    updated_by BIGINT,
                    updated_at TIMESTAMP
                )
                """
            )
        )
        alter_sql_list = [
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS keyword_text TEXT",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS is_exact SMALLINT DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS start_date DATE",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS end_date DATE",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS force_split SMALLINT DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS legacy_category_name VARCHAR(200)",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS source_system VARCHAR(50)",
            "ALTER TABLE purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS source_rule_id BIGINT",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS price_score NUMERIC(10, 2) DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS delivery_score NUMERIC(10, 2) DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS quality_score NUMERIC(10, 2) DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS cooperation_score NUMERIC(10, 2) DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS manual_adjust_score NUMERIC(10, 2) DEFAULT 0",
            "ALTER TABLE purchase_request_supplier_candidate ADD COLUMN IF NOT EXISTS updated_by BIGINT",
        ]
        for sql in alter_sql_list:
            await db.execute(text(sql))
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
        await db.execute(
            text(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_supplier_match_rule_source
                ON purchase_request_supplier_match_rule (source_system, source_rule_id)
                WHERE source_system IS NOT NULL AND source_rule_id IS NOT NULL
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
    async def delete_candidates_by_detail_ids(cls, db: AsyncSession, request_detail_ids: list[int] | set[int]) -> None:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return
        await cls.ensure_schema(db)
        await db.execute(
            delete(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id.in_(normalized_ids)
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
    async def get_candidate_by_detail_partner(
        cls, db: AsyncSession, request_detail_id: int, partner_id: int
    ) -> PurchaseRequestSupplierCandidate | None:
        await cls.ensure_schema(db)
        row = await db.execute(
            select(PurchaseRequestSupplierCandidate).where(
                PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id,
                PurchaseRequestSupplierCandidate.partner_id == partner_id,
            )
        )
        return row.scalars().first()

    @classmethod
    async def clear_final_flags_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(PurchaseRequestSupplierCandidate)
            .where(PurchaseRequestSupplierCandidate.request_detail_id == request_detail_id)
            .values(is_final=0)
        )

    @classmethod
    async def update_candidate(cls, db: AsyncSession, candidate_id: int, payload: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(PurchaseRequestSupplierCandidate)
            .where(PurchaseRequestSupplierCandidate.id == candidate_id)
            .values(**payload)
        )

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

    @classmethod
    async def get_rule_by_source(
        cls, db: AsyncSession, source_system: str, source_rule_id: int
    ) -> PurchaseRequestSupplierMatchRule | None:
        await cls.ensure_schema(db)
        row = await db.execute(
            select(PurchaseRequestSupplierMatchRule).where(
                PurchaseRequestSupplierMatchRule.source_system == source_system,
                PurchaseRequestSupplierMatchRule.source_rule_id == source_rule_id,
            )
        )
        return row.scalars().first()

    @classmethod
    async def add_rule(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierMatchRule:
        await cls.ensure_schema(db)
        db_obj = PurchaseRequestSupplierMatchRule(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def update_rule(cls, db: AsyncSession, rule_id: int, payload: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(PurchaseRequestSupplierMatchRule)
            .where(PurchaseRequestSupplierMatchRule.id == rule_id)
            .values(**payload)
        )
