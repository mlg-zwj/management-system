from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_supplier_decision_do import PurchaseRequestSupplierDecision


class PurchaseRequestSupplierDecisionDao:
    @classmethod
    async def add_decision(cls, db: AsyncSession, payload: dict) -> PurchaseRequestSupplierDecision:
        db_obj = PurchaseRequestSupplierDecision(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def list_by_detail_id(cls, db: AsyncSession, request_detail_id: int) -> list[PurchaseRequestSupplierDecision]:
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
        await db.execute(
            delete(PurchaseRequestSupplierDecision).where(
                PurchaseRequestSupplierDecision.request_detail_id.in_(normalized_ids)
            )
        )
