from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import CrudResponseModel, PageModel
from exceptions.exception import ServiceException
from module_ai.dao.ai_skill_dao import AiSkillDao
from module_ai.entity.vo.ai_skill_vo import AiSkillModel, AiSkillPageQueryModel, DeleteAiSkillModel
from utils.common_util import CamelCaseUtil


class AiSkillService:
    """
    AI skill service.
    """

    @classmethod
    async def get_ai_skill_list_services(
        cls,
        query_db: AsyncSession,
        query_object: AiSkillPageQueryModel,
        data_scope_sql: ColumnElement,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        return await AiSkillDao.get_ai_skill_list(query_db, query_object, data_scope_sql, is_page)

    @classmethod
    async def check_ai_skill_data_scope_services(
        cls, query_db: AsyncSession, skill_id: int, data_scope_sql: ColumnElement
    ) -> CrudResponseModel:
        ai_skills = await AiSkillDao.get_ai_skill_list(
            query_db, AiSkillPageQueryModel(skillId=skill_id), data_scope_sql, is_page=False
        )
        if ai_skills:
            return CrudResponseModel(is_success=True, message='校验通过')
        raise ServiceException(message='没有权限访问该技能数据')

    @classmethod
    async def add_ai_skill_services(cls, query_db: AsyncSession, page_object: AiSkillModel) -> CrudResponseModel:
        await cls._check_skill_code_unique(query_db, page_object.skill_code, exclude_skill_id=None)
        try:
            await AiSkillDao.add_ai_skill_dao(query_db, page_object)
            await query_db.commit()
            return CrudResponseModel(is_success=True, message='新增成功')
        except Exception as exc:
            await query_db.rollback()
            raise exc

    @classmethod
    async def edit_ai_skill_services(cls, query_db: AsyncSession, page_object: AiSkillModel) -> CrudResponseModel:
        skill_info = await cls.ai_skill_detail_services(query_db, page_object.skill_id)
        if not skill_info.skill_id:
            raise ServiceException(message='技能不存在')

        if skill_info.builtin_flag == 'Y' and page_object.skill_code and page_object.skill_code != skill_info.skill_code:
            raise ServiceException(message='内置技能编码不允许修改')

        await cls._check_skill_code_unique(query_db, page_object.skill_code, exclude_skill_id=page_object.skill_id)

        try:
            await AiSkillDao.edit_ai_skill_dao(query_db, page_object.model_dump(exclude_unset=True))
            await query_db.commit()
            return CrudResponseModel(is_success=True, message='修改成功')
        except Exception as exc:
            await query_db.rollback()
            raise exc

    @classmethod
    async def delete_ai_skill_services(
        cls, query_db: AsyncSession, page_object: DeleteAiSkillModel
    ) -> CrudResponseModel:
        if not page_object.skill_ids:
            raise ServiceException(message='缺少技能ID')

        skill_id_list = page_object.skill_ids.split(',')
        try:
            for skill_id in skill_id_list:
                skill_info = await cls.ai_skill_detail_services(query_db, int(skill_id))
                if not skill_info.skill_id:
                    continue
                if skill_info.builtin_flag == 'Y':
                    raise ServiceException(message=f'内置技能[{skill_info.skill_name}]不允许删除')
                await AiSkillDao.delete_ai_skill_dao(query_db, AiSkillModel(skillId=skill_id))
            await query_db.commit()
            return CrudResponseModel(is_success=True, message='删除成功')
        except Exception as exc:
            await query_db.rollback()
            raise exc

    @classmethod
    async def ai_skill_detail_services(cls, query_db: AsyncSession, skill_id: int) -> AiSkillModel:
        ai_skill = await AiSkillDao.get_ai_skill_detail_by_id(query_db, skill_id=skill_id)
        return AiSkillModel(**CamelCaseUtil.transform_result(ai_skill)) if ai_skill else AiSkillModel()

    @classmethod
    async def ai_skill_detail_by_code_services(cls, query_db: AsyncSession, skill_code: str) -> AiSkillModel:
        ai_skill = await AiSkillDao.get_ai_skill_detail_by_code(query_db, skill_code=skill_code)
        return AiSkillModel(**CamelCaseUtil.transform_result(ai_skill)) if ai_skill else AiSkillModel()

    @classmethod
    async def get_ai_skill_all_services(
        cls, query_db: AsyncSession, data_scope_sql: ColumnElement
    ) -> list[dict[str, Any]]:
        return await cls.get_ai_skill_list_services(
            query_db,
            AiSkillPageQueryModel(status='0'),
            data_scope_sql,
            is_page=False,
        )

    @classmethod
    async def _check_skill_code_unique(
        cls, query_db: AsyncSession, skill_code: str | None, exclude_skill_id: int | None
    ) -> None:
        if not skill_code:
            return
        skill = await AiSkillDao.get_ai_skill_detail_by_code(query_db, skill_code)
        if skill and skill.skill_id != exclude_skill_id:
            raise ServiceException(message='技能编码已存在')
