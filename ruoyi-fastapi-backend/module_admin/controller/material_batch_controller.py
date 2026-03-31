from datetime import datetime
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel
from module_admin.entity.vo.material_batch_vo import (
    MaterialBatchModel,
    MaterialBatchPageQueryModel,
    DeleteMaterialBatchModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_batch_service import MaterialBatchService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_batch_controller = APIRouterPro(
    prefix='/material/batch', order_num=23, tags=['仓储管理-物料批次'], dependencies=[PreAuthDependency()]
)


@material_batch_controller.get(
    '/list',
    summary='获取物料批次分页列表接口',
    description='用于获取物料批次分页列表',
    response_model=PageResponseModel[MaterialBatchModel],
    dependencies=[UserInterfaceAuthDependency('material:batch:list')],
)
async def get_material_batch_list(
    request: Request,
    material_batch_page_query: Annotated[MaterialBatchPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_batch_page_query_result = await MaterialBatchService.get_material_batch_list_services(
        query_db, material_batch_page_query, is_page=True
    )
    logger.info('获取物料批次列表成功')
    return ResponseUtil.success(model_content=material_batch_page_query_result)


@material_batch_controller.get(
    '/{material_batch_id}',
    summary='获取物料批次详情接口',
    description='用于获取指定物料批次的详情信息',
    response_model=DynamicResponseModel[MaterialBatchModel],
    dependencies=[UserInterfaceAuthDependency('material:batch:query')],
)
async def query_detail_material_batch(
    request: Request,
    material_batch_id: Annotated[int, Path(description='物料批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_batch = await MaterialBatchService.get_material_batch_detail_services(query_db, material_batch_id)
    logger.info('获取物料批次详情成功')
    return ResponseUtil.success(data=material_batch)
