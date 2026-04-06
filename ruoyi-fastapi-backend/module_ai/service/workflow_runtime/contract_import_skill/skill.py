from datetime import datetime
from typing import Any

from module_ai.entity.vo.ai_skill_vo import AiSkillModel

from .actions import build_fallback_ui_actions
from .skill_doc_loader import ContractImportSkillDocLoader


class ContractImportWorkflowSkillService:
    SUPPORTED_SKILL_CODE = 'contract_import_workflow'

    @classmethod
    def build_builtin_skill(cls) -> AiSkillModel:
        manifest = cls.get_manifest()
        return AiSkillModel(
            skillId=-1001,
            skillName=manifest['skill_name'],
            skillCode=manifest['skill_code'],
            skillType=manifest['skill_type'],
            skillSort=manifest['skill_sort'],
            description=manifest['description'],
            triggerHint=manifest['trigger_hint'],
            confirmRequired='Y',
            builtinFlag='Y',
            status='0',
            updateTime=datetime(2026, 4, 5, 0, 0, 0),
            remark='system builtin workflow skill',
        )

    @classmethod
    def get_manifest(cls) -> dict[str, Any]:
        return ContractImportSkillDocLoader.load_manifest()

    @classmethod
    def supports_skill(cls, skill: AiSkillModel | None) -> bool:
        return bool(skill and skill.skill_code == cls.SUPPORTED_SKILL_CODE)

    @classmethod
    def build_tools(cls, skill: AiSkillModel | None) -> list[Any]:
        if not cls.supports_skill(skill):
            return []
        return []

    @classmethod
    def build_skill_prompt(cls, skill: AiSkillModel | None) -> str:
        if not cls.supports_skill(skill):
            return ''
        return ContractImportSkillDocLoader.load_prompt()

    @classmethod
    def build_fallback_ui_actions(
        cls, user_message: str, attachment_paths: list[str] | None = None
    ) -> list[dict[str, Any]]:
        return build_fallback_ui_actions(user_message, attachment_paths)

    @classmethod
    def should_route(cls, user_message: str | None, attachment_paths: list[str] | None = None) -> bool:
        message = (user_message or '').strip()
        normalized = message.lower().replace(' ', '')
        normalized_paths = [str(item or '').lower() for item in (attachment_paths or []) if item]
        attachment_suffixes = {
            f'.{str(item).lower().rsplit(".", 1)[-1]}' for item in normalized_paths if '.' in str(item)
        }
        has_attachment = bool(normalized_paths)
        has_pdf_attachment = '.pdf' in attachment_suffixes
        has_excel_attachment = bool(attachment_suffixes.intersection({'.xlsx', '.xls', '.csv'}))
        has_contract_attachment = any(any(token in path for token in ('合同', 'contract')) for path in normalized_paths)

        keywords = [str(item).lower().replace(' ', '') for item in cls.get_manifest().get('keywords', [])]
        if normalized and any(keyword in normalized for keyword in keywords):
            return True

        import_tokens = ('pdf', 'excel', 'xlsx', 'xls', '导入', '上传', '解析', '识别', '抽取', '预览', '确认', '入库')
        export_tokens = ('导出', '下载')
        workflow_tokens = (
            '确认导入',
            '继续导入',
            '开始导入',
            '导入预览',
            '解析结果',
            '导入结果',
            '导入合同',
            '上传合同',
            '导入合同数据',
        )

        if '合同' in message and any(token in normalized for token in import_tokens + export_tokens):
            return True

        if any(token in normalized for token in workflow_tokens):
            return True

        if has_pdf_attachment and ('合同' in message or not message):
            return True

        if has_excel_attachment and ('合同' in message or not message):
            return True

        if has_contract_attachment and any(token in normalized for token in import_tokens + export_tokens):
            return True

        if (has_pdf_attachment or has_excel_attachment or has_contract_attachment) and not message:
            return True

        return False
