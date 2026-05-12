from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_admin.service.visual_screen_service import VisualScreenService
from utils.log_util import logger


visual_screen_controller = APIRouterPro(
    prefix='/production/visual-screen',
    order_num=31,
    tags=['生产管理-运营看板'],
    dependencies=[PreAuthDependency()],
)


@visual_screen_controller.get(
    '/overview',
    summary='获取运营看板概览数据',
    description='用于获取运营看板第一阶段概览、趋势、广播、状态分布和级联数据',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:visualScreen:list')],
)
async def get_visual_screen_overview(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    period_type: Annotated[str | None, Query(description='时间范围 today/yesterday/week/month/7days/30days')] = None,
) -> Response:
    result = await VisualScreenService.get_visual_screen_overview_services(query_db, period_type)
    logger.info('获取运营看板概览成功')
    return ResultModel.ok(result)


@visual_screen_controller.get(
    '/risk-list',
    summary='获取运营看板重点风险工单',
    description='用于获取运营看板第一阶段重点风险工单清单',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:visualScreen:list')],
)
async def get_visual_screen_risk_list(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    limit: Annotated[int, Query(description='返回数量，最大 50')] = 20,
    period_type: Annotated[str | None, Query(description='时间范围 today/yesterday/week/month/7days/30days')] = None,
) -> Response:
    result = await VisualScreenService.get_visual_screen_risk_list_services(query_db, limit, period_type)
    logger.info('获取运营看板风险清单成功')
    return ResultModel.ok(result)
