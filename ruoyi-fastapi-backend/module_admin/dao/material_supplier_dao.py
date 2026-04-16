from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_supplier_do import MaterialSupplier
from module_admin.entity.vo.material_supplier_vo import MaterialSupplierModel, MaterialSupplierPageQueryModel
from utils.page_util import PageUtil


class MaterialSupplierDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, material_supplier_id: int) -> MaterialSupplier | None:
        result = (
            await db.execute(
                select(MaterialSupplier).where(
                    MaterialSupplier.id == material_supplier_id,
                    func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
                )
            )
        ).scalars().first()
        return result

    @classmethod
    async def get_active_by_material_id(cls, db: AsyncSession, material_id: int) -> list[MaterialSupplier]:
        result = await db.execute(
            select(MaterialSupplier)
            .where(
                MaterialSupplier.material_id == material_id,
                func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
                MaterialSupplier.status == 'active',
            )
            .order_by(MaterialSupplier.is_default.desc(), MaterialSupplier.priority.asc(), MaterialSupplier.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_active_by_material_ids(cls, db: AsyncSession, material_ids: list[int]) -> list[MaterialSupplier]:
        if not material_ids:
            return []
        result = await db.execute(
            select(MaterialSupplier)
            .where(
                MaterialSupplier.material_id.in_(material_ids),
                func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
                MaterialSupplier.status == 'active',
            )
            .order_by(
                MaterialSupplier.material_id.asc(),
                MaterialSupplier.is_default.desc(),
                MaterialSupplier.priority.asc(),
                MaterialSupplier.id.asc(),
            )
        )
        return list(result.scalars().all())

    @classmethod
    async def get_duplicate(
        cls, db: AsyncSession, material_id: int, supplier_id: int, exclude_id: int | None = None
    ) -> MaterialSupplier | None:
        query = select(MaterialSupplier).where(
            MaterialSupplier.material_id == material_id,
            MaterialSupplier.supplier_id == supplier_id,
            func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
        )
        if exclude_id is not None:
            query = query.where(MaterialSupplier.id != exclude_id)
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: MaterialSupplierPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(MaterialSupplier)
            .where(
                MaterialSupplier.material_id == query_object.material_id if query_object.material_id is not None else True,
                MaterialSupplier.supplier_id == query_object.supplier_id if query_object.supplier_id is not None else True,
                MaterialSupplier.supplier_name.like(f'%{query_object.supplier_name}%') if query_object.supplier_name else True,
                MaterialSupplier.is_default == query_object.is_default if query_object.is_default is not None else True,
                MaterialSupplier.status == query_object.status if query_object.status else True,
                func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
            )
            .order_by(MaterialSupplier.is_default.desc(), MaterialSupplier.priority.asc(), MaterialSupplier.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, model: MaterialSupplierModel) -> MaterialSupplier:
        db_obj = MaterialSupplier(
            **model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(MaterialSupplier).where(MaterialSupplier.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(MaterialSupplier).where(MaterialSupplier.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def clear_default_by_material_id(
        cls, db: AsyncSession, material_id: int, exclude_id: int | None = None
    ) -> None:
        query = update(MaterialSupplier).where(
            MaterialSupplier.material_id == material_id,
            func.coalesce(MaterialSupplier.is_deleted, 0) == 0,
        )
        if exclude_id is not None:
            query = query.where(MaterialSupplier.id != exclude_id)
        await db.execute(query.values(is_default=0))
