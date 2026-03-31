from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.equipment_time_window_do import EquipmentTimeWindow
from module_admin.entity.vo.equipment_time_window_vo import EquipmentTimeWindowModel, EquipmentTimeWindowPageQueryModel
from utils.page_util import PageUtil


class EquipmentTimeWindowDao:
    """
    设备可用时间窗模块数据库操作层
    """

    @classmethod
    async def get_equipment_time_window_by_id(cls, db: AsyncSession, equipment_time_window_id: int) -> EquipmentTimeWindow | None:
        """
        根据设备可用时间窗id获取详细信息
        """
        equipment_time_window_info = (await db.execute(select(EquipmentTimeWindow).where(EquipmentTimeWindow.id == equipment_time_window_id))).scalars().first()
        return equipment_time_window_info

    @classmethod
    async def get_equipment_time_window_list(
        cls, db: AsyncSession, query_object: EquipmentTimeWindowPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取设备可用时间窗列表信息
        """
        query = (
            select(EquipmentTimeWindow)
            .where(
                EquipmentTimeWindow.equipment_id == query_object.equipment_id if query_object.equipment_id else True,
                EquipmentTimeWindow.weekday == query_object.weekday if query_object.weekday is not None else True,
                EquipmentTimeWindow.time_window_type == query_object.time_window_type if query_object.time_window_type else True,
                EquipmentTimeWindow.is_deleted == 0,
            )
            .order_by(EquipmentTimeWindow.weekday.asc(), EquipmentTimeWindow.start_time.asc())
            .distinct()
        )
        equipment_time_window_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return equipment_time_window_list

    @classmethod
    async def get_time_windows_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentTimeWindow]:
        """
        根据设备ID获取所有可用时间窗
        """
        result = await db.execute(
            select(EquipmentTimeWindow)
            .where(EquipmentTimeWindow.equipment_id == equipment_id, EquipmentTimeWindow.is_deleted == 0)
            .order_by(EquipmentTimeWindow.weekday.asc(), EquipmentTimeWindow.start_time.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_equipment_time_window_dao(cls, db: AsyncSession, equipment_time_window: EquipmentTimeWindowModel) -> EquipmentTimeWindow:
        """
        新增设备可用时间窗数据库操作
        """
        db_equipment_time_window = EquipmentTimeWindow(**equipment_time_window.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_equipment_time_window)
        await db.flush()
        return db_equipment_time_window

    @classmethod
    async def batch_add_equipment_time_window_dao(cls, db: AsyncSession, items: list[EquipmentTimeWindowModel]) -> None:
        """
        批量新增设备可用时间窗数据库操作
        """
        for item in items:
            db_equipment_time_window = EquipmentTimeWindow(**item.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
            db.add(db_equipment_time_window)

    @classmethod
    async def edit_equipment_time_window_dao(cls, db: AsyncSession, equipment_time_window: dict) -> None:
        """
        编辑设备可用时间窗数据库操作
        """
        await db.execute(update(EquipmentTimeWindow).where(EquipmentTimeWindow.id == equipment_time_window.get('id')).values(**equipment_time_window))

    @classmethod
    async def delete_equipment_time_window_dao(cls, db: AsyncSession, equipment_time_window_ids: list[int]) -> None:
        """
        删除设备可用时间窗数据库操作（软删除）
        """
        await db.execute(update(EquipmentTimeWindow).where(EquipmentTimeWindow.id.in_(equipment_time_window_ids)).values(is_deleted=1))

    @classmethod
    async def delete_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> None:
        """
        根据设备ID删除所有时间窗（软删除）
        """
        await db.execute(update(EquipmentTimeWindow).where(EquipmentTimeWindow.equipment_id == equipment_id).values(is_deleted=1))
