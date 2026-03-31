from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.vo.equipment_operation_vo import EquipmentOperationModel, EquipmentOperationPageQueryModel
from utils.page_util import PageUtil


class EquipmentOperationDao:
    """
    设备-工序关联模块数据库操作层
    """

    @classmethod
    async def get_equipment_operation_by_id(cls, db: AsyncSession, equipment_operation_id: int) -> EquipmentOperation | None:
        """
        根据设备-工序关联id获取详细信息
        """
        result = await db.execute(select(EquipmentOperation).where(EquipmentOperation.id == equipment_operation_id))
        return result.scalars().first()

    @classmethod
    async def get_equipment_operation_list(
        cls, db: AsyncSession, query_object: EquipmentOperationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取设备-工序关联列表信息
        """
        query = (
            select(EquipmentOperation)
            .where(
                EquipmentOperation.equipment_id == query_object.equipment_id if query_object.equipment_id else True,
                EquipmentOperation.operation_id == query_object.operation_id if query_object.operation_id else True,
                EquipmentOperation.is_supported == query_object.is_supported if query_object.is_supported is not None else True,
                EquipmentOperation.is_deleted == 0,
            )
            .order_by(EquipmentOperation.id.asc())
            .distinct()
        )
        equipment_operation_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return equipment_operation_list

    @classmethod
    async def get_operations_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentOperation]:
        """
        根据设备ID获取所有支持的工序
        """
        result = await db.execute(
            select(EquipmentOperation)
            .where(EquipmentOperation.equipment_id == equipment_id, EquipmentOperation.is_supported == 1, EquipmentOperation.is_deleted == 0)
            .order_by(EquipmentOperation.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_equipment_by_operation_id(cls, db: AsyncSession, operation_id: int) -> list[EquipmentOperation]:
        """
        根据工序ID获取所有支持的设备
        """
        result = await db.execute(
            select(EquipmentOperation)
            .where(EquipmentOperation.operation_id == operation_id, EquipmentOperation.is_supported == 1, EquipmentOperation.is_deleted == 0)
            .order_by(EquipmentOperation.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_equipment_operation_dao(cls, db: AsyncSession, equipment_operation: EquipmentOperationModel) -> EquipmentOperation:
        """
        新增设备-工序关联数据库操作
        """
        operation_data = equipment_operation.model_dump(
            exclude={'id', 'created_at', 'updated_at', 'operation_name'},
            exclude_none=True
        )
        if 'is_supported' not in operation_data:
            operation_data['is_supported'] = 1
        db_equipment_operation = EquipmentOperation(**operation_data)
        db.add(db_equipment_operation)
        await db.flush()
        return db_equipment_operation

    @classmethod
    async def edit_equipment_operation_dao(cls, db: AsyncSession, equipment_operation: dict) -> None:
        """
        编辑设备-工序关联数据库操作
        """
        await db.execute(update(EquipmentOperation).where(EquipmentOperation.id == equipment_operation.get('id')).values(**equipment_operation))

    @classmethod
    async def delete_equipment_operation_dao(cls, db: AsyncSession, equipment_operation_ids: list[int]) -> None:
        """
        删除设备-工序关联数据库操作（软删除）
        """
        await db.execute(update(EquipmentOperation).where(EquipmentOperation.id.in_(equipment_operation_ids)).values(is_deleted=1))

    @classmethod
    async def delete_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> None:
        """
        根据设备ID删除所有关联（软删除）
        """
        await db.execute(update(EquipmentOperation).where(EquipmentOperation.equipment_id == equipment_id).values(is_deleted=1))
