from __future__ import annotations

from typing import Any

from module_ai.entity.vo.risk_warning_vo import (
    BusinessContextModel,
    BusinessObjectModel,
    ConfidenceLevel,
    DomainFindingModel,
    EvidenceModel,
    RiskLevel,
)


class DomainFindingBuilder:
    @classmethod
    def affected_objects(cls, context: BusinessContextModel) -> dict[str, Any]:
        return {
            'contractId': cls._object_id(context.contract),
            'projectId': cls._object_id(context.project),
            'moldId': cls._object_id(context.mold),
            'partId': cls._object_id(context.part),
            'workOrderId': cls._object_id(context.work_order),
        }

    @classmethod
    def finding(
        cls,
        *,
        domain: str,
        level: RiskLevel,
        blocking: bool,
        blocking_point: str | None,
        summary: str,
        context: BusinessContextModel,
        metrics: dict[str, Any] | None = None,
        evidence: list[EvidenceModel] | None = None,
        confidence: ConfidenceLevel = 'unknown',
        warnings: list[str] | None = None,
    ) -> DomainFindingModel:
        return DomainFindingModel(
            domain=domain,
            level=level,
            blocking=blocking,
            blockingPoint=blocking_point,
            summary=summary,
            affectedObjects=cls.affected_objects(context),
            metrics=metrics or {},
            evidence=evidence or [],
            recoverTime=None,
            predictedDelayDays=None,
            confidence=confidence,
            warnings=warnings or [],
        )

    @classmethod
    def evidence(
        cls,
        *,
        type: str,
        table: str,
        conclusion: str,
        id: int | None = None,
        no: str | None = None,
        field: str | None = None,
        value: Any | None = None,
        compare_to: Any | None = None,
        operator: str | None = None,
        confidence: ConfidenceLevel = 'high',
    ) -> EvidenceModel:
        return EvidenceModel(
            type=type,
            table=table,
            id=id,
            no=no,
            field=field,
            value=value,
            compareTo=compare_to,
            operator=operator,
            conclusion=conclusion,
            confidence=confidence,
        )

    @staticmethod
    def _object_id(obj: BusinessObjectModel | None) -> int | None:
        return obj.id if obj else None

