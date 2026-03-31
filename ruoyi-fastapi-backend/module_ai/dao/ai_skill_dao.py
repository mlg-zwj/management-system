from typing import Any

from sqlalchemy import ColumnElement, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_ai.entity.do.ai_skill_do import AiSkills
from module_ai.entity.vo.ai_skill_vo import AiSkillModel, AiSkillPageQueryModel
from utils.page_util import PageUtil


class AiSkillDao:
    """
    AI skill DAO.
    """

    @classmethod
    async def get_ai_skill_detail_by_id(cls, db: AsyncSession, skill_id: int) -> AiSkills | None:
        return (await db.execute(select(AiSkills).where(AiSkills.skill_id == skill_id))).scalars().first()

    @classmethod
    async def get_ai_skill_detail_by_code(cls, db: AsyncSession, skill_code: str) -> AiSkills | None:
        return (await db.execute(select(AiSkills).where(AiSkills.skill_code == skill_code))).scalars().first()

    @classmethod
    async def get_ai_skill_list(
        cls, db: AsyncSession, query_object: AiSkillPageQueryModel, data_scope_sql: ColumnElement, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(AiSkills)
            .where(
                AiSkills.skill_id == query_object.skill_id if query_object.skill_id else True,
                AiSkills.skill_name.like(f'%{query_object.skill_name}%') if query_object.skill_name else True,
                AiSkills.skill_code.like(f'%{query_object.skill_code}%') if query_object.skill_code else True,
                AiSkills.skill_type == query_object.skill_type if query_object.skill_type else True,
                AiSkills.status == query_object.status if query_object.status else True,
                data_scope_sql,
            )
            .order_by(AiSkills.skill_sort, AiSkills.skill_id)
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_ai_skill_dao(cls, db: AsyncSession, ai_skill: AiSkillModel) -> AiSkills:
        db_skill = AiSkills(**ai_skill.model_dump(exclude_unset=True))
        db.add(db_skill)
        await db.flush()
        return db_skill

    @classmethod
    async def edit_ai_skill_dao(cls, db: AsyncSession, ai_skill: dict) -> None:
        await db.execute(update(AiSkills), [ai_skill])

    @classmethod
    async def delete_ai_skill_dao(cls, db: AsyncSession, ai_skill: AiSkillModel) -> None:
        await db.execute(delete(AiSkills).where(AiSkills.skill_id.in_([ai_skill.skill_id])))
