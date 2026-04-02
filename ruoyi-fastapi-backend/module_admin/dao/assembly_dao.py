from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.assembly_do import Assembly
from module_admin.entity.vo.assembly_vo import AssemblyModel, AssemblyPageQueryModel
from utils.page_util import PageUtil


class AssemblyDao:
    """
    组装管理模块数据库操作层
    """

    @classmethod
    async def get_assembly_by_id(cls, db: AsyncSession, assembly_id: int) -> Assembly | None:
        """
        根据组装id获取组装详细信息
        """
        assembly_info = (await db.execute(select(Assembly).where(Assembly.id == assembly_id))).scalars().first()
        return assembly_info

    @classmethod
    async def get_active_assembly_by_mold_id(cls, db: AsyncSession, mold_id: int) -> Assembly | None:
        query = select(Assembly).where(
            Assembly.mold_id == mold_id,
            Assembly.is_deleted == 0,
            Assembly.status.in_([0, 1]),
        )
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def count_today_assemblies(cls, db: AsyncSession, date_prefix: str) -> int:
        result = await db.execute(
            select(func.count('*')).where(Assembly.assembly_no.like(f'AS{date_prefix}%'))
        )
        return result.scalar() or 0

    @classmethod
    async def get_assembly_list(
        cls, db: AsyncSession, query_object: AssemblyPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取组装列表信息
        """
        query = (
            select(Assembly)
            .where(
                Assembly.assembly_no.like(f'%{query_object.assembly_no}%') if query_object.assembly_no else True,
                Assembly.assembly_name.like(f'%{query_object.assembly_name}%') if query_object.assembly_name else True,
                Assembly.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                Assembly.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                Assembly.status == query_object.status if query_object.status is not None else True,
                Assembly.is_deleted == 0,
            )
            .order_by(Assembly.id.desc())
            .distinct()
        )
        assembly_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return assembly_list

    @classmethod
    async def add_assembly_dao(cls, db: AsyncSession, assembly: AssemblyModel) -> Assembly:
        """
        新增组装数据库操作
        """
        db_assembly = Assembly(**assembly.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_assembly)
        await db.flush()
        return db_assembly

    @classmethod
    async def edit_assembly_dao(cls, db: AsyncSession, assembly: dict) -> None:
        """
        编辑组装数据库操作
        """
        await db.execute(update(Assembly).where(Assembly.id == assembly.get('id')).values(**assembly))

    @classmethod
    async def delete_assembly_dao(cls, db: AsyncSession, assembly_ids: list[int]) -> None:
        """
        删除组装数据库操作
        """
        await db.execute(delete(Assembly).where(Assembly.id.in_(assembly_ids)))
