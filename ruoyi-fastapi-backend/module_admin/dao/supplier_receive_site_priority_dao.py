from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.receive_site_do import ReceiveSite
from module_admin.entity.do.supplier_receive_site_priority_do import SupplierReceiveSitePriority
from module_admin.entity.vo.receive_site_vo import (
    SupplierReceiveSitePriorityModel,
    SupplierReceiveSitePriorityPageQueryModel,
)
from utils.page_util import PageUtil


class SupplierReceiveSitePriorityDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, priority_id: int) -> SupplierReceiveSitePriority | None:
        return (
            await db.execute(select(SupplierReceiveSitePriority).where(SupplierReceiveSitePriority.id == priority_id))
        ).scalars().first()

    @classmethod
    async def get_by_supplier_and_site(
        cls, db: AsyncSession, supplier_id: int, receive_site_id: int
    ) -> SupplierReceiveSitePriority | None:
        return (
            await db.execute(
                select(SupplierReceiveSitePriority).where(
                    SupplierReceiveSitePriority.supplier_id == supplier_id,
                    SupplierReceiveSitePriority.receive_site_id == receive_site_id,
                    SupplierReceiveSitePriority.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def list_by_receive_site_and_suppliers(
        cls, db: AsyncSession, receive_site_id: int, supplier_ids: list[int] | set[int]
    ) -> list[SupplierReceiveSitePriority]:
        normalized_ids = [int(item) for item in supplier_ids if item is not None]
        if not normalized_ids:
            return []
        rows = await db.execute(
            select(SupplierReceiveSitePriority).where(
                SupplierReceiveSitePriority.receive_site_id == int(receive_site_id),
                SupplierReceiveSitePriority.supplier_id.in_(normalized_ids),
                SupplierReceiveSitePriority.is_deleted == 0,
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def get_priority_list(
        cls, db: AsyncSession, query_object: SupplierReceiveSitePriorityPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(
                SupplierReceiveSitePriority.id,
                SupplierReceiveSitePriority.supplier_id,
                SupplierReceiveSitePriority.receive_site_id,
                SupplierReceiveSitePriority.priority_level,
                SupplierReceiveSitePriority.priority_type,
                SupplierReceiveSitePriority.remark,
                SupplierReceiveSitePriority.created_at,
                SupplierReceiveSitePriority.updated_at,
                SupplierReceiveSitePriority.is_deleted,
                SupplierReceiveSitePriority.created_by,
                SupplierReceiveSitePriority.updated_by,
                ReceiveSite.site_name.label('receive_site_name'),
                Partner.partner_name.label('supplier_name'),
            )
            .outerjoin(ReceiveSite, ReceiveSite.id == SupplierReceiveSitePriority.receive_site_id)
            .outerjoin(Partner, Partner.id == SupplierReceiveSitePriority.supplier_id)
            .where(
                SupplierReceiveSitePriority.supplier_id == query_object.supplier_id
                if query_object.supplier_id is not None
                else True,
                SupplierReceiveSitePriority.receive_site_id == query_object.receive_site_id
                if query_object.receive_site_id is not None
                else True,
                SupplierReceiveSitePriority.priority_type == query_object.priority_type
                if query_object.priority_type
                else True,
                SupplierReceiveSitePriority.is_deleted == 0,
            )
            .order_by(
                SupplierReceiveSitePriority.receive_site_id.asc(),
                SupplierReceiveSitePriority.priority_level.asc(),
                SupplierReceiveSitePriority.id.asc(),
            )
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_priority(
        cls, db: AsyncSession, priority: SupplierReceiveSitePriorityModel
    ) -> SupplierReceiveSitePriority:
        db_priority = SupplierReceiveSitePriority(
            **priority.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_priority)
        await db.flush()
        return db_priority

    @classmethod
    async def edit_priority(cls, db: AsyncSession, priority: dict) -> None:
        await db.execute(
            update(SupplierReceiveSitePriority)
            .where(SupplierReceiveSitePriority.id == priority.get('id'))
            .values(**priority)
        )
