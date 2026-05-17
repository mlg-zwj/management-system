from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.contract_do import Contract
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.project_do import Project
from module_admin.entity.do.work_order_do import WorkOrder
from module_ai.entity.vo.risk_warning_vo import (
    BusinessContextModel,
    DomainDiagnoseResultModel,
    DomainFindingModel,
    ObjectAnalyzeRequestModel,
    RiskResultModel,
    RiskSummaryModel,
    RiskTargetModel,
)
from module_ai.service.risk_warning_runtime.business_context_resolver import BusinessContextResolver
from module_ai.service.risk_warning_runtime.diagnostics.exception_status_diagnostic import ExceptionStatusDiagnostic
from module_ai.service.risk_warning_runtime.diagnostics.production_status_diagnostic import ProductionStatusDiagnostic
from module_ai.service.risk_warning_runtime.diagnostics.warehouse_status_diagnostic import WarehouseStatusDiagnostic
from module_ai.service.risk_warning_runtime.object_risk_aggregator import ObjectRiskAggregator


class RiskWarningService:
    DEFAULT_DOMAINS = ['production', 'warehouse', 'exception']
    DIAGNOSTICS = {
        'production': ProductionStatusDiagnostic,
        'warehouse': WarehouseStatusDiagnostic,
        'exception': ExceptionStatusDiagnostic,
    }

    @classmethod
    async def resolve_context(cls, db: AsyncSession, target: RiskTargetModel) -> BusinessContextModel:
        return await BusinessContextResolver.resolve(db, target)

    @classmethod
    async def diagnose_domains(
        cls, db: AsyncSession, target: RiskTargetModel, domains: list[str] | None = None
    ) -> DomainDiagnoseResultModel:
        context = await cls.resolve_context(db, target)
        findings = await cls._run_diagnostics(db, context, domains or cls.DEFAULT_DOMAINS)
        return DomainDiagnoseResultModel(context=context, domainFindings=findings)

    @classmethod
    async def analyze_work_order_risk(
        cls, db: AsyncSession, target: RiskTargetModel, domains: list[str] | None = None
    ) -> RiskResultModel:
        context = await cls.resolve_context(db, target)
        if not context.work_order:
            return cls._unknown_result(
                skill='analyzeWorkOrderRisk',
                target=target,
                context=context,
                summary='未解析到工单上下文，无法执行工单预警分析。',
            )
        findings = await cls._run_diagnostics(db, context, domains or cls.DEFAULT_DOMAINS)
        return cls._build_result('analyzeWorkOrderRisk', target, context, findings)

    @classmethod
    async def analyze_object_risk(
        cls, db: AsyncSession, target: ObjectAnalyzeRequestModel | RiskTargetModel
    ) -> RiskResultModel:
        if target.type == 'work_order':
            return await cls.analyze_work_order_risk(db, RiskTargetModel(**target.model_dump()))
        context = await cls.resolve_context(db, RiskTargetModel(**target.model_dump()))
        work_orders = await cls._get_child_work_orders(db, context)
        if not work_orders:
            return cls._unknown_result(
                skill=cls._skill_name(target.type),
                target=RiskTargetModel(**target.model_dump()),
                context=context,
                summary='当前对象下未找到可分析工单，第一阶段无法形成对象层级风险汇总。',
            )
        child_results = [
            await cls.analyze_work_order_risk(
                db,
                RiskTargetModel(type='work_order', id=int(item.id), no=item.order_no),
                domains=target.domains if isinstance(target, ObjectAnalyzeRequestModel) and target.domains else None,
            )
            for item in work_orders
            if item.id is not None
        ]
        summary = ObjectRiskAggregator.build_object_summary(
            skill=cls._skill_name(target.type),
            child_results=child_results,
            target_label=target.type,
        )
        evidence = [evidence for result in child_results for evidence in result.evidence]
        warnings = list(context.warnings)
        warnings.extend([warning for result in child_results for warning in result.warnings])
        return RiskResultModel(
            success=True,
            skill=cls._skill_name(target.type),
            stage='status',
            target=RiskTargetModel(**target.model_dump()),
            context=context,
            risk=summary,
            domainFindings=[finding for result in child_results for finding in result.domain_findings],
            impactChain=ObjectRiskAggregator.build_impact_chain(context, summary.level),
            evidence=evidence,
            warnings=warnings,
        )

    @classmethod
    async def _run_diagnostics(
        cls, db: AsyncSession, context: BusinessContextModel, domains: list[str]
    ) -> list[DomainFindingModel]:
        findings: list[DomainFindingModel] = []
        for domain in domains:
            diagnostic = cls.DIAGNOSTICS.get(domain)
            if diagnostic:
                findings.append(await diagnostic.diagnose(db, context))
            else:
                findings.append(
                    DomainFindingModel(
                        domain=domain,
                        stage='status',
                        level='unknown',
                        blocking=False,
                        blockingPoint='insufficient_data',
                        summary='第一阶段暂未启用该业务域完整状态诊断。',
                        affectedObjects={},
                        metrics={},
                        evidence=[],
                        recoverTime=None,
                        predictedDelayDays=None,
                        confidence='low',
                        warnings=['该业务域诊断器尚未实现或未启用。'],
                    )
                )
        return findings

    @classmethod
    def _build_result(
        cls, skill: str, target: RiskTargetModel, context: BusinessContextModel, findings: list[DomainFindingModel]
    ) -> RiskResultModel:
        summary = ObjectRiskAggregator.build_summary(findings)
        evidence = [item for finding in findings for item in finding.evidence]
        warnings = list(context.warnings)
        warnings.extend([warning for finding in findings for warning in finding.warnings])
        return RiskResultModel(
            success=True,
            skill=skill,
            stage='status',
            target=target,
            context=context,
            risk=summary,
            domainFindings=findings,
            impactChain=ObjectRiskAggregator.build_impact_chain(context, summary.level),
            evidence=evidence,
            warnings=warnings,
        )

    @staticmethod
    def _unknown_result(
        *, skill: str, target: RiskTargetModel, context: BusinessContextModel, summary: str
    ) -> RiskResultModel:
        return RiskResultModel(
            success=False,
            skill=skill,
            stage='status',
            target=target,
            context=context,
            risk=RiskSummaryModel(
                level='unknown',
                blocking=False,
                mainBlockingDomain=None,
                mainBlockingPoint='missing_context',
                summary=summary,
                confidence='low',
            ),
            domainFindings=[],
            impactChain=ObjectRiskAggregator.build_impact_chain(context, 'unknown'),
            evidence=[],
            warnings=context.warnings,
        )

    @staticmethod
    async def _get_child_work_orders(db: AsyncSession, context: BusinessContextModel) -> list[WorkOrder]:
        if context.target.type == 'part' and context.part and context.part.id:
            query = select(WorkOrder).where(WorkOrder.part_id == int(context.part.id), WorkOrder.is_deleted == 0)
        elif context.target.type == 'mold' and context.mold and context.mold.id:
            query = select(WorkOrder).where(WorkOrder.mold_id == int(context.mold.id), WorkOrder.is_deleted == 0)
        elif context.target.type == 'project' and context.project:
            query = select(WorkOrder).where(WorkOrder.project_no == context.project.no, WorkOrder.is_deleted == 0)
        elif context.target.type == 'contract' and context.contract:
            projects = list(
                (
                    await db.execute(
                        select(Project.project_no).where(
                            Project.is_deleted == 0,
                            (Project.contract_id == context.contract.id)
                            if context.contract.id is not None
                            else (Project.contract_no == context.contract.no),
                        )
                    )
                ).scalars().all()
            )
            if not projects:
                return []
            query = select(WorkOrder).where(WorkOrder.project_no.in_(projects), WorkOrder.is_deleted == 0)
        else:
            return []
        return list((await db.execute(query.order_by(WorkOrder.id.asc()))).scalars().all())

    @staticmethod
    def _skill_name(target_type: str) -> str:
        return {
            'part': 'analyzePartRisk',
            'mold': 'analyzeMoldRisk',
            'project': 'analyzeProjectRisk',
            'contract': 'analyzeContractRisk',
            'work_order': 'analyzeWorkOrderRisk',
        }.get(target_type, 'analyzeObjectRisk')

