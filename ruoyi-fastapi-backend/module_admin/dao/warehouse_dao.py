from typing import Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.warehouse_do import Warehouse
from module_admin.entity.vo.warehouse_vo import WarehouseModel, WarehousePageQueryModel
from utils.page_util import PageUtil


class WarehouseDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, warehouse_id: int) -> Warehouse | None:
        result = (await db.execute(select(Warehouse).where(Warehouse.id == warehouse_id))).scalars().first()
        return result

    @classmethod
    async def get_by_no(cls, db: AsyncSession, warehouse_no: str) -> Warehouse | None:
        result = (await db.execute(select(Warehouse).where(Warehouse.warehouse_no == warehouse_no))).scalars().first()
        return result

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: WarehousePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Warehouse)
            .where(
                Warehouse.warehouse_no.like(f'%{query_object.warehouse_no}%') if query_object.warehouse_no else True,
                Warehouse.warehouse_name.like(f'%{query_object.warehouse_name}%') if query_object.warehouse_name else True,
                Warehouse.warehouse_type == query_object.warehouse_type if query_object.warehouse_type else True,
                Warehouse.status == query_object.status if query_object.status is not None else True,
                Warehouse.is_deleted == 0,
            )
            .order_by(Warehouse.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: WarehouseModel) -> Warehouse:
        db_obj = Warehouse(
            warehouse_no=model.warehouse_no,
            warehouse_name=model.warehouse_name,
            warehouse_type=model.warehouse_type or 1,
            location=model.location,
            manager_id=model.manager_id,
            manager_name=model.manager_name,
            phone=model.phone,
            status=model.status or 1,
            remark=model.remark,
            created_by=model.created_by,
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(Warehouse).where(Warehouse.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(Warehouse).where(Warehouse.id.in_(ids)).values(is_deleted=1))
