from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.supplier_split_category_config_do import SupplierSplitCategoryConfig
from module_admin.entity.vo.supplier_split_category_config_vo import (
    SupplierSplitCategoryConfigModel,
    SupplierSplitCategoryConfigPageQueryModel,
)
from utils.page_util import PageUtil


class SupplierSplitCategoryConfigDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, config_id: int) -> SupplierSplitCategoryConfig | None:
        return (
            await db.execute(
                select(SupplierSplitCategoryConfig).where(
                    SupplierSplitCategoryConfig.id == config_id,
                    SupplierSplitCategoryConfig.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_by_unique_key(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int,
        material_category: str,
        category_name: str,
    ) -> SupplierSplitCategoryConfig | None:
        return (
            await db.execute(
                select(SupplierSplitCategoryConfig).where(
                    SupplierSplitCategoryConfig.supplier_id == supplier_id,
                    SupplierSplitCategoryConfig.material_category == material_category,
                    SupplierSplitCategoryConfig.category_name == category_name,
                    SupplierSplitCategoryConfig.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_list(
        cls,
        db: AsyncSession,
        query_object: SupplierSplitCategoryConfigPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(SupplierSplitCategoryConfig)
            .where(
                SupplierSplitCategoryConfig.supplier_id == query_object.supplier_id
                if query_object.supplier_id is not None
                else True,
                SupplierSplitCategoryConfig.material_category == query_object.material_category
                if query_object.material_category
                else True,
                SupplierSplitCategoryConfig.category_name.like(f'%{query_object.category_name}%')
                if query_object.category_name
                else True,
                SupplierSplitCategoryConfig.enabled == query_object.enabled
                if query_object.enabled is not None
                else True,
                SupplierSplitCategoryConfig.is_deleted == 0,
            )
            .order_by(
                SupplierSplitCategoryConfig.material_category.asc(),
                SupplierSplitCategoryConfig.category_name.asc(),
                SupplierSplitCategoryConfig.priority_no.asc().nullslast(),
                SupplierSplitCategoryConfig.id.asc(),
            )
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def list_by_category(
        cls,
        db: AsyncSession,
        *,
        material_category: str,
        category_name: str,
    ) -> list[SupplierSplitCategoryConfig]:
        rows = await db.execute(
            select(SupplierSplitCategoryConfig).where(
                SupplierSplitCategoryConfig.material_category == material_category,
                SupplierSplitCategoryConfig.category_name == category_name,
                SupplierSplitCategoryConfig.is_deleted == 0,
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def add(cls, db: AsyncSession, model: SupplierSplitCategoryConfigModel) -> SupplierSplitCategoryConfig:
        db_obj = SupplierSplitCategoryConfig(
            **model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(
            update(SupplierSplitCategoryConfig)
            .where(SupplierSplitCategoryConfig.id == data.get('id'))
            .values(**data)
        )
