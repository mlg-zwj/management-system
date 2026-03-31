from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.unit_do import Unit
from module_admin.entity.vo.unit_vo import UnitModel, UnitPageQueryModel
from utils.page_util import PageUtil


class UnitDao:
    """
    往来单位数据库操作层
    """

    @classmethod
    async def get_unit_by_id(cls, db: AsyncSession, unit_id: int) -> Unit | None:
        """
        通过ID获取单位
        """
        unit_info = (await db.execute(select(Unit).where(Unit.id == unit_id))).scalars().first()
        return unit_info

    @classmethod
    async def get_unit_list(
        cls, db: AsyncSession, query_object: UnitPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        获取单位列表
        """
        query = (
            select(Unit)
            .where(
                Unit.unit_code.like(f'%{query_object.unit_code}%') if query_object.unit_code else True,
                Unit.unit_name.like(f'%{query_object.unit_name}%') if query_object.unit_name else True,
                Unit.unit_type == query_object.unit_type if query_object.unit_type is not None else True,
                Unit.status == query_object.status if query_object.status else True,
                Unit.contact_name.like(f'%{query_object.contact_name}%') if query_object.contact_name else True,
                Unit.contact_phone.like(f'%{query_object.contact_phone}%') if query_object.contact_phone else True,
                Unit.is_deleted == 0,
            )
            .order_by(Unit.id.desc())
            .distinct()
        )
        unit_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return unit_list

    @classmethod
    async def add_unit_dao(cls, db: AsyncSession, unit: UnitModel) -> Unit:
        """
        新增单位
        """
        db_unit = Unit(**unit.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_unit)
        await db.flush()
        return db_unit

    @classmethod
    async def edit_unit_dao(cls, db: AsyncSession, unit: dict) -> None:
        """
        修改单位
        """
        await db.execute(update(Unit).where(Unit.id == unit.get('id')).values(**unit))

    @classmethod
    async def delete_unit_dao(cls, db: AsyncSession, unit_ids: list[int]) -> None:
        """
        逻辑删除单位
        """
        await db.execute(update(Unit).where(Unit.id.in_(unit_ids)).values(is_deleted=1))
