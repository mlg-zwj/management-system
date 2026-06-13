from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_admin.entity.vo.part_status_vo import PartProcessingQueryModel, PartStatusQueryModel
from module_admin.service.part_status_service import PartStatusService
from utils.response_util import ResponseUtil

part_status_controller = APIRouterPro(
    prefix='/part-status',
    order_num=36,
    tags=['Part Status Query'],
    dependencies=[PreAuthDependency()],
)


@part_status_controller.get(
    '/query',
    summary='Query part status by mold no and part no',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('partStatus:query')],
)
async def query_part_status(
    request: Request,
    query: Annotated[PartStatusQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartStatusService.get_part_status_services(query_db, query)
    return ResponseUtil.success(data=result)


@part_status_controller.get(
    '/processing',
    summary='Query part processing status by mold no and part no',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('partStatus:query')],
)
async def query_part_processing_status(
    request: Request,
    query: Annotated[PartProcessingQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PartStatusService.get_part_processing_services(query_db, query)
    return ResponseUtil.success(data=result)
