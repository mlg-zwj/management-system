from typing import Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel
from utils.page_util import PageUtil


class MaterialDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, material_id: int) -> Material | None:
        result = (await db.execute(select(Material).where(Material.id == material_id))).scalars().first()
        return result

    @classmethod
    async def get_by_ids(cls, db: AsyncSession, material_ids: list[int]) -> list[Material]:
        if not material_ids:
            return []
        result = await db.execute(select(Material).where(Material.id.in_(material_ids), Material.is_deleted == 0))
        return list(result.scalars().all())

    @classmethod
    async def get_by_ids_for_update(cls, db: AsyncSession, material_ids: list[int]) -> list[Material]:
        if not material_ids:
            return []
        result = await db.execute(
            select(Material)
            .where(Material.id.in_(material_ids), Material.is_deleted == 0)
            .with_for_update()
        )
        return list(result.scalars().all())

    @classmethod
    async def get_by_no(cls, db: AsyncSession, material_no: str) -> Material | None:
        result = (await db.execute(select(Material).where(Material.material_no == material_no))).scalars().first()
        return result

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Material)
            .where(
                Material.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                Material.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                Material.category == query_object.category if query_object.category else True,
                Material.is_deleted == 0,
            )
            .order_by(Material.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: MaterialModel) -> Material:
        db_obj = Material(
            material_no=model.material_no,
            material_name=model.material_name,
            category=model.category,
            specification=model.specification,
            unit=model.unit,
            unit_price=model.unit_price,
            stock_quantity=model.stock_quantity or 0,
            safety_stock=model.safety_stock or 0,
            supplier_id=model.supplier_id,
            supplier_name=model.supplier_name,
            remark=model.remark,
            created_by=model.created_by,
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(Material).where(Material.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(Material).where(Material.id.in_(ids)).values(is_deleted=1))
