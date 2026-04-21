from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_requirement_do import MaterialRequirement, MaterialRequirementPartLink
from module_admin.entity.do.part_do import Part


class MaterialRequirementDao:
    @classmethod
    async def add_requirement_dao(cls, db: AsyncSession, payload: dict) -> MaterialRequirement:
        db_model = MaterialRequirement(**payload)
        db.add(db_model)
        await db.flush()
        return db_model

    @classmethod
    async def add_requirement_part_link_dao(cls, db: AsyncSession, payload: dict) -> MaterialRequirementPartLink:
        db_model = MaterialRequirementPartLink(**payload)
        db.add(db_model)
        await db.flush()
        return db_model

    @classmethod
    async def list_requirements_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[MaterialRequirement]:
        result = await db.execute(
            select(MaterialRequirement)
            .where(MaterialRequirement.mold_id == mold_id, MaterialRequirement.is_deleted == 0)
            .order_by(
                MaterialRequirement.scope_type.asc(),
                MaterialRequirement.shared_group_code.asc().nullslast(),
                MaterialRequirement.id.asc(),
            )
        )
        return list(result.scalars().all())

    @classmethod
    async def list_links_by_requirement_ids(cls, db: AsyncSession, requirement_ids: list[int]) -> list[dict]:
        if not requirement_ids:
            return []
        result = await db.execute(
            select(
                MaterialRequirementPartLink,
                Part.part_no.label('part_no'),
                Part.part_name.label('part_name'),
            )
            .outerjoin(Part, MaterialRequirementPartLink.part_id == Part.id)
            .where(
                MaterialRequirementPartLink.requirement_id.in_(requirement_ids),
                MaterialRequirementPartLink.is_deleted == 0,
            )
            .order_by(MaterialRequirementPartLink.requirement_id.asc(), MaterialRequirementPartLink.id.asc())
        )
        rows: list[dict] = []
        for link, part_no, part_name in result.all():
            payload = {
                **link.__dict__,
                'part_no': part_no,
                'part_name': part_name,
            }
            payload.pop('_sa_instance_state', None)
            rows.append(payload)
        return rows

    @classmethod
    async def soft_delete_by_mold_source(cls, db: AsyncSession, mold_id: int, source_type: str) -> None:
        result = await db.execute(
            select(MaterialRequirement.id).where(
                MaterialRequirement.mold_id == mold_id,
                MaterialRequirement.source_type == source_type,
                MaterialRequirement.is_deleted == 0,
            )
        )
        requirement_ids = [int(item) for item in result.scalars().all()]
        if requirement_ids:
            await db.execute(
                update(MaterialRequirementPartLink)
                .where(
                    MaterialRequirementPartLink.requirement_id.in_(requirement_ids),
                    MaterialRequirementPartLink.is_deleted == 0,
                )
                .values(is_deleted=1)
            )
        await db.execute(
            update(MaterialRequirement)
            .where(
                MaterialRequirement.mold_id == mold_id,
                MaterialRequirement.source_type == source_type,
                MaterialRequirement.is_deleted == 0,
            )
            .values(is_deleted=1)
        )
