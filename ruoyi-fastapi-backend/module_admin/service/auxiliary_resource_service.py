from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.auxiliary_resource_dao import AuxiliaryResourceDao
from module_admin.entity.do.auxiliary_resource_do import AuxiliaryResource
from module_admin.entity.vo.auxiliary_resource_vo import (
    AuxiliaryResourceModel,
    AuxiliaryResourcePageQueryModel,
    DeleteAuxiliaryResourceModel,
)


class AuxiliaryResourceService:
    """
    辅资源模块服务层
    """

    @classmethod
    async def get_auxiliary_resource_list_services(
        cls, db: AsyncSession, query_object: AuxiliaryResourcePageQueryModel, is_page: bool = False
    ) -> PageModel | list[AuxiliaryResourceModel]:
        auxiliary_resource_list_result = await AuxiliaryResourceDao.get_auxiliary_resource_list(
            db, query_object, is_page
        )
        return auxiliary_resource_list_result

    @classmethod
    async def add_auxiliary_resource_services(cls, db: AsyncSession, auxiliary_resource: AuxiliaryResourceModel) -> None:
        await AuxiliaryResourceDao.add_auxiliary_resource_dao(db, auxiliary_resource)
        await db.commit()

    @classmethod
    async def edit_auxiliary_resource_services(
        cls, db: AsyncSession, auxiliary_resource: AuxiliaryResourceModel
    ) -> None:
        auxiliary_resource_dict = auxiliary_resource.model_dump(
            exclude_unset=True, exclude={'created_at', 'updated_at'}
        )
        await AuxiliaryResourceDao.edit_auxiliary_resource_dao(db, auxiliary_resource_dict)
        await db.commit()

    @classmethod
    async def delete_auxiliary_resource_services(
        cls, db: AsyncSession, delete_auxiliary_resource: DeleteAuxiliaryResourceModel
    ) -> None:
        auxiliary_resource_id_list = delete_auxiliary_resource.ids.split(',') if delete_auxiliary_resource.ids else []
        if auxiliary_resource_id_list:
            await AuxiliaryResourceDao.delete_auxiliary_resource_dao(
                db, [int(auxiliary_resource_id) for auxiliary_resource_id in auxiliary_resource_id_list]
            )
            await db.commit()

    @classmethod
    async def get_auxiliary_resource_detail_services(
        cls, db: AsyncSession, auxiliary_resource_id: int
    ) -> AuxiliaryResource | None:
        auxiliary_resource = await AuxiliaryResourceDao.get_auxiliary_resource_by_id(db, auxiliary_resource_id)
        return auxiliary_resource
