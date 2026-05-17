from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


RiskLevel = Literal['normal', 'attention', 'warning', 'high', 'unknown']
ConfidenceLevel = Literal['high', 'medium', 'low', 'unknown']


class RiskWarningBaseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class RiskTargetModel(RiskWarningBaseModel):
    type: str = Field(description='目标对象类型')
    id: int | None = Field(default=None, description='目标对象ID')
    no: str | None = Field(default=None, description='目标对象编号')
    code: str | None = Field(default=None, description='目标对象编码')
    name: str | None = Field(default=None, description='目标对象名称')
    keys: dict[str, Any] = Field(default_factory=dict, description='补充业务键')


class BusinessObjectModel(RiskWarningBaseModel):
    type: str | None = Field(default=None, description='业务对象类型')
    id: int | None = Field(default=None, description='业务对象ID')
    no: str | None = Field(default=None, description='业务对象编号')
    code: str | None = Field(default=None, description='业务对象编码')
    name: str | None = Field(default=None, description='业务对象名称')
    status: Any | None = Field(default=None, description='业务对象状态')
    extra: dict[str, Any] = Field(default_factory=dict, description='扩展字段')


class RelatedIdsModel(RiskWarningBaseModel):
    material_requirement_ids: list[int] = Field(default_factory=list)
    purchase_request_detail_ids: list[int] = Field(default_factory=list)
    purchase_order_detail_ids: list[int] = Field(default_factory=list)
    material_inbound_detail_ids: list[int] = Field(default_factory=list)
    inbound_allocation_ids: list[int] = Field(default_factory=list)
    material_batch_ids: list[int] = Field(default_factory=list)
    material_outbound_detail_ids: list[int] = Field(default_factory=list)
    outsource_order_ids: list[int] = Field(default_factory=list)
    repair_order_ids: list[int] = Field(default_factory=list)
    production_exception_ids: list[int] = Field(default_factory=list)
    design_change_ids: list[int] = Field(default_factory=list)
    delivery_change_ids: list[int] = Field(default_factory=list)


class BusinessRelationModel(RiskWarningBaseModel):
    from_object: BusinessObjectModel = Field(alias='from', description='来源对象')
    to: BusinessObjectModel = Field(description='目标对象')
    relation_type: str = Field(description='关系类型')
    keys: dict[str, Any] = Field(default_factory=dict, description='关联键')
    confidence: ConfidenceLevel = Field(default='unknown', description='置信度')
    message: str | None = Field(default=None, description='关系说明')


class EvidenceModel(RiskWarningBaseModel):
    type: str = Field(description='证据对象类型')
    table: str | None = Field(default=None, description='来源表')
    id: int | None = Field(default=None, description='来源记录ID')
    no: str | None = Field(default=None, description='来源编号')
    field: str | None = Field(default=None, description='字段名')
    value: Any | None = Field(default=None, description='字段值')
    compare_to: Any | None = Field(default=None, description='比较对象')
    operator: str | None = Field(default=None, description='比较方式')
    conclusion: str = Field(description='证据结论')
    confidence: ConfidenceLevel = Field(default='unknown', description='证据置信度')


class BusinessContextModel(RiskWarningBaseModel):
    target: RiskTargetModel
    contract: BusinessObjectModel | None = None
    project: BusinessObjectModel | None = None
    mold: BusinessObjectModel | None = None
    part: BusinessObjectModel | None = None
    work_order: BusinessObjectModel | None = None
    related_ids: RelatedIdsModel = Field(default_factory=RelatedIdsModel)
    relations: list[BusinessRelationModel] = Field(default_factory=list)
    confidence: ConfidenceLevel = 'unknown'
    warnings: list[str] = Field(default_factory=list)


class DomainFindingModel(RiskWarningBaseModel):
    domain: str
    stage: Literal['status', 'trace', 'prediction'] = 'status'
    level: RiskLevel = 'unknown'
    blocking: bool = False
    blocking_point: str | None = None
    summary: str
    affected_objects: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    evidence: list[EvidenceModel] = Field(default_factory=list)
    recover_time: datetime | None = None
    predicted_delay_days: int | None = None
    confidence: ConfidenceLevel = 'unknown'
    warnings: list[str] = Field(default_factory=list)


class RiskSummaryModel(RiskWarningBaseModel):
    level: RiskLevel = 'unknown'
    blocking: bool = False
    main_blocking_domain: str | None = None
    main_blocking_point: str | None = None
    secondary_blocking_domains: list[str] = Field(default_factory=list)
    summary: str
    can_finish_on_time: bool | None = None
    recover_time: datetime | None = None
    predicted_finish_time: datetime | None = None
    predicted_delay_days: int | None = None
    confidence: ConfidenceLevel = 'unknown'


class ImpactChainNodeModel(RiskWarningBaseModel):
    type: str
    id: int | None = None
    no: str | None = None
    name: str | None = None
    risk_level: RiskLevel = 'unknown'


class RiskResultModel(RiskWarningBaseModel):
    success: bool = True
    skill: str
    stage: Literal['status', 'trace', 'prediction'] = 'status'
    target: RiskTargetModel
    context: BusinessContextModel | None = None
    risk: RiskSummaryModel
    domain_findings: list[DomainFindingModel] = Field(default_factory=list)
    impact_chain: list[ImpactChainNodeModel] = Field(default_factory=list)
    evidence: list[EvidenceModel] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class DomainDiagnoseRequestModel(RiskWarningBaseModel):
    target: RiskTargetModel
    domains: list[str] = Field(default_factory=list)


class ObjectAnalyzeRequestModel(RiskTargetModel):
    domains: list[str] = Field(default_factory=list, description='显式启用的业务域')


class DomainDiagnoseResultModel(RiskWarningBaseModel):
    context: BusinessContextModel
    domain_findings: list[DomainFindingModel] = Field(default_factory=list)

