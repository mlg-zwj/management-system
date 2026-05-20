from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao
from module_admin.entity.vo.supplier_split_category_config_vo import (
    SupplierSplitCategoryConfigModel,
    SupplierSplitCategoryConfigPageQueryModel,
)


class SupplierSplitCategoryConfigService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: SupplierSplitCategoryConfigPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict]:
        return await SupplierSplitCategoryConfigDao.get_list(db, query_object, is_page)

    @classmethod
    async def add_services(cls, db: AsyncSession, model: SupplierSplitCategoryConfigModel) -> None:
        if model.supplier_id is None:
            raise ServiceException(message='supplier id is required')
        if not model.material_category:
            raise ServiceException(message='material category is required')
        if not model.category_name:
            raise ServiceException(message='category name is required')

        existing = await SupplierSplitCategoryConfigDao.get_by_unique_key(
            db,
            supplier_id=int(model.supplier_id),
            material_category=model.material_category,
            category_name=model.category_name,
        )
        if existing:
            raise ServiceException(message='supplier split category config already exists')

        await SupplierSplitCategoryConfigDao.add(db, model)
        await db.commit()

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: SupplierSplitCategoryConfigModel) -> None:
        if model.id is None:
            raise ServiceException(message='config id is required')
        if model.supplier_id is None:
            raise ServiceException(message='supplier id is required')
        if not model.material_category:
            raise ServiceException(message='material category is required')
        if not model.category_name:
            raise ServiceException(message='category name is required')

        existing = await SupplierSplitCategoryConfigDao.get_by_unique_key(
            db,
            supplier_id=int(model.supplier_id),
            material_category=model.material_category,
            category_name=model.category_name,
        )
        if existing and getattr(existing, 'id', None) != model.id:
            raise ServiceException(message='supplier split category config already exists')

        await SupplierSplitCategoryConfigDao.edit(
            db,
            model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'}),
        )
        await db.commit()
