from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import ResultModel
from module_admin.service.production_drive_service import ProductionDriveService
from utils.log_util import logger


production_drive_controller = APIRouterPro(
    prefix='/production/drive',
    order_num=32,
    tags=['生产管理-生产驾驶页'],
    dependencies=[PreAuthDependency()],
)


@production_drive_controller.get(
    '/cascade-tree',
    summary='获取生产驾驶页级联树',
    description='用于获取合同、项目、模具、零件级联树和节点摘要',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:visualScreen:list')],
)
async def get_production_drive_cascade_tree(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ProductionDriveService.get_cascade_tree_services(query_db)
    logger.info('获取生产驾驶页级联树成功')
    return ResultModel.ok(result)


@production_drive_controller.get(
    '/node-detail',
    summary='获取生产驾驶页节点详情',
    description='用于获取合同、项目、模具、零件或工单节点详情',
    response_model=ResultModel,
    dependencies=[UserInterfaceAuthDependency('production:visualScreen:list')],
)
async def get_production_drive_node_detail(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    node_type: Annotated[str, Query(description='节点类型 contract/project/mold/part/work_order')],
    node_id: Annotated[int | None, Query(description='节点 ID')] = None,
    node_no: Annotated[str | None, Query(description='节点编号')] = None,
) -> Response:
    result = await ProductionDriveService.get_node_detail_services(query_db, node_type, node_id, node_no)
    logger.info('获取生产驾驶页节点详情成功')
    return ResultModel.ok(result)
