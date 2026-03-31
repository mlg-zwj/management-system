from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.vo.material_inbound_vo import (
    MaterialInboundModel,
    MaterialInboundPageQueryModel,
    DeleteMaterialInboundModel,
)


class MaterialInboundService:
    """
    物料入库单服务层
    """

    @classmethod
    async def get_material_inbound_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialInboundModel]:
        material_inbound_list_result = await MaterialInboundDao.get_material_inbound_list(db, query_object, is_page)
        return material_inbound_list_result

    @classmethod
    async def add_material_inbound_services(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        await MaterialInboundDao.add_material_inbound_dao(db, material_inbound)
        await db.commit()

    @classmethod
    async def edit_material_inbound_services(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        material_inbound_dict = material_inbound.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MaterialInboundDao.edit_material_inbound_dao(db, material_inbound_dict)
        await db.commit()

    @classmethod
    async def delete_material_inbound_services(cls, db: AsyncSession, delete_material_inbound: DeleteMaterialInboundModel) -> None:
        material_inbound_id_list = delete_material_inbound.ids.split(',') if delete_material_inbound.ids else []
        if material_inbound_id_list:
            await MaterialInboundDao.delete_material_inbound_dao(db, [int(material_inbound_id) for material_inbound_id in material_inbound_id_list])
            await db.commit()

    @classmethod
    async def get_material_inbound_detail_services(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        return material_inbound
