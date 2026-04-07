from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.vo.design_change_vo import DesignChangeModel, DesignChangePageQueryModel
from utils.page_util import PageUtil


class DesignChangeDao:
    """
    设变管理模块数据库操作层
    """

    @classmethod
    async def get_design_change_by_id(cls, db: AsyncSession, design_change_id: int) -> DesignChange | None:
        """
        根据设变申请id获取详细信息
        """
        design_change_info = (await db.execute(select(DesignChange).where(DesignChange.id == design_change_id))).scalars().first()
        return design_change_info

    @classmethod
    async def get_design_change_by_change_no(cls, db: AsyncSession, change_no: str) -> DesignChange | None:
        if not change_no:
            return None
        design_change_info = (
            await db.execute(select(DesignChange).where(DesignChange.change_no == change_no, DesignChange.is_deleted == 0))
        ).scalars().first()
        return design_change_info

    @classmethod
    async def get_max_change_no(cls, db: AsyncSession, date_str: str) -> int:
        result = await db.execute(select(func.count('*')).where(DesignChange.change_no.like(f'EC{date_str}%')))
        return result.scalar() or 0

    @classmethod
    async def get_design_change_list(
        cls, db: AsyncSession, query_object: DesignChangePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取设变申请列表信息
        """
        query = (
            select(DesignChange)
            .where(
                DesignChange.change_no.like(f'%{query_object.change_no}%') if query_object.change_no else True,
                DesignChange.change_name.like(f'%{query_object.change_name}%') if query_object.change_name else True,
                DesignChange.project_id == query_object.project_id if query_object.project_id is not None else True,
                DesignChange.package_id == query_object.package_id if query_object.package_id is not None else True,
                DesignChange.contract_id == query_object.contract_id if query_object.contract_id is not None else True,
                DesignChange.change_type == query_object.change_type if query_object.change_type is not None else True,
                DesignChange.status == query_object.status if query_object.status is not None else True,
                DesignChange.is_deleted == 0,
            )
            .order_by(DesignChange.id.desc())
            .distinct()
        )
        design_change_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return design_change_list

    @classmethod
    async def add_design_change_dao(cls, db: AsyncSession, design_change: DesignChangeModel) -> DesignChange:
        """
        新增设变申请数据库操作
        """
        db_design_change = DesignChange(**design_change.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_design_change)
        await db.flush()
        return db_design_change

    @classmethod
    async def edit_design_change_dao(cls, db: AsyncSession, design_change: dict) -> None:
        """
        编辑设变申请数据库操作
        """
        await db.execute(update(DesignChange).where(DesignChange.id == design_change.get('id')).values(**design_change))

    @classmethod
    async def delete_design_change_dao(cls, db: AsyncSession, design_change_ids: list[int]) -> None:
        """
        删除设变申请数据库操作（软删除）
        """
        await db.execute(update(DesignChange).where(DesignChange.id.in_(design_change_ids)).values(is_deleted=1))

    @classmethod
    async def update_design_change_status(cls, db: AsyncSession, design_change_id: int, status: int, **extra_fields) -> None:
        """
        更新设变申请状态
        """
        values = {'status': status}
        values.update(extra_fields)
        await db.execute(update(DesignChange).where(DesignChange.id == design_change_id).values(**values))
