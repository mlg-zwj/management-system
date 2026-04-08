from datetime import datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.equipment_do import Equipment
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.resource_do import Resource
from module_admin.entity.do.resource_skill_do import ResourceSkill
from module_admin.entity.do.skill_do import Skill
from module_admin.entity.vo.equipment_vo import EquipmentModel, EquipmentPageQueryModel
from utils.page_util import PageUtil


class EquipmentDao:
    @classmethod
    async def get_equipment_by_id(cls, db: AsyncSession, equipment_id: int) -> Equipment | None:
        return (await db.execute(select(Equipment).where(Equipment.id == equipment_id))).scalars().first()

    @classmethod
    async def get_equipment_by_code(
        cls, db: AsyncSession, equipment_code: str, include_deleted: bool = False
    ) -> Equipment | None:
        query = select(Equipment).where(Equipment.equipment_code == equipment_code)
        if not include_deleted:
            query = query.where(Equipment.is_deleted == 0)
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def get_equipment_list(
        cls, db: AsyncSession, query_object: EquipmentPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Equipment)
            .where(
                Equipment.equipment_code.like(f'%{query_object.equipment_code}%')
                if query_object.equipment_code
                else True,
                Equipment.equipment_name.like(f'%{query_object.equipment_name}%')
                if query_object.equipment_name
                else True,
                Equipment.category.like(f'%{query_object.category}%') if query_object.category else True,
                Equipment.status == query_object.status if query_object.status is not None else True,
                Equipment.is_deleted == 0,
            )
            .order_by(Equipment.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_equipment_dao(cls, db: AsyncSession, equipment: EquipmentModel) -> Equipment:
        db_equipment = Equipment(
            **equipment.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_equipment)
        await db.flush()
        return db_equipment

    @classmethod
    async def edit_equipment_dao(cls, db: AsyncSession, equipment: dict[str, Any]) -> None:
        await db.execute(update(Equipment).where(Equipment.id == equipment.get('id')).values(**equipment))

    @classmethod
    async def delete_equipment_dao(cls, db: AsyncSession, equipment_ids: list[int]) -> None:
        await db.execute(update(Equipment).where(Equipment.id.in_(equipment_ids)).values(is_deleted=1))

    @classmethod
    async def hard_delete_equipment_by_code(cls, db: AsyncSession, equipment_code: str) -> None:
        await db.execute(delete(Equipment).where(Equipment.equipment_code == equipment_code))

    @classmethod
    async def get_resource_equipment_by_name(cls, db: AsyncSession, resource_name: str) -> Resource | None:
        query = select(Resource).where(Resource.name == resource_name, Resource.type == 'default')
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def get_resource_equipment_list(cls, db: AsyncSession) -> list[Resource]:
        query = (
            select(Resource)
            .where(Resource.type == 'default')
            .order_by(Resource.lastmodified.desc(), Resource.name.asc())
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def add_resource_equipment_dao(cls, db: AsyncSession, resource_data: dict[str, Any]) -> Resource:
        db_resource = Resource(**resource_data)
        db.add(db_resource)
        await db.flush()
        return db_resource

    @classmethod
    async def edit_resource_equipment_dao(
        cls, db: AsyncSession, resource_name: str, resource_data: dict[str, Any]
    ) -> None:
        await db.execute(update(Resource).where(Resource.name == resource_name).values(**resource_data))

    @classmethod
    async def delete_resource_equipment_dao(cls, db: AsyncSession, resource_names: list[str]) -> None:
        await db.execute(delete(ResourceSkill).where(ResourceSkill.resource_id.in_(resource_names)))
        await db.execute(delete(Resource).where(Resource.name.in_(resource_names)))

    @classmethod
    async def get_operation_process_options(cls, db: AsyncSession) -> list[dict[str, str]]:
        query = (
            select(Operation.operation_no, Operation.operation_name)
            .where(Operation.is_deleted == 0, Operation.operation_no.isnot(None))
            .order_by(Operation.id.asc())
        )
        rows = (await db.execute(query)).all()
        options: list[dict[str, str]] = []
        seen: set[str] = set()
        for row in rows:
            operation_no, operation_name = row[0], row[1]
            code = (operation_no or '').strip()
            if not code or code in seen:
                continue
            seen.add(code)
            options.append({'value': code, 'label': operation_name or code})
        return options

    @classmethod
    async def get_skill_options(cls, db: AsyncSession) -> list[dict[str, str]]:
        query = select(Skill.name).order_by(Skill.name.asc())
        rows = (await db.execute(query)).all()
        options: list[dict[str, str]] = []
        seen: set[str] = set()
        for row in rows:
            name = str(row[0] or '').strip()
            if not name or name in seen:
                continue
            seen.add(name)
            options.append({'value': name, 'label': name})
        return options

    @classmethod
    async def get_resource_process_map(
        cls, db: AsyncSession, resource_names: list[str] | None = None
    ) -> dict[str, list[str]]:
        query = select(ResourceSkill.resource_id, ResourceSkill.skill_id).order_by(
            ResourceSkill.resource_id.asc(),
            ResourceSkill.priority.asc().nulls_last(),
            ResourceSkill.skill_id.asc(),
        )
        if resource_names:
            query = query.where(ResourceSkill.resource_id.in_(resource_names))
        rows = (await db.execute(query)).all()
        process_map: dict[str, list[str]] = {}
        for resource_id, skill_id in rows:
            if not resource_id or not skill_id:
                continue
            process_map.setdefault(str(resource_id), []).append(str(skill_id))
        return process_map

    @classmethod
    async def ensure_skill_records(
        cls, db: AsyncSession, skill_names: list[str], source: str = 'equipment_process'
    ) -> None:
        normalized = [name for name in skill_names if name]
        if not normalized:
            return
        existing = set(
            (await db.execute(select(Skill.name).where(Skill.name.in_(normalized)))).scalars().all()
        )
        for name in normalized:
            if name in existing:
                continue
            db.add(Skill(name=name, source=source, lastmodified=datetime.now()))
        await db.flush()

    @classmethod
    async def rename_resource_process_skills(cls, db: AsyncSession, old_name: str, new_name: str) -> None:
        if not old_name or not new_name or old_name == new_name:
            return
        await db.execute(
            update(ResourceSkill).where(ResourceSkill.resource_id == old_name).values(resource_id=new_name)
        )

    @classmethod
    async def replace_resource_process_skills(
        cls, db: AsyncSession, resource_name: str, skill_names: list[str]
    ) -> None:
        await db.execute(delete(ResourceSkill).where(ResourceSkill.resource_id == resource_name))
        for index, skill_name in enumerate(skill_names, start=1):
            db.add(
                ResourceSkill(
                    resource_id=resource_name,
                    skill_id=skill_name,
                    priority=index,
                    source='equipment_process',
                    lastmodified=datetime.now(),
                )
            )
        await db.flush()
