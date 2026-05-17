from __future__ import annotations

import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from module_ai.entity.vo.risk_warning_vo import ObjectAnalyzeRequestModel, RiskTargetModel
from module_ai.service.risk_warning_runtime.risk_warning_service import RiskWarningService


class RiskWarningDomainToolService:
    @classmethod
    def build_tools(cls, query_db: AsyncSession, skill: AiSkillModel) -> list[Any]:
        try:
            from langchain_core.tools import tool
        except ImportError as exc:
            raise ServiceException(message='缺少 langchain-core 依赖，无法加载智能预警工具') from exc

        @tool
        async def resolve_business_context(
            type: str = 'work_order',
            no: str | None = None,
            id: int | None = None,
            code: str | None = None,
            name: str | None = None,
        ) -> str:
            """解析目标对象上下文。示例参数：type=work_order, no=TW-WO-EX-001。"""
            normalized_target = cls._normalize_target({'type': type, 'no': no, 'id': id, 'code': code, 'name': name})
            result = await RiskWarningService.resolve_context(query_db, RiskTargetModel(**normalized_target))
            return cls._json(result)

        @tool
        async def diagnose_risk_warning_domains(
            type: str = 'work_order',
            no: str | None = None,
            id: int | None = None,
            code: str | None = None,
            name: str | None = None,
            domains: list[str] | None = None,
        ) -> str:
            """按业务域诊断当前对象状态。示例参数：type=work_order, no=TW-WO-EX-001。"""
            normalized_target = cls._normalize_target({'type': type, 'no': no, 'id': id, 'code': code, 'name': name})
            result = await RiskWarningService.diagnose_domains(query_db, RiskTargetModel(**normalized_target), domains or [])
            return cls._json(result)

        @tool
        async def analyze_work_order_risk(
            type: str = 'work_order',
            no: str | None = None,
            id: int | None = None,
            code: str | None = None,
            name: str | None = None,
            domains: list[str] | None = None,
        ) -> str:
            """分析单个工单风险。示例参数：type=work_order, no=TW-WO-EX-001。"""
            parsed = ObjectAnalyzeRequestModel(
                **cls._normalize_target(
                    {'type': type, 'no': no, 'id': id, 'code': code, 'name': name, 'domains': domains},
                    default_type='work_order',
                )
            )
            result = await RiskWarningService.analyze_work_order_risk(query_db, RiskTargetModel(**parsed.model_dump()), parsed.domains)
            return cls._json(result)

        @tool
        async def analyze_object_risk(
            type: str = 'work_order',
            no: str | None = None,
            id: int | None = None,
            code: str | None = None,
            name: str | None = None,
            domains: list[str] | None = None,
        ) -> str:
            """分析工单、零件、模具、项目或合同层级风险。示例参数：type=part, no=TW-PART-WH-003。"""
            result = await RiskWarningService.analyze_object_risk(
                query_db,
                ObjectAnalyzeRequestModel(
                    **cls._normalize_target({'type': type, 'no': no, 'id': id, 'code': code, 'name': name, 'domains': domains})
                ),
            )
            return cls._json(result)

        return [
            resolve_business_context,
            diagnose_risk_warning_domains,
            analyze_work_order_risk,
            analyze_object_risk,
        ]

    @staticmethod
    def _json(model: Any) -> str:
        if hasattr(model, 'model_dump'):
            payload = model.model_dump(by_alias=True, mode='json')
        else:
            payload = model
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    def _normalize_target(cls, target: Any, default_type: str | None = None) -> dict[str, Any]:
        if isinstance(target, str):
            return {'type': default_type or cls._guess_type_from_no(target), 'no': target}
        if not isinstance(target, dict):
            return {'type': default_type or 'work_order', 'no': str(target or '')}

        raw = dict(target.get('target') or target)
        keys = dict(raw.get('keys') or {})

        object_type = (
            raw.get('type')
            or raw.get('targetType')
            or raw.get('target_type')
            or raw.get('objectType')
            or raw.get('object_type')
            or default_type
        )
        no = (
            raw.get('no')
            or raw.get('code')
            or raw.get('workOrderNo')
            or raw.get('work_order_no')
            or raw.get('orderNo')
            or raw.get('order_no')
            or keys.get('workOrderNo')
            or keys.get('work_order_no')
            or keys.get('orderNo')
            or keys.get('order_no')
        )
        if not object_type:
            object_type = cls._guess_type_from_no(str(no or ''))
        if not no and raw.get('id') is None:
            no = raw.get('name')

        normalized = {
            'type': object_type or 'work_order',
            'id': raw.get('id'),
            'no': no,
            'code': raw.get('code'),
            'name': raw.get('name'),
            'keys': keys,
        }
        domains = raw.get('domains')
        if isinstance(domains, list):
            normalized['domains'] = domains
        return normalized

    @staticmethod
    def _guess_type_from_no(no: str) -> str:
        upper_no = (no or '').upper()
        if 'WO' in upper_no or upper_no.startswith('GD'):
            return 'work_order'
        if 'MOLD' in upper_no:
            return 'mold'
        if 'PRJ' in upper_no:
            return 'project'
        if 'HT' in upper_no or 'CONTRACT' in upper_no:
            return 'contract'
        if 'PART' in upper_no:
            return 'part'
        return 'work_order'
