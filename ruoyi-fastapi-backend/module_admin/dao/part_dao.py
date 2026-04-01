from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_vo import PartModel, PartPageQueryModel
from utils.page_util import PageUtil


class PartDao:
    """
    零件管理模块数据库操作层
    """

    @classmethod
    async def get_part_by_id(cls, db: AsyncSession, part_id: int) -> Part | None:
        """
        根据零件id获取零件详细信息
        """
        part_info = (await db.execute(select(Part).where(Part.id == part_id))).scalars().first()
        return part_info

    @classmethod
    async def get_part_by_part_no(cls, db: AsyncSession, part_no: str) -> Part | None:
        """
        根据零件编号获取零件信息
        """
        if not part_no:
            return None
        return (
            await db.execute(select(Part).where(Part.part_no == part_no, Part.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def get_part_list_by_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[Part]:
        """
        根据零件ID列表获取零件信息
        """
        if not part_ids:
            return []
        part_list = (
            await db.execute(select(Part).where(Part.id.in_(part_ids), Part.is_deleted == 0))
        ).scalars().all()
        return list(part_list)

    @classmethod
    async def get_part_list(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取零件列表信息
        """
        query = (
            select(Part)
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
        part_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return part_list

    @classmethod
    async def add_part_dao(cls, db: AsyncSession, part: PartModel) -> Part:
        """
        新增零件数据库操作
        """
        db_part = Part(**part.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_part)
        await db.flush()
        return db_part

    @classmethod
    async def edit_part_dao(cls, db: AsyncSession, part: dict) -> None:
        """
        编辑零件数据库操作
        """
        await db.execute(update(Part).where(Part.id == part.get('id')).values(**part))

    @classmethod
    async def delete_part_dao(cls, db: AsyncSession, part_ids: list[int]) -> None:
        """
        删除零件数据库操作
        """
        await db.execute(update(Part).where(Part.id.in_(part_ids)).values(is_deleted=1))

    @classmethod
    async def delete_parts_by_mold_ids_hard(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        if not mold_ids:
            return
        await db.execute(delete(Part).where(Part.mold_id.in_(mold_ids)))
