from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_reject_transfer_do import (
    PurchaseRejectTransferTask,
    PurchaseRejectTransferTaskDetail,
)
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from utils.page_util import PageUtil


class PurchaseRejectTransferDao:
    @classmethod
    async def get_task_list(cls, db: AsyncSession, query_object, is_page: bool = False) -> PageModel | list[PurchaseRejectTransferTask]:
        conditions = [PurchaseRejectTransferTask.is_deleted == 0]
        if getattr(query_object, 'status', None):
            conditions.append(PurchaseRejectTransferTask.status == query_object.status)
        if getattr(query_object, 'source_order_no', None):
            conditions.append(PurchaseRejectTransferTask.source_order_no.like(f"%{query_object.source_order_no}%"))
        if getattr(query_object, 'rejected_supplier_id', None) is not None:
            conditions.append(PurchaseRejectTransferTask.rejected_supplier_id == int(query_object.rejected_supplier_id))
        query = (
            select(PurchaseRejectTransferTask)
            .where(*conditions)
            .order_by(PurchaseRejectTransferTask.created_at.desc(), PurchaseRejectTransferTask.id.desc())
        )
        if is_page:
            return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, True)
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def add_task(cls, db: AsyncSession, payload: dict) -> PurchaseRejectTransferTask:
        db_obj = PurchaseRejectTransferTask(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def add_task_detail(cls, db: AsyncSession, payload: dict) -> PurchaseRejectTransferTaskDetail:
        db_obj = PurchaseRejectTransferTaskDetail(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def get_task_by_id(cls, db: AsyncSession, task_id: int) -> PurchaseRejectTransferTask | None:
        row = await db.execute(
            select(PurchaseRejectTransferTask).where(
                PurchaseRejectTransferTask.id == int(task_id),
                PurchaseRejectTransferTask.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_task_details(cls, db: AsyncSession, task_id: int) -> list[PurchaseRejectTransferTaskDetail]:
        row = await db.execute(
            select(PurchaseRejectTransferTaskDetail)
            .where(PurchaseRejectTransferTaskDetail.task_id == int(task_id))
            .order_by(PurchaseRejectTransferTaskDetail.id.asc())
        )
        return list(row.scalars().all())

    @classmethod
    async def update_task(cls, db: AsyncSession, task_id: int, payload: dict) -> None:
        await db.execute(
            update(PurchaseRejectTransferTask)
            .where(PurchaseRejectTransferTask.id == int(task_id))
            .values(**payload)
        )

    @classmethod
    async def update_task_detail(cls, db: AsyncSession, detail_id: int, payload: dict) -> None:
        await db.execute(
            update(PurchaseRejectTransferTaskDetail)
            .where(PurchaseRejectTransferTaskDetail.id == int(detail_id))
            .values(**payload)
        )

    @classmethod
    async def get_open_task_by_source_order(cls, db: AsyncSession, order_id: int) -> PurchaseRejectTransferTask | None:
        row = await db.execute(
            select(PurchaseRejectTransferTask).where(
                PurchaseRejectTransferTask.source_order_id == int(order_id),
                PurchaseRejectTransferTask.is_deleted == 0,
                PurchaseRejectTransferTask.status.in_(('pending_transfer', 'manual_required')),
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_next_candidates(
        cls, db: AsyncSession, split_group_id: int, rejected_supplier_id: int
    ) -> list[PurchaseRequestGroupSupplierCandidate]:
        row = await db.execute(
            select(PurchaseRequestGroupSupplierCandidate)
            .where(
                PurchaseRequestGroupSupplierCandidate.split_group_id == int(split_group_id),
                PurchaseRequestGroupSupplierCandidate.partner_id != int(rejected_supplier_id),
                PurchaseRequestGroupSupplierCandidate.status.in_(('pending', 'selected')),
            )
            .order_by(
                PurchaseRequestGroupSupplierCandidate.rank_no.asc(),
                PurchaseRequestGroupSupplierCandidate.total_score.desc(),
            )
        )
        return list(row.scalars().all())
