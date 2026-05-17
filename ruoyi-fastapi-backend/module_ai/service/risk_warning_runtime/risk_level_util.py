from __future__ import annotations

from module_ai.entity.vo.risk_warning_vo import ConfidenceLevel, DomainFindingModel, RiskLevel


class RiskLevelUtil:
    LEVEL_ORDER: dict[RiskLevel, int] = {
        'normal': 0,
        'attention': 1,
        'warning': 2,
        'high': 3,
        'unknown': -1,
    }
    CONFIDENCE_ORDER: dict[ConfidenceLevel, int] = {
        'unknown': 0,
        'low': 1,
        'medium': 2,
        'high': 3,
    }
    DOMAIN_PRIORITY = [
        'exception',
        'production',
        'warehouse',
        'quality',
        'outsource',
        'schedule',
        'purchase',
        'assembly',
        'delivery',
        'change',
    ]

    @classmethod
    def max_level(cls, levels: list[RiskLevel]) -> RiskLevel:
        if not levels:
            return 'unknown'
        known_levels = [item for item in levels if item != 'unknown']
        if not known_levels:
            return 'unknown'
        return max(known_levels, key=lambda item: cls.LEVEL_ORDER.get(item, -1))

    @classmethod
    def max_confidence(cls, levels: list[ConfidenceLevel]) -> ConfidenceLevel:
        if not levels:
            return 'unknown'
        return max(levels, key=lambda item: cls.CONFIDENCE_ORDER.get(item, 0))

    @classmethod
    def risk_level_from_findings(cls, findings: list[DomainFindingModel]) -> RiskLevel:
        if not findings:
            return 'unknown'
        if any(item.level == 'high' and item.blocking for item in findings):
            return 'high'
        if any(item.level == 'warning' and item.blocking for item in findings):
            return 'warning'
        if any(item.level == 'attention' for item in findings):
            return 'attention'
        if all(item.level == 'normal' for item in findings):
            return 'normal'
        return 'unknown'

    @classmethod
    def sort_blocking_findings(cls, findings: list[DomainFindingModel]) -> list[DomainFindingModel]:
        priority_index = {domain: index for index, domain in enumerate(cls.DOMAIN_PRIORITY)}

        def sort_key(item: DomainFindingModel) -> tuple[int, int, int]:
            level_score = cls.LEVEL_ORDER.get(item.level, -1)
            confidence_score = cls.CONFIDENCE_ORDER.get(item.confidence, 0)
            domain_score = -priority_index.get(item.domain, len(priority_index))
            return (level_score, confidence_score, domain_score)

        return sorted([item for item in findings if item.blocking], key=sort_key, reverse=True)

