from sqlalchemy import and_, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.part_nc_requirement_do import PartNcRequirement
from module_admin.entity.vo.part_nc_requirement_vo import PartNcRequirementModel


class PartNcRequirementDao:
    @classmethod
    async def has_operation_id_column(cls, db: AsyncSession) -> bool:
        result = await db.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'part_nc_requirement'
                  AND column_name = 'operation_id'
                LIMIT 1
                """
            )
        )
        return result.scalar() is not None

    @classmethod
    async def get_by_id(cls, db: AsyncSession, requirement_id: int) -> PartNcRequirement | None:
        return (
            await db.execute(
                select(PartNcRequirement).where(PartNcRequirement.id == requirement_id, PartNcRequirement.is_deleted == 0)
            )
        ).scalars().first()

    @classmethod
    async def get_list_by_part_id(cls, db: AsyncSession, part_id: int) -> list[dict]:
        has_operation_id = await cls.has_operation_id_column(db)
        if has_operation_id:
            result = await db.execute(
                select(
                    PartNcRequirement,
                    Operation.operation_no.label('operation_no'),
                    Operation.operation_name.label('operation_name'),
                )
                .outerjoin(Operation, PartNcRequirement.operation_id == Operation.id)
                .where(PartNcRequirement.part_id == part_id, PartNcRequirement.is_deleted == 0)
                .order_by(
                    PartNcRequirement.operation_id.asc().nullslast(),
                    PartNcRequirement.requirement_type.asc(),
                    PartNcRequirement.requirement_code.asc(),
                    PartNcRequirement.id.asc(),
                )
            )
            rows: list[dict] = []
            for requirement, operation_no, operation_name in result.all():
                payload = {
                    **requirement.__dict__,
                    'operation_no': operation_no,
                    'operation_name': operation_name,
                }
                payload.pop('_sa_instance_state', None)
                rows.append(payload)
            return rows

        result = await db.execute(
            select(PartNcRequirement)
            .where(PartNcRequirement.part_id == part_id, PartNcRequirement.is_deleted == 0)
            .order_by(
                PartNcRequirement.requirement_type.asc(),
                PartNcRequirement.requirement_code.asc(),
                PartNcRequirement.id.asc(),
            )
        )
        rows: list[dict] = []
        for requirement in result.scalars().all():
            payload = {
                **requirement.__dict__,
                'operation_id': None,
                'operation_no': None,
                'operation_name': None,
            }
            payload.pop('_sa_instance_state', None)
            rows.append(payload)
        return rows

    @classmethod
    async def add_dao(cls, db: AsyncSession, requirement: PartNcRequirementModel) -> PartNcRequirement:
        exclude_fields = {'id', 'created_at', 'updated_at'}
        if not await cls.has_operation_id_column(db):
            exclude_fields.update({'operation_id', 'operation_no', 'operation_name'})
        db_requirement = PartNcRequirement(
            **requirement.model_dump(exclude=exclude_fields, exclude_none=True)
        )
        db.add(db_requirement)
        await db.flush()
        return db_requirement

    @classmethod
    async def edit_dao(cls, db: AsyncSession, requirement: dict) -> None:
        if not await cls.has_operation_id_column(db):
            requirement.pop('operation_id', None)
        requirement.pop('operation_no', None)
        requirement.pop('operation_name', None)
        await db.execute(update(PartNcRequirement).where(PartNcRequirement.id == requirement.get('id')).values(**requirement))

    @classmethod
    async def delete_dao(cls, db: AsyncSession, requirement_ids: list[int]) -> None:
        await db.execute(
            update(PartNcRequirement).where(PartNcRequirement.id.in_(requirement_ids)).values(is_deleted=1)
        )

    @classmethod
    async def soft_delete_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> None:
        if not part_ids:
            return
        await db.execute(
            update(PartNcRequirement)
            .where(PartNcRequirement.part_id.in_(part_ids), PartNcRequirement.is_deleted == 0)
            .values(is_deleted=1)
        )

    @classmethod
    async def soft_delete_by_part_source(
        cls,
        db: AsyncSession,
        part_id: int,
        source_type: str,
        source_codes: list[str] | None = None,
    ) -> None:
        conditions = [
            PartNcRequirement.part_id == part_id,
            PartNcRequirement.source_type == source_type,
            PartNcRequirement.is_deleted == 0,
        ]
        if source_codes:
            conditions.append(PartNcRequirement.source_code.in_(source_codes))
        await db.execute(update(PartNcRequirement).where(and_(*conditions)).values(is_deleted=1))

    @classmethod
    async def build_summary_map(cls, db: AsyncSession, part_ids: list[int]) -> dict[int, dict]:
        if not part_ids:
            return {}
        result = await db.execute(
            select(
                PartNcRequirement.part_id.label('part_id'),
                func.count(PartNcRequirement.id).label('requirement_count'),
                func.string_agg(func.distinct(PartNcRequirement.requirement_code), ',').label('requirement_codes'),
            )
            .where(PartNcRequirement.part_id.in_(part_ids), PartNcRequirement.is_deleted == 0)
            .group_by(PartNcRequirement.part_id)
        )
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['part_id']): row for row in rows if row.get('part_id') is not None}
