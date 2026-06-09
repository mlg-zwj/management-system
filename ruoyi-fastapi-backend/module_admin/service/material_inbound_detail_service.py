from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.vo.material_inbound_detail_vo import (
    MaterialInboundDetailModel,
    MaterialInboundDetailPageQueryModel,
    DeleteMaterialInboundDetailModel,
)
from module_admin.service.material_inbound_service import MaterialInboundService


class MaterialInboundDetailService:
    """
    物料入库明细表服务层
    """

    @classmethod
    async def get_material_inbound_detail_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialInboundDetailModel]:
        from module_admin.dao.material_inbound_dao import MaterialInboundDao

        async def _attach_processor_target(rows: list[MaterialInboundDetailModel]) -> list[MaterialInboundDetailModel]:
            inbound_ids = {
                int(row.inbound_id)
                for row in rows
                if row.inbound_id is not None and int(getattr(row, 'inbound_id', 0) or 0) > 0
            }
            target_map = {}
            for inbound_id in inbound_ids:
                inbound = await MaterialInboundDao.get_material_inbound_by_id(db, inbound_id)
                target_map[inbound_id] = getattr(inbound, 'processor_inbound_target', None) if inbound else None
            for row in rows:
                if row.inbound_id is not None:
                    row.processor_inbound_target = target_map.get(int(row.inbound_id))
            return rows

        material_inbound_detail_list_result = await MaterialInboundDetailDao.get_material_inbound_detail_list(
            db, query_object, is_page
        )
        if isinstance(material_inbound_detail_list_result, PageModel):
            material_inbound_detail_list_result.rows = [
                MaterialInboundService._enrich_detail_model(item) for item in material_inbound_detail_list_result.rows
            ]
            material_inbound_detail_list_result.rows = await _attach_processor_target(material_inbound_detail_list_result.rows)
            return material_inbound_detail_list_result
        rows = [MaterialInboundService._enrich_detail_model(item) for item in material_inbound_detail_list_result]
        return await _attach_processor_target(rows)

    @classmethod
    async def get_material_inbound_detail_list_by_inbound_id_services(
        cls, db: AsyncSession, inbound_id: int
    ) -> list[MaterialInboundDetail]:
        rows = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, inbound_id)
        return [MaterialInboundService._enrich_detail_model(item) for item in rows]

    @classmethod
    async def add_material_inbound_detail_services(cls, db: AsyncSession, material_inbound_detail: MaterialInboundDetailModel) -> None:
        await MaterialInboundDetailDao.add_material_inbound_detail_dao(db, material_inbound_detail)
        await db.commit()

    @classmethod
    async def batch_add_material_inbound_detail_services(
        cls, db: AsyncSession, detail_list: list[MaterialInboundDetailModel]
    ) -> None:
        await MaterialInboundDetailDao.batch_add_material_inbound_detail_dao(db, detail_list)
        await db.commit()

    @classmethod
    async def edit_material_inbound_detail_services(cls, db: AsyncSession, material_inbound_detail: MaterialInboundDetailModel) -> None:
        material_inbound_detail_dict = material_inbound_detail.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MaterialInboundDetailDao.edit_material_inbound_detail_dao(db, material_inbound_detail_dict)
        await db.commit()

    @classmethod
    async def delete_material_inbound_detail_services(cls, db: AsyncSession, delete_material_inbound_detail: DeleteMaterialInboundDetailModel) -> None:
        material_inbound_detail_id_list = delete_material_inbound_detail.ids.split(',') if delete_material_inbound_detail.ids else []
        if material_inbound_detail_id_list:
            await MaterialInboundDetailDao.delete_material_inbound_detail_dao(db, [int(material_inbound_detail_id) for material_inbound_detail_id in material_inbound_detail_id_list])
            await db.commit()

    @classmethod
    async def get_material_inbound_detail_detail_services(cls, db: AsyncSession, material_inbound_detail_id: int) -> MaterialInboundDetail | None:
        material_inbound_detail = await MaterialInboundDetailDao.get_material_inbound_detail_by_id(db, material_inbound_detail_id)
        return MaterialInboundService._enrich_detail_model(material_inbound_detail) if material_inbound_detail else None
