from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.warehouse_dao import WarehouseDao
from module_admin.entity.do.warehouse_do import Warehouse
from module_admin.entity.vo.warehouse_vo import WarehouseModel, WarehousePageQueryModel, DeleteWarehouseModel


class WarehouseService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: WarehousePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await WarehouseDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, warehouse_id: int) -> Warehouse | None:
        result = await WarehouseDao.get_by_id(db, warehouse_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: WarehouseModel) -> Warehouse:
        result = await WarehouseDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: WarehouseModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'created_by'})
        await WarehouseDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteWarehouseModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await WarehouseDao.delete(db, [int(i) for i in id_list])
            await db.commit()
