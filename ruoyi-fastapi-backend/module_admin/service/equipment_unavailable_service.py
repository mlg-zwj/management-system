from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.equipment_unavailable_dao import EquipmentUnavailableDao
from module_admin.entity.do.equipment_unavailable_do import EquipmentUnavailable
from module_admin.entity.vo.equipment_unavailable_vo import (
    EquipmentUnavailableModel,
    EquipmentUnavailablePageQueryModel,
    DeleteEquipmentUnavailableModel,
)


class EquipmentUnavailableService:
    """
    设备不可用区间模块服务层
    """

    @classmethod
    async def get_equipment_unavailable_list_services(
        cls, db: AsyncSession, query_object: EquipmentUnavailablePageQueryModel, is_page: bool = False
    ) -> PageModel | list[EquipmentUnavailableModel]:
        """
        获取设备不可用区间列表信息
        """
        equipment_unavailable_list_result = await EquipmentUnavailableDao.get_equipment_unavailable_list(db, query_object, is_page)
        return equipment_unavailable_list_result

    @classmethod
    async def get_unavailable_by_equipment_id_services(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentUnavailable]:
        """
        根据设备ID获取所有不可用区间
        """
        items = await EquipmentUnavailableDao.get_unavailable_by_equipment_id(db, equipment_id)
        return items

    @classmethod
    async def get_unavailable_in_range_services(cls, db: AsyncSession, equipment_id: int, start_time, end_time) -> list[EquipmentUnavailable]:
        """
        获取指定时间范围内的不可用区间
        """
        items = await EquipmentUnavailableDao.get_unavailable_in_range(db, equipment_id, start_time, end_time)
        return items

    @classmethod
    async def add_equipment_unavailable_services(cls, db: AsyncSession, equipment_unavailable: EquipmentUnavailableModel) -> None:
        """
        新增设备不可用区间信息
        """
        await EquipmentUnavailableDao.add_equipment_unavailable_dao(db, equipment_unavailable)
        await db.commit()

    @classmethod
    async def edit_equipment_unavailable_services(cls, db: AsyncSession, equipment_unavailable: EquipmentUnavailableModel) -> None:
        """
        编辑设备不可用区间信息
        """
        equipment_unavailable_dict = equipment_unavailable.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await EquipmentUnavailableDao.edit_equipment_unavailable_dao(db, equipment_unavailable_dict)
        await db.commit()

    @classmethod
    async def delete_equipment_unavailable_services(cls, db: AsyncSession, delete_equipment_unavailable: DeleteEquipmentUnavailableModel) -> None:
        """
        删除设备不可用区间信息
        """
        equipment_unavailable_id_list = delete_equipment_unavailable.ids.split(',') if delete_equipment_unavailable.ids else []
        if equipment_unavailable_id_list:
            await EquipmentUnavailableDao.delete_equipment_unavailable_dao(db, [int(equipment_unavailable_id) for equipment_unavailable_id in equipment_unavailable_id_list])
            await db.commit()

    @classmethod
    async def get_equipment_unavailable_detail_services(cls, db: AsyncSession, equipment_unavailable_id: int) -> EquipmentUnavailable | None:
        """
        获取设备不可用区间详细信息
        """
        equipment_unavailable = await EquipmentUnavailableDao.get_equipment_unavailable_by_id(db, equipment_unavailable_id)
        return equipment_unavailable
