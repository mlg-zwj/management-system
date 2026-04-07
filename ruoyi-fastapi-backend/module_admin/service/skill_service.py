from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.dao.skill_dao import SkillDao
from module_admin.entity.vo.skill_vo import SkillModel, SkillPageQueryModel, DeleteSkillModel
from exceptions.exception import ServiceWarning


class SkillService:
    """
    技能业务逻辑层
    """

    @classmethod
    async def get_list_services(cls, db: AsyncSession, query: SkillPageQueryModel, is_page: bool = False):
        """
        获取技能列表
        """
        return await SkillDao.get_list(db, query, is_page)

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, param: str):
        """
        获取技能详情
        """
        return await SkillDao.get_by_id(db, param)

    @classmethod
    async def add_services(cls, db: AsyncSession, model: SkillModel):
        """
        新增技能
        """
        # 校验技能名称是否唯一
        exist_skill = await SkillDao.get_by_id(db, model.name)
        if exist_skill:
            raise ServiceWarning(f'技能名称 {model.name} 已存在')

        await SkillDao.add(db, model)
        await db.commit()

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: SkillModel):
        """
        修改技能
        """
        exist_skill = await SkillDao.get_by_id(db, model.name)
        if not exist_skill:
            raise ServiceWarning(f'技能名称 {model.name} 不存在')

        await SkillDao.edit(db, model)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteSkillModel):
        """
        删除技能
        """
        id_list = delete_model.ids.split(',')
        if id_list:
            await SkillDao.delete_by_ids(db, id_list)
            await db.commit()
