from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.inbound_allocation_dao import InboundAllocationDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.vo.inbound_allocation_vo import (
    AllocateToMoldModel,
    DeleteInboundAllocationModel,
    InboundAllocationModel,
    InboundAllocationPageQueryModel,
)


class InboundAllocationService:
    @staticmethod
    async def _rollback_bom_allocations(
        db: AsyncSession, allocations: list[InboundAllocation], user_id: int | None = None
    ) -> None:
        from module_admin.dao.bom_dao import BomDao
        from module_admin.service.bom_service import BomService

        affected_bom_ids: set[int] = set()
        for allocation in allocations:
            if allocation.bom_id is None:
                continue
            bom = await BomDao.get_bom_by_id(db, int(allocation.bom_id))
            if not bom:
                continue
            quantity = Decimal(str(allocation.allocated_quantity or 0))
            bom.allocated_quantity = max(Decimal('0'), Decimal(str(bom.allocated_quantity or 0)) - quantity)
            bom.updated_at = datetime.now()
            if user_id is not None:
                bom.updated_by = user_id
            if bom.id is not None:
                affected_bom_ids.add(int(bom.id))

        if affected_bom_ids:
            await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                db,
                affected_bom_ids,
                updated_by=user_id,
            )

    @classmethod
    async def get_allocation_list_services(
        cls, db: AsyncSession, query_object: InboundAllocationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[InboundAllocationModel]:
        return await InboundAllocationDao.get_allocation_list(db, query_object, is_page)

    @classmethod
    async def get_allocation_detail_services(cls, db: AsyncSession, allocation_id: int) -> InboundAllocation | None:
        return await InboundAllocationDao.get_allocation_by_id(db, allocation_id)

    @classmethod
    async def get_mold_requirements_services(cls, db: AsyncSession, material_id: int) -> list[dict]:
        return await InboundAllocationDao.get_mold_bom_requirements(db, material_id)

    @classmethod
    async def allocate_to_mold_services(cls, db: AsyncSession, allocate_data: AllocateToMoldModel, user_id: int) -> None:
        from module_admin.dao.bom_dao import BomDao
        from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
        from module_admin.service.bom_service import BomService

        inbound_detail = await MaterialInboundDetailDao.get_material_inbound_detail_by_id(db, allocate_data.inbound_detail_id)
        if not inbound_detail:
            raise ValueError('入库明细不存在')

        allocations: list[InboundAllocation] = []
        affected_bom_ids: set[int] = set()

        for allocation in allocate_data.allocations:
            quantity = Decimal(str(allocation.get('quantity', 0)))
            if quantity <= 0:
                continue

            allocation_entity = InboundAllocation(
                inbound_id=inbound_detail.inbound_id,
                inbound_no=inbound_detail.inbound_no,
                inbound_detail_id=allocate_data.inbound_detail_id,
                material_id=inbound_detail.material_id,
                material_no=inbound_detail.material_no,
                material_name=inbound_detail.material_name,
                specification=inbound_detail.specification,
                unit=inbound_detail.unit,
                allocated_quantity=quantity,
                mold_id=allocation.get('mold_id'),
                mold_no=allocation.get('mold_no'),
                mold_name=allocation.get('mold_name'),
                bom_id=allocation.get('bom_id'),
                bom_no=allocation.get('bom_no'),
                batch_no=inbound_detail.batch_no,
                status=0,
                created_at=datetime.now(),
                created_by=user_id,
            )
            allocations.append(allocation_entity)

            bom_id = allocation.get('bom_id')
            if bom_id is None:
                continue

            bom = await BomDao.get_bom_by_id(db, int(bom_id))
            if not bom:
                continue

            bom.allocated_quantity = Decimal(str(bom.allocated_quantity or 0)) + quantity
            bom.updated_at = datetime.now()
            bom.updated_by = user_id
            if bom.id is not None:
                affected_bom_ids.add(int(bom.id))

        if allocations:
            await InboundAllocationDao.add_allocations_dao(db, allocations)
        if affected_bom_ids:
            await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                db,
                affected_bom_ids,
                updated_by=user_id,
            )

        await db.commit()

    @classmethod
    async def delete_allocation_services(cls, db: AsyncSession, delete_data: DeleteInboundAllocationModel) -> None:
        allocation_id_list = delete_data.ids.split(',') if delete_data.ids else []
        if allocation_id_list:
            allocation_ids = [int(allocation_id) for allocation_id in allocation_id_list]
            allocations = await InboundAllocationDao.get_allocations_by_ids(db, allocation_ids)
            await cls._rollback_bom_allocations(db, allocations)
            await InboundAllocationDao.delete_allocation_dao(db, allocation_ids)
            await db.commit()
