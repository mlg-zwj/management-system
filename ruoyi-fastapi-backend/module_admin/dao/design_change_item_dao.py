from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.design_change_item_do import DesignChangeItem
from module_admin.entity.vo.design_change_item_vo import DesignChangeItemModel, DesignChangeItemPageQueryModel
from utils.page_util import PageUtil


class DesignChangeItemDao:
    """
    设变明细模块数据库操作层
    """

    @classmethod
    async def get_design_change_item_by_id(cls, db: AsyncSession, design_change_item_id: int) -> DesignChangeItem | None:
        """
        根据设变明细id获取详细信息
        """
        design_change_item_info = (await db.execute(select(DesignChangeItem).where(DesignChangeItem.id == design_change_item_id))).scalars().first()
        return design_change_item_info

    @classmethod
    async def get_design_change_item_list(
        cls, db: AsyncSession, query_object: DesignChangeItemPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取设变明细列表信息
        """
        query = (
            select(DesignChangeItem)
            .where(
                DesignChangeItem.change_id == query_object.change_id if query_object.change_id else True,
                DesignChangeItem.item_no.like(f'%{query_object.item_no}%') if query_object.item_no else True,
                DesignChangeItem.item_type == query_object.item_type if query_object.item_type is not None else True,
                DesignChangeItem.status == query_object.status if query_object.status is not None else True,
                DesignChangeItem.is_deleted == 0,
            )
            .order_by(DesignChangeItem.id.asc())
            .distinct()
        )
        design_change_item_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return design_change_item_list

    @classmethod
    async def get_design_change_items_by_change_id(cls, db: AsyncSession, change_id: int) -> list[DesignChangeItem]:
        """
        根据设变申请ID获取所有明细
        """
        result = await db.execute(
            select(DesignChangeItem)
            .where(DesignChangeItem.change_id == change_id, DesignChangeItem.is_deleted == 0)
            .order_by(DesignChangeItem.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_design_change_item_dao(cls, db: AsyncSession, design_change_item: DesignChangeItemModel) -> DesignChangeItem:
        """
        新增设变明细数据库操作
        """
        db_design_change_item = DesignChangeItem(**design_change_item.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_design_change_item)
        await db.flush()
        return db_design_change_item

    @classmethod
    async def batch_add_design_change_item_dao(cls, db: AsyncSession, items: list[DesignChangeItemModel]) -> None:
        """
        批量新增设变明细数据库操作
        """
        for item in items:
            db_design_change_item = DesignChangeItem(**item.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
            db.add(db_design_change_item)

    @classmethod
    async def edit_design_change_item_dao(cls, db: AsyncSession, design_change_item: dict) -> None:
        """
        编辑设变明细数据库操作
        """
        await db.execute(update(DesignChangeItem).where(DesignChangeItem.id == design_change_item.get('id')).values(**design_change_item))

    @classmethod
    async def delete_design_change_item_dao(cls, db: AsyncSession, design_change_item_ids: list[int]) -> None:
        """
        删除设变明细数据库操作（软删除）
        """
        await db.execute(update(DesignChangeItem).where(DesignChangeItem.id.in_(design_change_item_ids)).values(is_deleted=1))

    @classmethod
    async def delete_design_change_items_by_change_id(cls, db: AsyncSession, change_id: int) -> None:
        """
        根据设变申请ID删除所有明细（软删除）
        """
        await db.execute(update(DesignChangeItem).where(DesignChangeItem.change_id == change_id).values(is_deleted=1))

    @classmethod
    async def update_design_change_item_status(cls, db: AsyncSession, design_change_item_id: int, status: int, **extra_fields) -> None:
        """
        更新设变明细状态
        """
        values = {'status': status}
        values.update(extra_fields)
        await db.execute(update(DesignChangeItem).where(DesignChangeItem.id == design_change_item_id).values(**values))
