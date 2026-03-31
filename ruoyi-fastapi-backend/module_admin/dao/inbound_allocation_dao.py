from typing import Any

from sqlalchemy import delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.vo.inbound_allocation_vo import (
    InboundAllocationModel,
    InboundAllocationPageQueryModel,
    MoldBomRequirementModel,
)


class InboundAllocationDao:
    @classmethod
    async def get_allocation_list(cls, db: AsyncSession, query_object: InboundAllocationPageQueryModel, is_page: bool = False) -> PageModel | list[InboundAllocationModel]:
        query = select(InboundAllocation)
        if query_object.inbound_id:
            query = query.where(InboundAllocation.inbound_id == query_object.inbound_id)
        if query_object.inbound_no:
            query = query.where(InboundAllocation.inbound_no.like(f'%{query_object.inbound_no}%'))
        if query_object.material_no:
            query = query.where(InboundAllocation.material_no.like(f'%{query_object.material_no}%'))
        if query_object.material_name:
            query = query.where(InboundAllocation.material_name.like(f'%{query_object.material_name}%'))
        if query_object.mold_no:
            query = query.where(InboundAllocation.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            query = query.where(InboundAllocation.mold_name.like(f'%{query_object.mold_name}%'))
        if query_object.status is not None:
            query = query.where(InboundAllocation.status == query_object.status)
        query = query.order_by(InboundAllocation.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(InboundAllocation)
            if query_object.inbound_id:
                count_query = count_query.where(InboundAllocation.inbound_id == query_object.inbound_id)
            if query_object.inbound_no:
                count_query = count_query.where(InboundAllocation.inbound_no.like(f'%{query_object.inbound_no}%'))
            if query_object.material_no:
                count_query = count_query.where(InboundAllocation.material_no.like(f'%{query_object.material_no}%'))
            if query_object.material_name:
                count_query = count_query.where(InboundAllocation.material_name.like(f'%{query_object.material_name}%'))
            if query_object.mold_no:
                count_query = count_query.where(InboundAllocation.mold_no.like(f'%{query_object.mold_no}%'))
            if query_object.mold_name:
                count_query = count_query.where(InboundAllocation.mold_name.like(f'%{query_object.mold_name}%'))
            if query_object.status is not None:
                count_query = count_query.where(InboundAllocation.status == query_object.status)
            total = await db.scalar(count_query) or 0
            query = query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            records = (await db.execute(query)).scalars().all()
            has_next = total > query_object.page_num * query_object.page_size
            return PageModel(
                rows=[InboundAllocationModel.model_validate(r) for r in records],
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next
            )
        else:
            records = (await db.execute(query)).scalars().all()
            return [InboundAllocationModel.model_validate(r) for r in records]

    @classmethod
    async def get_allocation_by_id(cls, db: AsyncSession, allocation_id: int) -> InboundAllocation | None:
        allocation = await db.execute(select(InboundAllocation).where(InboundAllocation.id == allocation_id))
        return allocation.scalar_one_or_none()

    @classmethod
    async def add_allocation_dao(cls, db: AsyncSession, allocation: InboundAllocation) -> InboundAllocation:
        db.add(allocation)
        await db.flush()
        return allocation

    @classmethod
    async def add_allocations_dao(cls, db: AsyncSession, allocations: list[InboundAllocation]) -> None:
        db.add_all(allocations)

    @classmethod
    async def update_allocation_dao(cls, db: AsyncSession, allocation: dict) -> None:
        await db.execute(
            InboundAllocation.__table__.update().where(InboundAllocation.id == allocation['id']).values(**allocation)
        )

    @classmethod
    async def delete_allocation_dao(cls, db: AsyncSession, allocation_ids: list[int]) -> None:
        await db.execute(delete(InboundAllocation).where(InboundAllocation.id.in_(allocation_ids)))

    @classmethod
    async def delete_by_inbound_detail_dao(cls, db: AsyncSession, inbound_detail_id: int) -> None:
        await db.execute(delete(InboundAllocation).where(InboundAllocation.inbound_detail_id == inbound_detail_id))

    @classmethod
    async def get_mold_bom_requirements(cls, db: AsyncSession, material_id: int) -> list[dict]:
        from module_admin.entity.do.bom_do import Bom
        from module_admin.entity.do.mold_do import Mold

        query = select(Bom, Mold).join(Mold, Bom.mold_id == Mold.id).where(
            Bom.material_id == material_id,
            Bom.is_deleted == 0,
            Mold.is_deleted == 0,
            Bom.shortage_quantity > 0
        ).order_by(Mold.priority.desc(), Bom.created_at.asc())

        results = (await db.execute(query)).all()
        requirements = []
        for bom, mold in results:
            requirements.append({
                'mold_id': mold.id,
                'mold_no': mold.mold_no,
                'mold_name': mold.mold_name,
                'bom_id': bom.id,
                'bom_no': bom.bom_no,
                'material_id': bom.material_id,
                'material_no': bom.material_no,
                'material_name': bom.material_name,
                'specification': bom.specification,
                'unit': bom.unit,
                'required_quantity': bom.required_quantity,
                'purchased_quantity': bom.purchased_quantity,
                'allocated_quantity': bom.allocated_quantity,
                'shortage_quantity': bom.shortage_quantity
            })
        return requirements
