from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.supplier_process_confirm_do import SupplierProcessConfirm
from module_admin.entity.vo.supplier_process_confirm_vo import (
    SupplierProcessConfirmModel,
    SupplierProcessConfirmPageQueryModel,
)
from utils.page_util import PageUtil


class SupplierProcessConfirmDao:
    """Data access for supplier processing-state confirmation."""

    @classmethod
    async def get_by_id(cls, db: AsyncSession, confirm_id: int) -> SupplierProcessConfirm | None:
        result = await db.execute(
            select(SupplierProcessConfirm).where(
                SupplierProcessConfirm.id == int(confirm_id),
                SupplierProcessConfirm.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_by_confirm_no(cls, db: AsyncSession, confirm_no: str) -> SupplierProcessConfirm | None:
        result = await db.execute(
            select(SupplierProcessConfirm).where(
                SupplierProcessConfirm.confirm_no == confirm_no,
                SupplierProcessConfirm.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_pending_by_source_operation(
        cls,
        db: AsyncSession,
        source_type: str,
        source_id: int,
        operation_type: str,
    ) -> SupplierProcessConfirm | None:
        result = await db.execute(
            select(SupplierProcessConfirm).where(
                SupplierProcessConfirm.source_type == source_type,
                SupplierProcessConfirm.source_id == int(source_id),
                SupplierProcessConfirm.operation_type == operation_type,
                SupplierProcessConfirm.confirm_status == 'pending',
                SupplierProcessConfirm.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_pending_by_sources(
        cls,
        db: AsyncSession,
        source_type: str,
        source_ids: list[int],
        operation_type: str | None = None,
    ) -> list[SupplierProcessConfirm]:
        normalized_ids = sorted({int(item) for item in source_ids if item is not None})
        if not normalized_ids:
            return []
        result = await db.execute(
            select(SupplierProcessConfirm)
            .where(
                SupplierProcessConfirm.source_type == source_type,
                SupplierProcessConfirm.source_id.in_(normalized_ids),
                SupplierProcessConfirm.operation_type == operation_type if operation_type else True,
                SupplierProcessConfirm.confirm_status == 'pending',
                SupplierProcessConfirm.is_deleted == 0,
            )
            .order_by(SupplierProcessConfirm.id.desc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_latest_by_sources(
        cls,
        db: AsyncSession,
        source_type: str,
        source_ids: list[int],
        operation_type: str | None = None,
    ) -> list[SupplierProcessConfirm]:
        normalized_ids = sorted({int(item) for item in source_ids if item is not None})
        if not normalized_ids:
            return []
        result = await db.execute(
            select(SupplierProcessConfirm)
            .where(
                SupplierProcessConfirm.source_type == source_type,
                SupplierProcessConfirm.source_id.in_(normalized_ids),
                SupplierProcessConfirm.operation_type == operation_type if operation_type else True,
                SupplierProcessConfirm.is_deleted == 0,
            )
            .order_by(SupplierProcessConfirm.source_id.asc(), SupplierProcessConfirm.id.desc())
        )
        latest_map: dict[int, SupplierProcessConfirm] = {}
        for confirm in result.scalars().all():
            source_id = int(confirm.source_id or 0)
            if source_id and source_id not in latest_map:
                latest_map[source_id] = confirm
        return list(latest_map.values())

    @classmethod
    async def get_latest_by_source_operation(
        cls,
        db: AsyncSession,
        source_type: str,
        source_id: int,
        operation_type: str | None = None,
    ) -> SupplierProcessConfirm | None:
        result = await db.execute(
            select(SupplierProcessConfirm)
            .where(
                SupplierProcessConfirm.source_type == source_type,
                SupplierProcessConfirm.source_id == int(source_id),
                SupplierProcessConfirm.operation_type == operation_type if operation_type else True,
                SupplierProcessConfirm.is_deleted == 0,
            )
            .order_by(SupplierProcessConfirm.id.desc())
        )
        return result.scalars().first()

    @classmethod
    async def get_list(
        cls,
        db: AsyncSession,
        query_object: SupplierProcessConfirmPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(SupplierProcessConfirm)
            .where(
                SupplierProcessConfirm.confirm_no.like(f'%{query_object.confirm_no}%')
                if query_object.confirm_no
                else True,
                SupplierProcessConfirm.source_type == query_object.source_type
                if query_object.source_type
                else True,
                SupplierProcessConfirm.source_id == query_object.source_id
                if query_object.source_id is not None
                else True,
                SupplierProcessConfirm.source_no.like(f'%{query_object.source_no}%')
                if query_object.source_no
                else True,
                SupplierProcessConfirm.operation_type == query_object.operation_type
                if query_object.operation_type
                else True,
                SupplierProcessConfirm.supplier_id == query_object.supplier_id
                if query_object.supplier_id is not None
                else True,
                SupplierProcessConfirm.confirm_status == query_object.confirm_status
                if query_object.confirm_status
                else True,
                SupplierProcessConfirm.processed_result == query_object.processed_result
                if query_object.processed_result
                else True,
                SupplierProcessConfirm.is_deleted == 0,
            )
            .order_by(SupplierProcessConfirm.id.desc())
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, confirm: SupplierProcessConfirmModel) -> SupplierProcessConfirm:
        db_confirm = SupplierProcessConfirm(
            **confirm.model_dump(exclude={'id', 'create_time', 'update_time'}, exclude_none=True)
        )
        db.add(db_confirm)
        await db.flush()
        return db_confirm

    @classmethod
    async def edit(cls, db: AsyncSession, confirm: dict) -> None:
        await db.execute(
            update(SupplierProcessConfirm)
            .where(SupplierProcessConfirm.id == int(confirm.get('id')))
            .values(**confirm)
        )

    @classmethod
    async def count_today(cls, db: AsyncSession, prefix: str) -> int:
        return int(
            await db.scalar(
                select(func.count()).where(SupplierProcessConfirm.confirm_no.like(f'{prefix}%'))
            )
            or 0
        )
