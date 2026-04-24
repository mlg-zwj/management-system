from typing import Any

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.inbound_allocation_vo import (
    InboundAllocationModel,
    InboundAllocationPageQueryModel,
    MoldBomRequirementModel,
)
from utils.common_util import CamelCaseUtil


class InboundAllocationDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            "ALTER TABLE inbound_allocation ADD COLUMN IF NOT EXISTS source_type VARCHAR(50)",
            "ALTER TABLE inbound_allocation ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50)",
            "ALTER TABLE inbound_allocation ADD COLUMN IF NOT EXISTS target_requirement_type VARCHAR(50)",
            "ALTER TABLE inbound_allocation ADD COLUMN IF NOT EXISTS target_requirement_id BIGINT",
            "ALTER TABLE inbound_allocation ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    async def get_allocation_list(cls, db: AsyncSession, query_object: InboundAllocationPageQueryModel, is_page: bool = False) -> PageModel | list[InboundAllocationModel]:
        await cls.ensure_schema(db)
        query = select(InboundAllocation)
        if query_object.inbound_id:
            query = query.where(InboundAllocation.inbound_id == query_object.inbound_id)
        if query_object.inbound_no:
            query = query.where(InboundAllocation.inbound_no.like(f'%{query_object.inbound_no}%'))
        if query_object.inbound_detail_id:
            query = query.where(InboundAllocation.inbound_detail_id == query_object.inbound_detail_id)
        if query_object.material_no:
            query = query.where(InboundAllocation.material_no.like(f'%{query_object.material_no}%'))
        if query_object.material_name:
            query = query.where(InboundAllocation.material_name.like(f'%{query_object.material_name}%'))
        if query_object.mold_no:
            query = query.where(InboundAllocation.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            query = query.where(InboundAllocation.mold_name.like(f'%{query_object.mold_name}%'))
        if query_object.part_name:
            query = query.where(InboundAllocation.part_name.like(f'%{query_object.part_name}%'))
        if query_object.target_requirement_type:
            query = query.where(InboundAllocation.target_requirement_type == query_object.target_requirement_type)
        if query_object.target_requirement_id is not None:
            query = query.where(InboundAllocation.target_requirement_id == query_object.target_requirement_id)
        if query_object.status is not None:
            query = query.where(InboundAllocation.status == query_object.status)
        query = query.order_by(InboundAllocation.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(InboundAllocation)
            if query_object.inbound_id:
                count_query = count_query.where(InboundAllocation.inbound_id == query_object.inbound_id)
            if query_object.inbound_no:
                count_query = count_query.where(InboundAllocation.inbound_no.like(f'%{query_object.inbound_no}%'))
            if query_object.inbound_detail_id:
                count_query = count_query.where(InboundAllocation.inbound_detail_id == query_object.inbound_detail_id)
            if query_object.material_no:
                count_query = count_query.where(InboundAllocation.material_no.like(f'%{query_object.material_no}%'))
            if query_object.material_name:
                count_query = count_query.where(InboundAllocation.material_name.like(f'%{query_object.material_name}%'))
            if query_object.mold_no:
                count_query = count_query.where(InboundAllocation.mold_no.like(f'%{query_object.mold_no}%'))
            if query_object.mold_name:
                count_query = count_query.where(InboundAllocation.mold_name.like(f'%{query_object.mold_name}%'))
            if query_object.part_name:
                count_query = count_query.where(InboundAllocation.part_name.like(f'%{query_object.part_name}%'))
            if query_object.target_requirement_type:
                count_query = count_query.where(InboundAllocation.target_requirement_type == query_object.target_requirement_type)
            if query_object.target_requirement_id is not None:
                count_query = count_query.where(InboundAllocation.target_requirement_id == query_object.target_requirement_id)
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
        await cls.ensure_schema(db)
        allocation = await db.execute(select(InboundAllocation).where(InboundAllocation.id == allocation_id))
        return allocation.scalar_one_or_none()

    @classmethod
    async def get_allocations_by_ids(cls, db: AsyncSession, allocation_ids: list[int]) -> list[InboundAllocation]:
        await cls.ensure_schema(db)
        if not allocation_ids:
            return []
        result = await db.execute(select(InboundAllocation).where(InboundAllocation.id.in_(allocation_ids)))
        return result.scalars().all()

    @classmethod
    async def get_allocations_by_inbound_detail_ids(
        cls, db: AsyncSession, inbound_detail_ids: list[int]
    ) -> list[InboundAllocation]:
        await cls.ensure_schema(db)
        if not inbound_detail_ids:
            return []
        result = await db.execute(
            select(InboundAllocation).where(InboundAllocation.inbound_detail_id.in_(inbound_detail_ids))
        )
        return result.scalars().all()

    @classmethod
    async def add_allocation_dao(cls, db: AsyncSession, allocation: InboundAllocation) -> InboundAllocation:
        await cls.ensure_schema(db)
        db.add(allocation)
        await db.flush()
        return allocation

    @classmethod
    async def add_allocations_dao(cls, db: AsyncSession, allocations: list[InboundAllocation]) -> None:
        await cls.ensure_schema(db)
        db.add_all(allocations)

    @classmethod
    async def update_allocation_dao(cls, db: AsyncSession, allocation: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            InboundAllocation.__table__.update().where(InboundAllocation.id == allocation['id']).values(**allocation)
        )

    @classmethod
    async def delete_allocation_dao(cls, db: AsyncSession, allocation_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(InboundAllocation).where(InboundAllocation.id.in_(allocation_ids)))

    @classmethod
    async def delete_by_inbound_detail_dao(cls, db: AsyncSession, inbound_detail_id: int) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(InboundAllocation).where(InboundAllocation.inbound_detail_id == inbound_detail_id))

    @classmethod
    async def get_target_requirements(cls, db: AsyncSession, material_id: int) -> list[dict]:
        await cls.ensure_schema(db)
        from module_admin.entity.do.bom_do import Bom
        from module_admin.entity.do.mold_do import Mold

        purchase_subquery = (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('purchased_quantity'),
            )
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

        query = (
            select(
                Mold.id.label('mold_id'),
                Mold.mold_no.label('mold_no'),
                Mold.mold_name.label('mold_name'),
                Part.id.label('part_id'),
                Part.part_no.label('part_no'),
                Part.part_name.label('part_name'),
                Bom.id.label('bom_id'),
                Bom.bom_no.label('bom_no'),
                text("'bom_requirement'").label('target_requirement_type'),
                Bom.id.label('target_requirement_id'),
                Bom.material_id.label('material_id'),
                Material.material_no.label('material_no'),
                func.coalesce(func.nullif(Bom.material_name, ''), Material.material_name).label('material_name'),
                func.coalesce(func.nullif(Bom.specification, ''), Material.specification).label('specification'),
                func.coalesce(func.nullif(Bom.unit, ''), Material.unit).label('unit'),
                func.coalesce(Bom.quantity, 0).label('required_quantity'),
                func.coalesce(purchase_subquery.c.purchased_quantity, 0).label('purchased_quantity'),
                func.coalesce(Bom.allocated_quantity, 0).label('allocated_quantity'),
                func.coalesce(Bom.shortage_quantity, 0).label('shortage_quantity'),
            )
            .join(Mold, Bom.mold_id == Mold.id)
            .outerjoin(Part, Bom.part_id == Part.id)
            .outerjoin(Material, Bom.material_id == Material.id)
            .outerjoin(purchase_subquery, purchase_subquery.c.bom_id == Bom.id)
            .where(
                Bom.material_id == material_id,
                Bom.is_deleted == 0,
                Mold.is_deleted == 0,
                Bom.shortage_quantity > 0,
            )
            .order_by(Mold.priority.desc(), Bom.created_at.asc())
        )

        results = (await db.execute(query)).mappings().all()
        requirements = [dict(row) for row in results]
        return CamelCaseUtil.transform_result(requirements)
