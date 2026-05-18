from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import CrudResponseModel, PageModel
from exceptions.exception import ServiceException
from module_ai.dao.ai_skill_dao import AiSkillDao
from module_ai.dao.ai_skill_tool_dao import AiSkillToolDao
from module_ai.entity.do.ai_skill_tool_do import AiSkillTool
from module_ai.entity.vo.ai_skill_vo import (
    AiSkillModel,
    AiSkillPageQueryModel,
    AiSkillToolModel,
    AiSkillToolStatusModel,
    DeleteAiSkillModel,
)
from module_ai.service.entity_runtime.entity_action_runtime_service import EntityActionRuntimeService
from module_ai.service.workflow_runtime.contract_data_skill import ContractDataSkillService
from module_ai.service.workflow_runtime.contract_import_skill import ContractImportWorkflowSkillService
from module_ai.service.workflow_runtime.risk_warning_skill import RiskWarningSkillService
from utils.common_util import CamelCaseUtil


class AiSkillService:
    """
    AI skill service.
    """

    @classmethod
    def _builtin_skill_map(cls) -> dict[str, AiSkillModel]:
        skills = [
            ContractImportWorkflowSkillService.build_builtin_skill(),
            ContractDataSkillService.build_builtin_skill(),
            RiskWarningSkillService.build_builtin_skill(),
        ]
        return {skill.skill_code: skill for skill in skills}

    @classmethod
    def _management_builtin_skills(cls) -> list[AiSkillModel]:
        skills = [
            ContractDataSkillService.build_builtin_skill(),
            ContractImportWorkflowSkillService.build_builtin_skill(),
            RiskWarningSkillService.build_builtin_skill(),
        ]
        return sorted(skills, key=lambda item: (item.skill_sort or 0, item.skill_name or ''))

    @classmethod
    def _management_builtin_skill_map_by_id(cls) -> dict[int, AiSkillModel]:
        return {int(skill.skill_id): skill for skill in cls._management_builtin_skills() if skill.skill_id is not None}

    @classmethod
    def _matches_management_query(cls, skill: AiSkillModel, query_object: AiSkillPageQueryModel) -> bool:
        if query_object.skill_id and skill.skill_id != query_object.skill_id:
            return False
        if query_object.skill_name and query_object.skill_name not in str(skill.skill_name or ''):
            return False
        if query_object.skill_code and query_object.skill_code not in str(skill.skill_code or ''):
            return False
        if query_object.skill_type and query_object.skill_type != skill.skill_type:
            return False
        if query_object.status and query_object.status != skill.status:
            return False
        return True

    @classmethod
    async def get_ai_skill_list_services(
        cls,
        query_db: AsyncSession,
        query_object: AiSkillPageQueryModel,
        data_scope_sql: ColumnElement,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        if is_page:
            skills = [skill.model_dump(by_alias=True) for skill in cls._management_builtin_skills() if cls._matches_management_query(skill, query_object)]
            page_num = max(1, int(query_object.page_num or 1))
            page_size = max(1, int(query_object.page_size or 10))
            start = (page_num - 1) * page_size
            end = start + page_size
            total = len(skills)
            return PageModel(
                rows=skills[start:end],
                pageNum=page_num,
                pageSize=page_size,
                total=total,
                hasNext=end < total,
            )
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
        builtin_skill = cls._management_builtin_skill_map_by_id().get(int(skill_id))
        if builtin_skill:
            return builtin_skill
        ai_skill = await AiSkillDao.get_ai_skill_detail_by_id(query_db, skill_id=skill_id)
        return AiSkillModel(**CamelCaseUtil.transform_result(ai_skill)) if ai_skill else AiSkillModel()

    @classmethod
    async def ai_skill_detail_by_code_services(cls, query_db: AsyncSession, skill_code: str) -> AiSkillModel:
        ai_skill = await AiSkillDao.get_ai_skill_detail_by_code(query_db, skill_code=skill_code)
        if ai_skill:
            return AiSkillModel(**CamelCaseUtil.transform_result(ai_skill))
        return cls._builtin_skill_map().get(skill_code, AiSkillModel())

    @classmethod
    async def get_ai_skill_all_services(
        cls, query_db: AsyncSession, data_scope_sql: ColumnElement
    ) -> list[dict[str, Any]]:
        return [skill.model_dump(by_alias=True) for skill in cls._management_builtin_skills()]

    @classmethod
    async def get_skill_tools_services(cls, query_db: AsyncSession, skill_code: str) -> list[dict[str, Any]]:
        skill = await cls.ai_skill_detail_by_code_services(query_db, skill_code)
        if not skill.skill_code:
            raise ServiceException(message='技能不存在')

        configs = {
            item.tool_code: item
            for item in await AiSkillToolDao.get_skill_tool_configs(query_db, skill.skill_code)
        }
        tools = cls._build_skill_tools(query_db, skill)
        result = []
        for tool in tools:
            tool_code = cls._tool_code(tool)
            config = configs.get(tool_code)
            status = config.status if config else '0'
            result.append(
                AiSkillToolModel(
                    skillCode=skill.skill_code,
                    toolCode=tool_code,
                    toolName=tool_code,
                    displayName=cls._tool_display_name(skill.skill_code, tool_code),
                    description=getattr(tool, 'description', None),
                    status=status,
                    enabled=status == '0',
                    builtinFlag='Y',
                    schema=cls._tool_schema(tool),
                ).model_dump(by_alias=True)
            )
        return result

    @classmethod
    async def update_skill_tool_status_services(
        cls,
        query_db: AsyncSession,
        skill_code: str,
        tool_code: str,
        status_model: AiSkillToolStatusModel,
        current_user_name: str | None = None,
    ) -> CrudResponseModel:
        skill = await cls.ai_skill_detail_by_code_services(query_db, skill_code)
        if not skill.skill_code:
            raise ServiceException(message='技能不存在')

        tool_codes = {cls._tool_code(tool) for tool in cls._build_skill_tools(query_db, skill)}
        if tool_code not in tool_codes:
            raise ServiceException(message='工具不存在')

        config = await AiSkillToolDao.get_skill_tool_config(query_db, skill_code, tool_code)
        now = datetime.now()
        user_name = current_user_name or ''
        if config:
            config.status = status_model.status
            config.update_by = user_name
            config.update_time = now
        else:
            await AiSkillToolDao.add_skill_tool_config(
                query_db,
                AiSkillTool(
                    skill_code=skill_code,
                    tool_code=tool_code,
                    status=status_model.status,
                    create_by=user_name,
                    update_by=user_name,
                    create_time=now,
                    update_time=now,
                ),
            )
        await query_db.commit()
        return CrudResponseModel(is_success=True, message='更新成功')

    @classmethod
    async def filter_enabled_tools(cls, query_db: AsyncSession, skill: AiSkillModel | None, tools: list[Any]) -> list[Any]:
        if not skill or not skill.skill_code or not tools:
            return tools
        configs = {
            item.tool_code: item
            for item in await AiSkillToolDao.get_skill_tool_configs(query_db, skill.skill_code)
        }
        return [tool for tool in tools if configs.get(cls._tool_code(tool), None) is None or configs[cls._tool_code(tool)].status == '0']

    @classmethod
    async def _check_skill_code_unique(
        cls, query_db: AsyncSession, skill_code: str | None, exclude_skill_id: int | None
    ) -> None:
        if not skill_code:
            return
        skill = await AiSkillDao.get_ai_skill_detail_by_code(query_db, skill_code)
        if skill and skill.skill_id != exclude_skill_id:
            raise ServiceException(message='技能编码已存在')

    @classmethod
    def _build_skill_tools(cls, query_db: AsyncSession, skill: AiSkillModel) -> list[Any]:
        if ContractDataSkillService.supports_skill(skill):
            return ContractDataSkillService.build_tools(query_db, skill)
        if RiskWarningSkillService.supports_skill(skill):
            return RiskWarningSkillService.build_tools(query_db, skill)
        if ContractImportWorkflowSkillService.supports_skill(skill):
            return ContractImportWorkflowSkillService.build_tools(skill)
        if EntityActionRuntimeService.SUPPORTED_SKILL_CODE == skill.skill_code:
            return EntityActionRuntimeService.build_tools(query_db, skill)
        return []

    @staticmethod
    def _tool_code(tool: Any) -> str:
        return str(getattr(tool, 'name', None) or getattr(tool, '__name__', None) or tool.__class__.__name__)

    @staticmethod
    def _tool_schema(tool: Any) -> dict[str, Any] | None:
        args_schema = getattr(tool, 'args_schema', None)
        if args_schema and hasattr(args_schema, 'model_json_schema'):
            return args_schema.model_json_schema()
        args = getattr(tool, 'args', None)
        if isinstance(args, dict):
            return {'type': 'object', 'properties': args}
        return None

    @staticmethod
    def _tool_display_name(skill_code: str | None, tool_code: str) -> str:
        names = {
            RiskWarningSkillService.SUPPORTED_SKILL_CODE: {
                'resolve_business_context': '业务对象上下文解析',
                'diagnose_risk_warning_domains': '业务域状态诊断',
                'analyze_work_order_risk': '工单风险分析',
                'analyze_object_risk': '对象层级风险分析',
            },
            ContractDataSkillService.SUPPORTED_SKILL_CODE: {
                'list_contract_domain_capabilities': '合同域能力清单',
                'query_contracts': '合同查询',
                'get_contract_detail': '合同详情查询',
                'get_contract_progress': '合同履约进度查询',
                'get_contract_changes': '合同变更查询',
                'get_contract_payment_plans': '合同付款计划查询',
                'get_contract_payment_records': '合同收付款记录查询',
                'get_contract_projects': '合同项目查询',
                'get_contract_molds': '合同模具查询',
                'get_contract_parts': '合同零件查询',
                'project_to_contract': '项目追溯合同',
                'mold_to_contract': '模具追溯合同',
                'part_to_contract': '零件追溯合同',
                'list_rows': '数据表查询',
                'get_row': '单条数据查询',
                'create_row': '新增数据草稿',
                'update_row': '修改数据草稿',
                'delete_row': '删除数据草稿',
                'describe_entity': '实体结构说明',
            },
            EntityActionRuntimeService.SUPPORTED_SKILL_CODE: {
                'list_rows': '数据表查询',
                'get_row': '单条数据查询',
                'create_row': '新增数据草稿',
                'update_row': '修改数据草稿',
                'delete_row': '删除数据草稿',
                'describe_entity': '实体结构说明',
            },
        }
        return names.get(skill_code or '', {}).get(tool_code, tool_code)
