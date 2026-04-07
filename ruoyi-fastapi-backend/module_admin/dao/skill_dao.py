from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.entity.do.skill_do import Skill
from module_admin.entity.vo.skill_vo import SkillModel, SkillPageQueryModel
from utils.page_util import PageUtil


class SkillDao:
    """
    技能数据访问层
    """

    @classmethod
    async def get_list(cls, db: AsyncSession, query: SkillPageQueryModel, is_page: bool = False):
        """
        获取技能列表
        """
        sql = select(Skill)

        if query.name:
            sql = sql.where(Skill.name.like(f'%{query.name}%'))
        if query.source:
            sql = sql.where(Skill.source == query.source)

        sql = sql.order_by(Skill.lastmodified.desc())

        if is_page:
            return await PageUtil.paginate(db, sql, query.page_num, query.page_size, is_page)
        else:
            result = await db.execute(sql)
            return result.scalars().all()

    @classmethod
    async def get_by_id(cls, db: AsyncSession, name: str):
        """
        根据名称获取技能详情
        """
        sql = select(Skill).where(Skill.name == name)
        result = await db.execute(sql)
        return result.scalars().first()

    @classmethod
    async def add(cls, db: AsyncSession, model: SkillModel):
        """
        新增技能
        """
        db_obj = Skill(**model.model_dump(exclude_unset=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, model: SkillModel):
        """
        修改技能
        """
        update_data = model.model_dump(exclude_unset=True, exclude={'name'})
        sql = update(Skill).where(Skill.name == model.name).values(**update_data)
        await db.execute(sql)
        await db.flush()

    @classmethod
    async def delete_by_ids(cls, db: AsyncSession, ids: list[str]):
        """
        删除技能
        """
        sql = delete(Skill).where(Skill.name.in_(ids))
        await db.execute(sql)
        await db.flush()
