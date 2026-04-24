from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.vo.material_batch_vo import (
    MaterialBatchModel,
    MaterialBatchPageQueryModel,
    DeleteMaterialBatchModel,
)
from module_admin.service.material_inbound_service import MaterialInboundService
from module_admin.service.material_service import MaterialService


class MaterialBatchService:
    """
    物料批次服务层
    """

    @classmethod
    def _enrich_batch_model(cls, batch: MaterialBatch | MaterialBatchModel) -> MaterialBatchModel:
        model = batch if isinstance(batch, MaterialBatchModel) else MaterialBatchModel.model_validate(batch, from_attributes=True)
        model.ownership_mode_label = MaterialService.label_ownership_mode(model.ownership_mode_snapshot)
        model.assignment_status_label = MaterialInboundService.label_assignment_status(model.assignment_status)
        return model

    @classmethod
    async def get_material_batch_list_services(
        cls, db: AsyncSession, query_object: MaterialBatchPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialBatchModel]:
        material_batch_list_result = await MaterialBatchDao.get_material_batch_list(db, query_object, is_page)
        if isinstance(material_batch_list_result, PageModel):
            material_batch_list_result.rows = [cls._enrich_batch_model(item) for item in material_batch_list_result.rows]
            return material_batch_list_result
        return [cls._enrich_batch_model(item) for item in material_batch_list_result]

    @classmethod
    async def add_material_batch_services(cls, db: AsyncSession, material_batch: MaterialBatchModel) -> None:
        await MaterialBatchDao.add_material_batch_dao(db, material_batch)
        await db.commit()

    @classmethod
    async def edit_material_batch_services(cls, db: AsyncSession, material_batch: MaterialBatchModel) -> None:
        material_batch_dict = material_batch.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MaterialBatchDao.edit_material_batch_dao(db, material_batch_dict)
        await db.commit()

    @classmethod
    async def delete_material_batch_services(cls, db: AsyncSession, delete_material_batch: DeleteMaterialBatchModel) -> None:
        material_batch_id_list = delete_material_batch.ids.split(',') if delete_material_batch.ids else []
        if material_batch_id_list:
            material_batch_ids = [int(material_batch_id) for material_batch_id in material_batch_id_list]
            material_batch_list = await MaterialBatchDao.get_material_batch_list_by_ids(db, material_batch_ids)
            affected_material_ids = {
                int(material_batch.material_id)
                for material_batch in material_batch_list
                if material_batch.material_id is not None
            }
            await MaterialBatchDao.delete_material_batch_dao(db, material_batch_ids)
            if affected_material_ids:
                from module_admin.service.bom_service import BomService
                from module_admin.service.material_inbound_service import MaterialInboundService

                await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
                await BomService.sync_bom_and_mold_material_complete_by_material_ids(db, affected_material_ids)
            await db.commit()

    @classmethod
    async def get_material_batch_detail_services(cls, db: AsyncSession, material_batch_id: int) -> MaterialBatch | None:
        material_batch = await MaterialBatchDao.get_material_batch_by_id(db, material_batch_id)
        return cls._enrich_batch_model(material_batch) if material_batch else None
