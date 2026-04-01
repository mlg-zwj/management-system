from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_admin.service.production_dashboard_service import ProductionDashboardService
from utils.log_util import logger

production_dashboard_controller = APIRouterPro(
    prefix='/production/dashboard', order_num=32, tags=['生产管理-生产驾驶舱'], dependencies=[PreAuthDependency()]
)


@production_dashboard_controller.get(
    '/overview',
    summary='获取生产驾驶舱第一阶段概览接口',
    description='用于获取生产驾驶舱第一阶段工单概览数据',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_production_dashboard_overview(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    period_type: Annotated[str | None, Query(description='时间范围：today/yesterday/week/month/7days/30days')] = None,
) -> Response:
    result = await ProductionDashboardService.get_overview_services(query_db, period_type)
    logger.info('获取生产驾驶舱概览成功')
    return ResultModel.ok(result)


@production_dashboard_controller.get(
    '/bom-overview',
    summary='获取生产驾驶舱第二阶段 BOM 占位接口',
    description='用于生产驾驶舱第二阶段预留 BOM 齐套与缺料模块接口',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_production_dashboard_bom_overview(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionDashboardService.get_bom_placeholder_services(query_db)
    logger.info('获取生产驾驶舱 BOM 占位数据成功')
    return ResultModel.ok(result)
