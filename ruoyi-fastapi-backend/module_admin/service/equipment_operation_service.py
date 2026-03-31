from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.equipment_operation_dao import EquipmentOperationDao
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.vo.equipment_operation_vo import (
    EquipmentOperationModel,
    EquipmentOperationPageQueryModel,
    DeleteEquipmentOperationModel,
)


class EquipmentOperationService:
    """
    设备-工序关联模块服务层
    """

    @classmethod
    async def get_equipment_operation_list_services(
        cls, db: AsyncSession, query_object: EquipmentOperationPageQueryModel, is_page: bool = False
    ) -> list | PageModel:
        """
        获取设备-工序关联列表信息
        """
        equipment_operation_list_result = await EquipmentOperationDao.get_equipment_operation_list(db, query_object, is_page)
        return equipment_operation_list_result

    @classmethod
    async def get_operations_by_equipment_id_services(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentOperation]:
        """
        根据设备ID获取所有支持的工序
        """
        items = await EquipmentOperationDao.get_operations_by_equipment_id(db, equipment_id)
        return items

    @classmethod
    async def get_equipment_by_operation_id_services(cls, db: AsyncSession, operation_id: int) -> list[EquipmentOperation]:
        """
        根据工序ID获取所有支持的设备
        """
        items = await EquipmentOperationDao.get_equipment_by_operation_id(db, operation_id)
        return items

    @classmethod
    async def add_equipment_operation_services(cls, db: AsyncSession, equipment_operation: EquipmentOperationModel) -> None:
        """
        新增设备-工序关联
        """
        await EquipmentOperationDao.add_equipment_operation_dao(db, equipment_operation)
        await db.commit()

    @classmethod
    async def batch_add_equipment_operation_services(cls, db: AsyncSession, items: list[EquipmentOperationModel]) -> None:
        """
        批量新增设备-工序关联
        """
        await EquipmentOperationDao.batch_add_equipment_operation_dao(db, items)
        await db.commit()

    @classmethod
    async def edit_equipment_operation_services(cls, db: AsyncSession, equipment_operation: EquipmentOperationModel) -> None:
        """
        编辑设备-工序关联
        """
        equipment_operation_dict = equipment_operation.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await EquipmentOperationDao.edit_equipment_operation_dao(db, equipment_operation_dict)
        await db.commit()

    @classmethod
    async def delete_equipment_operation_services(cls, db: AsyncSession, delete_equipment_operation: DeleteEquipmentOperationModel) -> None:
        """
        删除设备-工序关联
        """
        equipment_operation_id_list = delete_equipment_operation.ids.split(',') if delete_equipment_operation.ids else []
        if equipment_operation_id_list:
            await EquipmentOperationDao.delete_equipment_operation_dao(db, [int(equipment_operation_id) for equipment_operation_id in equipment_operation_id_list])
            await db.commit()

    @classmethod
    async def get_equipment_operation_detail_services(cls, db: AsyncSession, equipment_operation_id: int) -> EquipmentOperation | None:
        """
        获取设备-工序关联详细信息
        """
        equipment_operation = await EquipmentOperationDao.get_equipment_operation_by_id(db, equipment_operation_id)
        return equipment_operation
