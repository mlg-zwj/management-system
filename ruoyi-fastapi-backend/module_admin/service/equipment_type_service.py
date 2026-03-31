from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.dao.equipment_type_dao import EquipmentTypeDao
from module_admin.entity.vo.equipment_type_vo import EquipmentTypeModel, EquipmentTypeQueryModel

class EquipmentTypeService:
    @classmethod
    async def get_equipment_type_list_services(cls, db: AsyncSession, query: EquipmentTypeQueryModel) -> PageModel:
        """
        获取设备类型列表
        """
        return await EquipmentTypeDao.get_equipment_type_list(db, query)

    @classmethod
    async def get_equipment_type_by_id_services(cls, db: AsyncSession, id: int) -> EquipmentTypeModel:
        """
        根据ID获取设备类型
        """
        return await EquipmentTypeDao.get_equipment_type_by_id(db, id)

    @classmethod
    async def add_equipment_type_services(cls, db: AsyncSession, model: EquipmentTypeModel) -> None:
        """
        新增设备类型
        """
        await EquipmentTypeDao.add_equipment_type(db, model)
        await db.commit()

    @classmethod
    async def update_equipment_type_services(cls, db: AsyncSession, model: EquipmentTypeModel) -> None:
        """
        修改设备类型
        """
        await EquipmentTypeDao.update_equipment_type(db, model)
        await db.commit()

    @classmethod
    async def delete_equipment_type_services(cls, db: AsyncSession, ids: list[int]) -> None:
        """
        删除设备类型
        """
        await EquipmentTypeDao.delete_equipment_type(db, ids)
        await db.commit()
