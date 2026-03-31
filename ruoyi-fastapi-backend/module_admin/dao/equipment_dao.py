from typing import Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.equipment_do import Equipment
from module_admin.entity.vo.equipment_vo import EquipmentModel, EquipmentPageQueryModel
from utils.page_util import PageUtil


class EquipmentDao:
    @classmethod
    async def get_equipment_by_id(cls, db: AsyncSession, equipment_id: int) -> Equipment | None:
        equipment_info = (await db.execute(select(Equipment).where(Equipment.id == equipment_id))).scalars().first()
        return equipment_info

    @classmethod
    async def get_equipment_by_code(cls, db: AsyncSession, equipment_code: str, include_deleted: bool = False) -> Equipment | None:
        if include_deleted:
            equipment_info = (await db.execute(select(Equipment).where(Equipment.equipment_code == equipment_code))).scalars().first()
        else:
            equipment_info = (await db.execute(select(Equipment).where(Equipment.equipment_code == equipment_code, Equipment.is_deleted == 0))).scalars().first()
        return equipment_info

    @classmethod
    async def get_equipment_list(
        cls, db: AsyncSession, query_object: EquipmentPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Equipment)
            .where(
                Equipment.equipment_code.like(f'%{query_object.equipment_code}%')
                if query_object.equipment_code
                else True,
                Equipment.equipment_name.like(f'%{query_object.equipment_name}%')
                if query_object.equipment_name
                else True,
                Equipment.category.like(f'%{query_object.category}%')
                if query_object.category
                else True,
                Equipment.status == query_object.status if query_object.status is not None else True,
                Equipment.is_deleted == 0,
            )
            .order_by(Equipment.id.desc())
            .distinct()
        )
        equipment_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return equipment_list

    @classmethod
    async def add_equipment_dao(cls, db: AsyncSession, equipment: EquipmentModel) -> Equipment:
        db_equipment = Equipment(
            **equipment.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_equipment)
        await db.flush()
        return db_equipment

    @classmethod
    async def edit_equipment_dao(cls, db: AsyncSession, equipment: dict) -> None:
        await db.execute(update(Equipment).where(Equipment.id == equipment.get('id')).values(**equipment))

    @classmethod
    async def delete_equipment_dao(cls, db: AsyncSession, equipment_ids: list[int]) -> None:
        await db.execute(update(Equipment).where(Equipment.id.in_(equipment_ids)).values(is_deleted=1))

    @classmethod
    async def hard_delete_equipment_by_code(cls, db: AsyncSession, equipment_code: str) -> None:
        from sqlalchemy import delete
        await db.execute(delete(Equipment).where(Equipment.equipment_code == equipment_code))
