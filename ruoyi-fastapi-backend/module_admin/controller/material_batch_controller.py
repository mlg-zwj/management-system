from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.material_batch_vo import (
    DeleteMaterialBatchModel,
    MaterialBatchModel,
    MaterialBatchPageQueryModel,
)
from module_admin.service.material_batch_service import MaterialBatchService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_batch_controller = APIRouterPro(
    prefix='/material/batch',
    order_num=23,
    tags=['Warehouse Management - Material Batch'],
    dependencies=[PreAuthDependency()],
)


@material_batch_controller.get(
    '/list',
    summary='Get material batch list',
    description='Get paginated material batch list',
    response_model=PageResponseModel[MaterialBatchModel],
    dependencies=[UserInterfaceAuthDependency('material:batch:list')],
)
async def get_material_batch_list(
    request: Request,
    material_batch_page_query: Annotated[MaterialBatchPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    material_batch_page_query_result = await MaterialBatchService.get_material_batch_list_services(
        query_db, material_batch_page_query, is_page=True
    )
    logger.info('Get material batch list successfully')
    return ResponseUtil.success(model_content=material_batch_page_query_result)


@material_batch_controller.get(
    '/{material_batch_id}',
    summary='Get material batch detail',
    description='Get material batch detail by id',
    response_model=DynamicResponseModel[MaterialBatchModel],
    dependencies=[UserInterfaceAuthDependency('material:batch:query')],
)
async def query_detail_material_batch(
    request: Request,
    material_batch_id: Annotated[int, Path(description='Material batch ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    material_batch = await MaterialBatchService.get_material_batch_detail_services(query_db, material_batch_id)
    logger.info('Get material batch detail successfully')
    return ResponseUtil.success(data=material_batch)


@material_batch_controller.delete(
    '/{material_batch_ids}',
    summary='Delete material batch',
    description='Delete material batch by ids',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:batch:remove')],
)
@Log(title='Material Batch', business_type=BusinessType.DELETE)
async def delete_material_batch(
    request: Request,
    material_batch_ids: Annotated[str, Path(description='Material batch IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    delete_material_batch_data = DeleteMaterialBatchModel(ids=material_batch_ids)
    await MaterialBatchService.delete_material_batch_services(query_db, delete_material_batch_data)
    logger.info('Delete material batch successfully')
    return ResponseUtil.success(msg='删除成功')
