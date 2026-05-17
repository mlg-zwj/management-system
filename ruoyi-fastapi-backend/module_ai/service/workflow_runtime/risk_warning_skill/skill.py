from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_ai.entity.vo.ai_skill_vo import AiSkillModel

from .domain_tool_service import RiskWarningDomainToolService


class RiskWarningSkillService:
    SUPPORTED_SKILL_CODE = 'risk_warning_analysis'

    @classmethod
    def build_builtin_skill(cls) -> AiSkillModel:
        return AiSkillModel(
            skillId=-1003,
            skillName='智能预警分析助手',
            skillCode=cls.SUPPORTED_SKILL_CODE,
            skillType='builtin',
            skillSort=30,
            description='围绕工单、零件、模具、项目、合同进行第一阶段状态预警分析。',
            triggerHint='工单风险、预警分析、延期风险、卡在哪里、模具风险、项目风险、合同风险',
            confirmRequired='N',
            builtinFlag='Y',
            allowedTables=json.dumps(
                [
                    'contract',
                    'project',
                    'mold',
                    'part',
                    'work_order',
                    'material_requirement',
                    'inbound_allocation',
                    'work_order_material_reservation',
                    'repair_order',
                    'production_exception',
                ],
                ensure_ascii=False,
            ),
            status='0',
            updateTime=datetime(2026, 5, 17, 0, 0, 0),
            remark='system builtin risk warning analysis skill',
        )

    @classmethod
    def supports_skill(cls, skill: AiSkillModel | None) -> bool:
        return bool(skill and skill.skill_code == cls.SUPPORTED_SKILL_CODE)

    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel | None) -> list[Any]:
        if not cls.supports_skill(skill):
            return []
        return RiskWarningDomainToolService.build_tools(query_db, skill)

    @classmethod
    def build_skill_prompt(cls, skill: AiSkillModel | None) -> str:
        if not cls.supports_skill(skill):
            return ''
        return (
            '你是智能预警分析助手，必须先调用工具获取数据，再回答用户。'
            '先从用户问题中识别目标对象类型和编号：工单、零件、模具、项目、合同。'
            '调用工具时直接传扁平参数，例如 type=work_order, no=TW-WO-EX-001；不要包一层 target。'
            '如果目标对象已经明确，优先调用分析工具：工单调用 analyze_work_order_risk，'
            '零件、模具、项目、合同调用 analyze_object_risk。'
            '如果目标对象不明确，或需要先从零件/模具/项目追溯关联工单，再调用 resolve_business_context 解析上下文。'
            '拿到上下文后，如果发现更适合分析的目标对象，再继续调用对应分析工具，不要停留在上下文解析结果。'
            'diagnose_risk_warning_domains 只在用户明确要求查看各业务域诊断明细时使用。'
            '不要连续重复调用同一个工具处理同一个 target；如果工具返回低置信度或未找到对象，应直接说明对象未匹配。'
            '拿到 RiskResult 后，用中文总结风险等级、阻塞业务域、阻塞点、证据和当前阶段限制。'
            '不得编造 evidence、recoverTime、predictedFinishTime、predictedDelayDays。'
            '如果 RiskResult 中相关时间字段为 null，必须说明第一阶段暂不预测具体时间。'
            '如果 warnings 非空，必须在结论中体现关键 warning。'
            '如果 confidence 为 low，必须说明数据关联置信度不足。'
        )

    @classmethod
    def should_route(cls, user_message: str | None, attachment_paths: list[str] | None = None) -> bool:
        message = user_message or ''
        if not message:
            return False
        risk_tokens = ('预警', '风险', '延期', '卡在哪里', '卡住', '阻塞', '能不能按时', '为什么高风险')
        object_tokens = ('工单', '零件', '模具', '项目', '合同', '物料', '整修', '异常')
        return any(token in message for token in risk_tokens) and any(token in message for token in object_tokens)
