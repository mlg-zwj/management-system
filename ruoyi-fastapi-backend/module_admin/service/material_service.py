from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel, DeleteMaterialModel


class MaterialService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await MaterialDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, material_id: int) -> Material | None:
        result = await MaterialDao.get_by_id(db, material_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: MaterialModel) -> Material:
        result = await MaterialDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: MaterialModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'created_by'})
        await MaterialDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteMaterialModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await MaterialDao.delete(db, [int(i) for i in id_list])
            await db.commit()
