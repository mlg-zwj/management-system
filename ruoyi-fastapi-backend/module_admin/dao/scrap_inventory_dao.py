from __future__ import annotations

from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.scrap_inventory_do import ScrapInventory
from module_admin.entity.vo.scrap_inventory_vo import ScrapInventoryQueryModel
from utils.page_util import PageUtil


class ScrapInventoryDao:
    @classmethod
    async def get_list(
        cls, db: AsyncSession, query: ScrapInventoryQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        statement = (
            select(ScrapInventory)
            .where(
                ScrapInventory.is_deleted == 0,
                ScrapInventory.scrap_no.like(f'%{query.scrap_no}%') if query.scrap_no else True,
                ScrapInventory.scrap_category == query.scrap_category if query.scrap_category else True,
                ScrapInventory.material_category == query.material_category if query.material_category else True,
                ScrapInventory.material_no.like(f'%{query.material_no}%') if query.material_no else True,
                ScrapInventory.material_name.like(f'%{query.material_name}%') if query.material_name else True,
                ScrapInventory.material_mark.like(f'%{query.material_mark}%') if query.material_mark else True,
                (
                    or_(
                        ScrapInventory.material_no.like(f'%{query.material_keyword}%'),
                        ScrapInventory.material_name.like(f'%{query.material_keyword}%'),
                        ScrapInventory.material_mark.like(f'%{query.material_keyword}%'),
                    )
                    if query.material_keyword
                    else True
                ),
                ScrapInventory.specification.like(f'%{query.specification}%') if query.specification else True,
                ScrapInventory.warehouse.like(f'%{query.warehouse}%') if query.warehouse else True,
                ScrapInventory.status == query.status if query.status else True,
            )
            .order_by(ScrapInventory.id.desc())
        )
        return await PageUtil.paginate(db, statement, query.page_num, query.page_size, is_page)

    @classmethod
    async def get_by_id(cls, db: AsyncSession, scrap_id: int) -> ScrapInventory | None:
        result = await db.execute(
            select(ScrapInventory).where(ScrapInventory.id == scrap_id, ScrapInventory.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_by_id_for_update(cls, db: AsyncSession, scrap_id: int) -> ScrapInventory | None:
        result = await db.execute(
            select(ScrapInventory)
            .where(ScrapInventory.id == scrap_id, ScrapInventory.is_deleted == 0)
            .with_for_update()
        )
        return result.scalars().first()

    @classmethod
    async def get_latest_scrap_no_by_prefix(cls, db: AsyncSession, prefix: str) -> str | None:
        result = await db.execute(
            select(ScrapInventory.scrap_no)
            .where(ScrapInventory.scrap_no.like(f'{prefix}%'))
            .order_by(ScrapInventory.scrap_no.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def add(cls, db: AsyncSession, entity: ScrapInventory) -> ScrapInventory:
        db.add(entity)
        await db.flush()
        return entity

    @classmethod
    async def edit(cls, db: AsyncSession, scrap_id: int, payload: dict[str, Any]) -> None:
        await db.execute(update(ScrapInventory).where(ScrapInventory.id == scrap_id).values(**payload))

    @classmethod
    async def soft_delete(cls, db: AsyncSession, scrap_ids: list[int], payload: dict[str, Any]) -> None:
        await db.execute(
            update(ScrapInventory)
            .where(ScrapInventory.id.in_(scrap_ids), ScrapInventory.is_deleted == 0)
            .values(**payload)
        )

    @classmethod
    async def count_active_by_ids(cls, db: AsyncSession, scrap_ids: list[int]) -> int:
        result = await db.execute(
            select(func.count(ScrapInventory.id)).where(
                ScrapInventory.id.in_(scrap_ids),
                ScrapInventory.is_deleted == 0,
            )
        )
        return int(result.scalar_one() or 0)
