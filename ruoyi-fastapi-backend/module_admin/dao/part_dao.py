from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.part_nc_requirement_do import PartNcRequirement
from module_admin.entity.vo.part_vo import PartModel, PartPageQueryModel
from utils.page_util import PageUtil


class PartDao:
    """
    Part data access layer.
    """

    @classmethod
    def _build_nc_requirement_summary_subquery(cls):
        return (
            select(
                PartNcRequirement.part_id.label('part_id'),
                func.count(PartNcRequirement.id).label('nc_requirement_count'),
                func.string_agg(PartNcRequirement.requirement_code, ',').label('nc_requirement_codes'),
            )
            .where(PartNcRequirement.is_deleted == 0)
            .group_by(PartNcRequirement.part_id)
            .subquery()
        )

    @classmethod
    async def get_part_by_id(cls, db: AsyncSession, part_id: int) -> Part | None:
        return (await db.execute(select(Part).where(Part.id == part_id))).scalars().first()

    @classmethod
    async def get_part_by_part_no(cls, db: AsyncSession, part_no: str) -> Part | None:
        if not part_no:
            return None
        return (await db.execute(select(Part).where(Part.part_no == part_no, Part.is_deleted == 0))).scalars().first()

    @classmethod
    async def get_part_by_part_no_any(cls, db: AsyncSession, part_no: str) -> Part | None:
        if not part_no:
            return None
        return (await db.execute(select(Part).where(Part.part_no == part_no).order_by(Part.id.desc()))).scalars().first()

    @classmethod
    async def get_part_list_by_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[Part]:
        if not part_ids:
            return []
        result = await db.execute(select(Part).where(Part.id.in_(part_ids), Part.is_deleted == 0))
        return list(result.scalars().all())

    @classmethod
    async def get_part_list_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[Part]:
        if mold_id is None:
            return []
        result = await db.execute(
            select(Part).where(Part.mold_id == mold_id, Part.is_deleted == 0).order_by(Part.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_parts_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Part]:
        if not mold_ids:
            return []
        result = await db.execute(
            select(Part).where(Part.mold_id.in_(mold_ids), Part.is_deleted == 0).order_by(Part.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_part_list(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        nc_summary_subquery = cls._build_nc_requirement_summary_subquery()
        part_columns = [getattr(Part, column.name) for column in Part.__table__.columns]
        query = (
            select(
                *part_columns,
                nc_summary_subquery.c.nc_requirement_count,
                nc_summary_subquery.c.nc_requirement_codes,
            )
            .outerjoin(nc_summary_subquery, nc_summary_subquery.c.part_id == Part.id)
            .where(
                Part.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                Part.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                Part.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                Part.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                Part.category.like(f'%{query_object.category}%') if query_object.category else True,
                Part.is_deleted == 0,
            )
            .order_by(Part.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_part_dao(cls, db: AsyncSession, part: PartModel) -> Part:
        db_part = Part(**part.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_part)
        await db.flush()
        return db_part

    @classmethod
    async def edit_part_dao(cls, db: AsyncSession, part: dict) -> None:
        await db.execute(update(Part).where(Part.id == part.get('id')).values(**part))

    @classmethod
    async def delete_part_dao(cls, db: AsyncSession, part_ids: list[int]) -> None:
        await db.execute(update(Part).where(Part.id.in_(part_ids)).values(is_deleted=1))

    @classmethod
    async def delete_parts_by_mold_ids_hard(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        if not mold_ids:
            return
        await db.execute(delete(Part).where(Part.mold_id.in_(mold_ids)))
