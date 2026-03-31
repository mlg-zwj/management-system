from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.auxiliary_resource_do import AuxiliaryResource
from module_admin.entity.vo.auxiliary_resource_vo import AuxiliaryResourceModel, AuxiliaryResourcePageQueryModel
from utils.page_util import PageUtil


class AuxiliaryResourceDao:
    """
    辅资源模块数据库操作层
    """

    @classmethod
    async def get_auxiliary_resource_by_id(
        cls, db: AsyncSession, auxiliary_resource_id: int
    ) -> AuxiliaryResource | None:
        auxiliary_resource_info = (
            await db.execute(select(AuxiliaryResource).where(AuxiliaryResource.id == auxiliary_resource_id))
        ).scalars().first()
        return auxiliary_resource_info

    @classmethod
    async def get_auxiliary_resource_list(
        cls, db: AsyncSession, query_object: AuxiliaryResourcePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(AuxiliaryResource)
            .where(
                AuxiliaryResource.code.like(f'%{query_object.code}%') if query_object.code else True,
                AuxiliaryResource.type.like(f'%{query_object.type}%') if query_object.type else True,
                AuxiliaryResource.is_deleted == 0,
            )
            .order_by(AuxiliaryResource.id.desc())
            .distinct()
        )
        auxiliary_resource_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return auxiliary_resource_list

    @classmethod
    async def add_auxiliary_resource_dao(
        cls, db: AsyncSession, auxiliary_resource: AuxiliaryResourceModel
    ) -> AuxiliaryResource:
        db_auxiliary_resource = AuxiliaryResource(
            **auxiliary_resource.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_auxiliary_resource)
        await db.flush()
        return db_auxiliary_resource

    @classmethod
    async def edit_auxiliary_resource_dao(cls, db: AsyncSession, auxiliary_resource: dict) -> None:
        await db.execute(
            update(AuxiliaryResource)
            .where(AuxiliaryResource.id == auxiliary_resource.get('id'))
            .values(**auxiliary_resource)
        )

    @classmethod
    async def delete_auxiliary_resource_dao(cls, db: AsyncSession, auxiliary_resource_ids: list[int]) -> None:
        await db.execute(
            update(AuxiliaryResource)
            .where(AuxiliaryResource.id.in_(auxiliary_resource_ids))
            .values(is_deleted=1)
        )
