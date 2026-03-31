from sqlalchemy import select, update, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.entity.do.equipment_type_do import EquipmentType
from module_admin.entity.vo.equipment_type_vo import EquipmentTypeModel, EquipmentTypeQueryModel
from utils.page_util import PageUtil

class EquipmentTypeDao:
    @classmethod
    async def get_equipment_type_list(cls, db: AsyncSession, query: EquipmentTypeQueryModel) -> PageModel:
        """
        获取设备类型列表
        """
        stmt = select(EquipmentType).where(EquipmentType.is_deleted == 0)
        if query.type_no:
            stmt = stmt.where(EquipmentType.type_no.like(f"%{query.type_no}%"))
        if query.type_name:
            stmt = stmt.where(EquipmentType.type_name.like(f"%{query.type_name}%"))
        
        return await PageUtil.paginate(db, stmt, query.page_num, query.page_size, is_page=True)

    @classmethod
    async def get_equipment_type_by_id(cls, db: AsyncSession, id: int) -> EquipmentTypeModel:
        """
        根据ID获取设备类型
        """
        stmt = select(EquipmentType).where(EquipmentType.id == id, EquipmentType.is_deleted == 0)
        result = await db.execute(stmt)
        do_obj = result.scalar_one_or_none()
        return EquipmentTypeModel.model_validate(do_obj) if do_obj else None

    @classmethod
    async def add_equipment_type(cls, db: AsyncSession, model: EquipmentTypeModel) -> None:
        """
        新增设备类型
        """
        do_obj = EquipmentType(**model.model_dump(exclude={"id", "created_at", "updated_at"}))
        db.add(do_obj)
        await db.flush()

    @classmethod
    async def update_equipment_type(cls, db: AsyncSession, model: EquipmentTypeModel) -> None:
        """
        修改设备类型
        """
        await db.execute(
            update(EquipmentType)
            .where(EquipmentType.id == model.id)
            .values(**model.model_dump(exclude={"id", "created_at", "updated_at"}))
        )

    @classmethod
    async def delete_equipment_type(cls, db: AsyncSession, ids: list[int]) -> None:
        """
        物理删除或逻辑删除设备类型
        """
        await db.execute(
            update(EquipmentType)
            .where(EquipmentType.id.in_(ids))
            .values(is_deleted=1)
        )
