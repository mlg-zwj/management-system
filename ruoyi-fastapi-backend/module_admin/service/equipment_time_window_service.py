from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.equipment_time_window_dao import EquipmentTimeWindowDao
from module_admin.entity.do.equipment_time_window_do import EquipmentTimeWindow
from module_admin.entity.vo.equipment_time_window_vo import (
    EquipmentTimeWindowModel,
    EquipmentTimeWindowPageQueryModel,
    DeleteEquipmentTimeWindowModel,
)


class EquipmentTimeWindowService:
    """
    设备可用时间窗模块服务层
    """

    @classmethod
    async def get_equipment_time_window_list_services(
        cls, db: AsyncSession, query_object: EquipmentTimeWindowPageQueryModel, is_page: bool = False
    ) -> list | PageModel:
        """
        获取设备可用时间窗列表信息
        """
        equipment_time_window_list_result = await EquipmentTimeWindowDao.get_equipment_time_window_list(db, query_object, is_page)
        return equipment_time_window_list_result

    @classmethod
    async def get_time_windows_by_equipment_id_services(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentTimeWindow]:
        """
        根据设备ID获取所有可用时间窗
        """
        items = await EquipmentTimeWindowDao.get_time_windows_by_equipment_id(db, equipment_id)
        return items

    @classmethod
    async def add_equipment_time_window_services(cls, db: AsyncSession, equipment_time_window: EquipmentTimeWindowModel) -> None:
        """
        新增设备可用时间窗
        """
        await EquipmentTimeWindowDao.add_equipment_time_window_dao(db, equipment_time_window)
        await db.commit()

    @classmethod
    async def batch_add_equipment_time_window_services(cls, db: AsyncSession, items: list[EquipmentTimeWindowModel]) -> None:
        """
        批量新增设备可用时间窗
        """
        await EquipmentTimeWindowDao.batch_add_equipment_time_window_dao(db, items)
        await db.commit()

    @classmethod
    async def edit_equipment_time_window_services(cls, db: AsyncSession, equipment_time_window: EquipmentTimeWindowModel) -> None:
        """
        编辑设备可用时间窗
        """
        equipment_time_window_dict = equipment_time_window.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await EquipmentTimeWindowDao.edit_equipment_time_window_dao(db, equipment_time_window_dict)
        await db.commit()

    @classmethod
    async def delete_equipment_time_window_services(cls, db: AsyncSession, delete_equipment_time_window: DeleteEquipmentTimeWindowModel) -> None:
        """
        删除设备可用时间窗
        """
        equipment_time_window_id_list = delete_equipment_time_window.ids.split(',') if delete_equipment_time_window.ids else []
        if equipment_time_window_id_list:
            await EquipmentTimeWindowDao.delete_equipment_time_window_dao(db, [int(equipment_time_window_id) for equipment_time_window_id in equipment_time_window_id_list])
            await db.commit()

    @classmethod
    async def get_equipment_time_window_detail_services(cls, db: AsyncSession, equipment_time_window_id: int) -> EquipmentTimeWindow | None:
        """
        获取设备可用时间窗详细信息
        """
        equipment_time_window = await EquipmentTimeWindowDao.get_equipment_time_window_by_id(db, equipment_time_window_id)
        return equipment_time_window
