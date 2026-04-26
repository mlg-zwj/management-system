from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_supplier_decision_do import PurchaseRequestSupplierDecision


class PurchaseRequestSupplierDecisionDao:
    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_request_supplier_decision (
                    id BIGSERIAL PRIMARY KEY,
                    request_id BIGINT,
                    request_detail_id BIGINT NOT NULL,
                    candidate_id BIGINT,
                    partner_id BIGINT NOT NULL,
                    partner_name VARCHAR(200),
                    decision_type VARCHAR(50),
                    supplier_source VARCHAR(50),
                    source_type VARCHAR(100),
                    rank_no BIGINT,
                    match_score NUMERIC(10, 2) DEFAULT 0,
                    rank_score NUMERIC(10, 2) DEFAULT 0,
                    total_score NUMERIC(10, 2) DEFAULT 0,
                    decision_remark TEXT,
                    confirmed_by BIGINT,
                    confirmed_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT now()
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_decision_detail_id
                ON purchase_request_supplier_decision (request_detail_id, id DESC)
                """
            )
        )

    @classmethod
    async def add_decision(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierDecision:
        await cls.ensure_schema(db)
        db_obj = PurchaseRequestSupplierDecision(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def list_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> list[PurchaseRequestSupplierDecision]:
        await cls.ensure_schema(db)
        rows = await db.execute(
            select(PurchaseRequestSupplierDecision)
            .where(PurchaseRequestSupplierDecision.request_detail_id == request_detail_id)
            .order_by(PurchaseRequestSupplierDecision.id.desc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def delete_by_detail_ids(cls, db: AsyncSession, request_detail_ids: list[int] | set[int]) -> None:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return
        await cls.ensure_schema(db)
        await db.execute(
            delete(PurchaseRequestSupplierDecision).where(
                PurchaseRequestSupplierDecision.request_detail_id.in_(normalized_ids)
            )
        )
