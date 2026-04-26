from typing import Annotated

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.purchase_workbench_vo import PurchaseWorkbenchSummaryModel
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_workbench_controller = APIRouterPro(
    prefix='/purchase/workbench',
    order_num=19,
    tags=['Purchase Management - Workbench'],
    dependencies=[PreAuthDependency()],
)


@purchase_workbench_controller.get(
    '/summary',
    summary='Get purchase workbench summary',
    response_model=DataResponseModel[PurchaseWorkbenchSummaryModel],
    dependencies=[UserInterfaceAuthDependency('purchase:workbench:list')],
)
async def get_purchase_workbench_summary(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    summary = await PurchaseWorkbenchService.get_summary_services(query_db)
    logger.info('Get purchase workbench summary successfully')
    return ResponseUtil.success(data=summary)
