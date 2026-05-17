from typing import Annotated

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_ai.entity.vo.risk_warning_vo import DomainDiagnoseRequestModel, ObjectAnalyzeRequestModel, RiskTargetModel
from module_ai.service.risk_warning_runtime.risk_warning_service import RiskWarningService
from utils.log_util import logger


risk_warning_controller = APIRouterPro(
    prefix='/ai/risk-warning',
    order_num=19,
    tags=['AI管理-智能预警分析'],
    dependencies=[PreAuthDependency()],
)


@risk_warning_controller.post(
    '/context/resolve',
    summary='解析智能预警业务上下文',
    description='将工单、零件、模具、项目、合同等入口解析为统一 BusinessContext',
    response_model=ResultModel,
)
async def resolve_risk_warning_context(
    request: Request,
    target: RiskTargetModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await RiskWarningService.resolve_context(query_db, target)
    logger.info('智能预警业务上下文解析成功')
    return ResultModel.ok(result.model_dump(by_alias=True))


@risk_warning_controller.post(
    '/domain/diagnose',
    summary='执行智能预警业务域诊断',
    description='按指定业务域输出 DomainFinding 列表',
    response_model=ResultModel,
)
async def diagnose_risk_warning_domain(
    request: Request,
    diagnose_req: DomainDiagnoseRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await RiskWarningService.diagnose_domains(query_db, diagnose_req.target, diagnose_req.domains)
    logger.info('智能预警业务域诊断成功')
    return ResultModel.ok(result.model_dump(by_alias=True))


@risk_warning_controller.post(
    '/work-order/analyze',
    summary='分析工单智能预警',
    description='输出工单级 RiskResult',
    response_model=ResultModel,
)
async def analyze_work_order_risk(
    request: Request,
    target: ObjectAnalyzeRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    normalized_target = RiskTargetModel(**target.model_dump())
    result = await RiskWarningService.analyze_work_order_risk(query_db, normalized_target, target.domains)
    logger.info('工单智能预警分析成功')
    return ResultModel.ok(result.model_dump(by_alias=True))


@risk_warning_controller.post(
    '/object/analyze',
    summary='分析对象层级智能预警',
    description='按 type 分发到工单、零件、模具、项目或合同风险分析',
    response_model=ResultModel,
)
async def analyze_object_risk(
    request: Request,
    target: ObjectAnalyzeRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await RiskWarningService.analyze_object_risk(query_db, target)
    logger.info('对象层级智能预警分析成功')
    return ResultModel.ok(result.model_dump(by_alias=True))
