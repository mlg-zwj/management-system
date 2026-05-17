from __future__ import annotations

from collections import Counter

from module_ai.entity.vo.risk_warning_vo import (
    BusinessContextModel,
    DomainFindingModel,
    ImpactChainNodeModel,
    RiskSummaryModel,
)
from module_ai.service.risk_warning_runtime.risk_level_util import RiskLevelUtil


class ObjectRiskAggregator:
    @classmethod
    def build_summary(cls, findings: list[DomainFindingModel]) -> RiskSummaryModel:
        level = RiskLevelUtil.risk_level_from_findings(findings)
        blocking_findings = RiskLevelUtil.sort_blocking_findings(findings)
        main = blocking_findings[0] if blocking_findings else None
        secondary = [item.domain for item in blocking_findings[1:]]
        confidence = RiskLevelUtil.max_confidence([item.confidence for item in findings])
        if main:
            summary = f'当前主要阻塞在 {main.domain} 域，阻塞点为 {main.blocking_point}。'
        elif level == 'normal':
            summary = '当前已启用业务域未发现阻塞。'
        elif level == 'attention':
            summary = '当前存在需要关注的业务状态，但未形成明确阻塞。'
        else:
            summary = '当前数据不足或未发现明确主阻塞点。'
        return RiskSummaryModel(
            level=level,
            blocking=bool(main),
            mainBlockingDomain=main.domain if main else None,
            mainBlockingPoint=main.blocking_point if main else None,
            secondaryBlockingDomains=secondary,
            summary=summary,
            canFinishOnTime=None,
            recoverTime=None,
            predictedFinishTime=None,
            predictedDelayDays=None,
            confidence=confidence,
        )

    @classmethod
    def build_impact_chain(cls, context: BusinessContextModel, risk_level: str) -> list[ImpactChainNodeModel]:
        nodes = [
            context.work_order,
            context.part,
            context.mold,
            context.project,
            context.contract,
        ]
        target_type = context.target.type
        start_index = 0
        for index, node in enumerate(nodes):
            if node and node.type == target_type:
                start_index = index
                break
        chain: list[ImpactChainNodeModel] = []
        for node in nodes[start_index:]:
            if not node:
                continue
            chain.append(
                ImpactChainNodeModel(
                    type=node.type or 'unknown',
                    id=node.id,
                    no=node.no,
                    name=node.name,
                    riskLevel=risk_level,
                )
            )
        return chain

    @classmethod
    def build_object_summary(cls, *, skill: str, child_results: list, target_label: str) -> RiskSummaryModel:
        levels = [item.risk.level for item in child_results]
        level = RiskLevelUtil.max_level(levels)
        blocking_results = [item for item in child_results if item.risk.blocking]
        domain_counter = Counter(
            item.risk.main_blocking_domain for item in blocking_results if item.risk.main_blocking_domain
        )
        main_domain = domain_counter.most_common(1)[0][0] if domain_counter else None
        summary = (
            f'{target_label} 下共分析 {len(child_results)} 个工单，'
            f'其中 {len(blocking_results)} 个存在阻塞。'
        )
        return RiskSummaryModel(
            level=level,
            blocking=bool(blocking_results),
            mainBlockingDomain=main_domain,
            mainBlockingPoint=None,
            secondaryBlockingDomains=[domain for domain, _ in domain_counter.most_common()[1:]],
            summary=summary,
            canFinishOnTime=None,
            recoverTime=None,
            predictedFinishTime=None,
            predictedDelayDays=None,
            confidence='high' if child_results else 'medium',
        )

