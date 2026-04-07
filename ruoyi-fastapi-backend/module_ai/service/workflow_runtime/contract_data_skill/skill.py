import json
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from module_ai.service.entity_runtime.entity_action_runtime_service import EntityActionRuntimeService

from .domain_tool_service import ContractDomainToolService
from .skill_doc_loader import ContractDataSkillDocLoader


class ContractDataSkillService:
    SUPPORTED_SKILL_CODE = 'contract_data_management'

    @classmethod
    def build_builtin_skill(cls) -> AiSkillModel:
        manifest = cls.get_manifest()
        return AiSkillModel(
            skillId=-1002,
            skillName=manifest['skill_name'],
            skillCode=manifest['skill_code'],
            skillType=manifest['skill_type'],
            skillSort=manifest['skill_sort'],
            description=manifest['description'],
            triggerHint=manifest['trigger_hint'],
            confirmRequired='Y',
            builtinFlag='Y',
            allowedTables=json.dumps(manifest.get('allowed_tables') or [], ensure_ascii=False),
            status='0',
            updateTime=datetime(2026, 4, 5, 0, 0, 0),
            remark='system builtin contract data skill',
        )

    @classmethod
    def get_manifest(cls) -> dict[str, Any]:
        return ContractDataSkillDocLoader.load_manifest()

    @classmethod
    def supports_skill(cls, skill: AiSkillModel | None) -> bool:
        return bool(skill and skill.skill_code == cls.SUPPORTED_SKILL_CODE)

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel | None) -> list[Any]:
        if not cls.supports_skill(skill):
            return []
        runtime_tools = EntityActionRuntimeService.build_tools(
            query_db, cls._build_runtime_compatible_skill(skill, allowed_tables=['contract'])
        )
        return [*ContractDomainToolService.build_tools(query_db, skill), *runtime_tools]

    @classmethod
    def build_skill_prompt(cls, skill: AiSkillModel | None) -> str:
        if not cls.supports_skill(skill):
            return ''
        custom_prompt = ContractDataSkillDocLoader.load_prompt()
        runtime_prompt = EntityActionRuntimeService.build_skill_prompt(
            cls._build_runtime_compatible_skill(skill, allowed_tables=['contract'])
        )
        return '\n\n'.join(item for item in [custom_prompt, runtime_prompt] if item)

    @classmethod
    def build_fallback_ui_actions(cls, user_message: str, attachment_paths: list[str] | None = None) -> list[dict[str, Any]]:
        return ContractDomainToolService.build_fallback_ui_actions(user_message)

    @classmethod
    def should_route(cls, user_message: str | None, attachment_paths: list[str] | None = None) -> bool:
        message = (user_message or '').strip()
        if not message:
            return False

        normalized = message.lower().replace(' ', '')
        normalized_paths = [str(item or '').lower() for item in (attachment_paths or []) if item]
        keywords = [str(item).lower().replace(' ', '') for item in cls.get_manifest().get('keywords', [])]
        if any(keyword in normalized for keyword in keywords):
            return True

        crud_tokens = (
            '查看',
            '查询',
            '查找',
            '列出',
            '显示',
            '看下',
            '查下',
            '新增',
            '创建',
            '录入',
            '添加',
            '修改',
            '更新',
            '编辑',
            '删除',
            '删掉',
            '移除',
        )
        analysis_tokens = (
            '详情',
            '信息',
            '内容',
            '状态',
            '金额',
            '供应商',
            '签署',
            '条款',
            '分析',
            '汇总',
            '进度',
            '关联项目',
            '变更',
            '付款',
            '回款',
            '模具',
            '零件',
            '属于哪个合同',
            '所属合同',
            '挂在哪个合同',
            '有哪些功能',
        )
        import_tokens = ('导入', '上传', '解析', '识别', '预览', '确认导入', '导出')
        if '合同' in message and any(token in message for token in crud_tokens):
            return True

        if '合同' in message and any(token in message for token in analysis_tokens) and not any(
            token in message for token in import_tokens
        ):
            return True

        reverse_trace_tokens = ('属于哪个合同', '所属合同', '挂在哪个合同', '对应哪个合同', '反查合同')
        if any(entity in message for entity in ('项目', '模具', '零件')) and any(
            token in message for token in reverse_trace_tokens
        ):
            return True

        if any(entity in message for entity in ('项目', '模具', '零件')) and '合同' in message:
            return True

        if any(token in normalized for token in ('contract_no', 'contractno', 'contractid', 'contract_id')):
            return True

        if normalized_paths and any(any(token in path for token in ('合同', 'contract')) for path in normalized_paths):
            if any(token in message for token in ('查看', '分析', '总结', '梳理', '说明', '解读')):
                return True

        return False

    @classmethod
    def _build_runtime_compatible_skill(
        cls, skill: AiSkillModel, allowed_tables: list[str] | None = None
    ) -> AiSkillModel:
        return skill.model_copy(
            update={
                'skill_code': EntityActionRuntimeService.SUPPORTED_SKILL_CODE,
                'allowed_tables': json.dumps(allowed_tables or ['contract'], ensure_ascii=False),
            }
        )
