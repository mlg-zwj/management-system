from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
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
        if not str(model.warehouse or '').strip() and str(model.inbound_no or '') != 'OPENING_BALANCE':
            model.warehouse = MaterialInboundService.DEFAULT_WAREHOUSE
        return model

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @classmethod
    async def _apply_active_reservations(cls, db: AsyncSession, batch_models: list[MaterialBatchModel]) -> list[MaterialBatchModel]:
        keys = {
            (int(item.material_id), str(item.batch_no).strip())
            for item in batch_models
            if item.material_id is not None and str(item.batch_no or '').strip()
        }
        if not keys:
            for item in batch_models:
                item.reserved_quantity = 0
            return batch_models

        material_ids = sorted({material_id for material_id, _ in keys})
        batch_nos = sorted({batch_no for _, batch_no in keys})
        active_reserved_expr = func.greatest(
            0,
            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
        )
        rows = (
            await db.execute(
                select(
                    WorkOrderMaterialReservation.material_id,
                    WorkOrderMaterialReservation.batch_no,
                    func.coalesce(func.sum(active_reserved_expr), 0).label('reserved_quantity'),
                )
                .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
                .where(
                    WorkOrderMaterialReservation.material_id.in_(material_ids),
                    WorkOrderMaterialReservation.batch_no.in_(batch_nos),
                    WorkOrderMaterialReservation.is_deleted == 0,
                    WorkOrderMaterialReservation.reservation_status == 0,
                    WorkOrder.is_deleted == 0,
                    func.coalesce(WorkOrder.status, -1) != 4,
                )
                .group_by(WorkOrderMaterialReservation.material_id, WorkOrderMaterialReservation.batch_no)
            )
        ).mappings().all()
        reserved_map = {
            (int(row['material_id']), str(row['batch_no']).strip()): cls._to_decimal(row['reserved_quantity'])
            for row in rows
            if row.get('material_id') is not None and str(row.get('batch_no') or '').strip()
        }

        for item in batch_models:
            key = (
                int(item.material_id),
                str(item.batch_no).strip(),
            ) if item.material_id is not None and str(item.batch_no or '').strip() else None
            reserved_quantity = reserved_map.get(key, Decimal('0')) if key else Decimal('0')
            remaining_quantity = cls._to_decimal(item.remaining_quantity)
            item.reserved_quantity = float(reserved_quantity)
            item.remaining_quantity = float(max(remaining_quantity - reserved_quantity, Decimal('0')))
        return batch_models

    @classmethod
    async def get_material_batch_list_services(
        cls, db: AsyncSession, query_object: MaterialBatchPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialBatchModel]:
        material_batch_list_result = await MaterialBatchDao.get_material_batch_list(db, query_object, is_page)
        if isinstance(material_batch_list_result, PageModel):
            material_batch_list_result.rows = await cls._apply_active_reservations(
                db,
                [cls._enrich_batch_model(item) for item in material_batch_list_result.rows],
            )
            return material_batch_list_result
        return await cls._apply_active_reservations(
            db,
            [cls._enrich_batch_model(item) for item in material_batch_list_result],
        )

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
        if not material_batch:
            return None
        enriched_rows = await cls._apply_active_reservations(db, [cls._enrich_batch_model(material_batch)])
        return enriched_rows[0]
