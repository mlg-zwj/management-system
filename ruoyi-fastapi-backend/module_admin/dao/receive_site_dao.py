from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.receive_site_do import ReceiveSite
from module_admin.entity.vo.receive_site_vo import ReceiveSiteModel, ReceiveSitePageQueryModel
from utils.page_util import PageUtil


class ReceiveSiteDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, site_id: int) -> ReceiveSite | None:
        return (await db.execute(select(ReceiveSite).where(ReceiveSite.id == site_id))).scalars().first()

    @classmethod
    async def list_by_ids(cls, db: AsyncSession, site_ids: list[int] | set[int]) -> list[ReceiveSite]:
        normalized_ids = [int(item) for item in site_ids if item is not None]
        if not normalized_ids:
            return []
        rows = await db.execute(
            select(ReceiveSite).where(
                ReceiveSite.id.in_(normalized_ids),
                ReceiveSite.is_deleted == 0,
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def list_by_type_status(
        cls,
        db: AsyncSession,
        *,
        site_type: str | None = None,
        status: str | None = None,
    ) -> list[ReceiveSite]:
        rows = await db.execute(
            select(ReceiveSite).where(
                ReceiveSite.site_type == site_type if site_type else True,
                ReceiveSite.status == status if status else True,
                ReceiveSite.is_deleted == 0,
            )
            .order_by(ReceiveSite.id.desc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def get_by_site_code(cls, db: AsyncSession, site_code: str) -> ReceiveSite | None:
        return (
            await db.execute(
                select(ReceiveSite).where(
                    ReceiveSite.site_code == site_code,
                    ReceiveSite.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_receive_site_list(
        cls, db: AsyncSession, query_object: ReceiveSitePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(ReceiveSite)
            .where(
                ReceiveSite.site_code.like(f'%{query_object.site_code}%') if query_object.site_code else True,
                ReceiveSite.site_name.like(f'%{query_object.site_name}%') if query_object.site_name else True,
                ReceiveSite.site_type == query_object.site_type if query_object.site_type else True,
                ReceiveSite.status == query_object.status if query_object.status else True,
                ReceiveSite.is_deleted == 0,
            )
            .order_by(ReceiveSite.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_receive_site(cls, db: AsyncSession, site: ReceiveSiteModel) -> ReceiveSite:
        db_site = ReceiveSite(**site.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_site)
        await db.flush()
        return db_site

    @classmethod
    async def edit_receive_site(cls, db: AsyncSession, site: dict) -> None:
        await db.execute(update(ReceiveSite).where(ReceiveSite.id == site.get('id')).values(**site))
