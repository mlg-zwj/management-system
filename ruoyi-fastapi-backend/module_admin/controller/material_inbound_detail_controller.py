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
from common.vo import PageResponseModel, ResponseBaseModel, DynamicResponseModel, DataResponseModel
from module_admin.entity.vo.material_inbound_detail_vo import (
    MaterialInboundDetailModel,
    MaterialInboundDetailPageQueryModel,
    DeleteMaterialInboundDetailModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_inbound_detail_service import MaterialInboundDetailService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_inbound_detail_controller = APIRouterPro(
    prefix='/material/inbound/detail', order_num=23, tags=['仓储管理-物料入库明细'], dependencies=[PreAuthDependency()]
)


@material_inbound_detail_controller.get(
    '/list',
    summary='获取物料入库明细分页列表接口',
    description='用于获取物料入库明细分页列表',
    response_model=PageResponseModel[MaterialInboundDetailModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:list')],
)
async def get_material_inbound_detail_list(
    request: Request,
    material_inbound_detail_page_query: Annotated[MaterialInboundDetailPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_inbound_detail_page_query_result = await MaterialInboundDetailService.get_material_inbound_detail_list_services(
        query_db, material_inbound_detail_page_query, is_page=True
    )
    logger.info('获取物料入库明细列表成功')
    return ResponseUtil.success(model_content=material_inbound_detail_page_query_result)


@material_inbound_detail_controller.get(
    '/byInboundId/{inbound_id}',
    summary='根据入库单ID获取物料入库明细列表接口',
    description='用于根据入库单ID获取物料入库明细列表',
    response_model=DataResponseModel[list[MaterialInboundDetailModel]],
    dependencies=[UserInterfaceAuthDependency('material:inbound:list')],
)
async def get_material_inbound_detail_list_by_inbound_id(
    request: Request,
    inbound_id: Annotated[int, Path(description='入库单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_inbound_detail_list = await MaterialInboundDetailService.get_material_inbound_detail_list_by_inbound_id_services(
        query_db, inbound_id
    )
    logger.info('获取物料入库明细列表成功')
    return ResponseUtil.success(data=material_inbound_detail_list)


@material_inbound_detail_controller.post(
    '',
    summary='新增物料入库明细接口',
    description='用于新增物料入库明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:add')],
)
@Log(title='物料入库明细', business_type=BusinessType.INSERT)
async def add_material_inbound_detail(
    request: Request,
    add_material_inbound_detail: MaterialInboundDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_material_inbound_detail.created_by = current_user.user.user_id
    add_material_inbound_detail.created_at = datetime.now()
    await MaterialInboundDetailService.add_material_inbound_detail_services(query_db, add_material_inbound_detail)
    logger.info('新增物料入库明细成功')
    return ResponseUtil.success(msg='新增成功')


@material_inbound_detail_controller.put(
    '',
    summary='编辑物料入库明细接口',
    description='用于编辑物料入库明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:edit')],
)
@Log(title='物料入库明细', business_type=BusinessType.UPDATE)
async def edit_material_inbound_detail(
    request: Request,
    edit_material_inbound_detail: MaterialInboundDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_material_inbound_detail.updated_at = datetime.now()
    edit_material_inbound_detail.updated_by = current_user.user.user_id
    await MaterialInboundDetailService.edit_material_inbound_detail_services(query_db, edit_material_inbound_detail)
    logger.info('编辑物料入库明细成功')
    return ResponseUtil.success(msg='修改成功')


@material_inbound_detail_controller.delete(
    '/{material_inbound_detail_ids}',
    summary='删除物料入库明细接口',
    description='用于删除物料入库明细',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('material:inbound:remove')],
)
@Log(title='物料入库明细', business_type=BusinessType.DELETE)
async def delete_material_inbound_detail(
    request: Request,
    material_inbound_detail_ids: Annotated[str, Path(description='需要删除的物料入库明细ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_material_inbound_detail = DeleteMaterialInboundDetailModel(ids=material_inbound_detail_ids)
    await MaterialInboundDetailService.delete_material_inbound_detail_services(query_db, delete_material_inbound_detail)
    logger.info('删除物料入库明细成功')
    return ResponseUtil.success(msg='删除成功')


@material_inbound_detail_controller.get(
    '/{material_inbound_detail_id}',
    summary='获取物料入库明细详情接口',
    description='用于获取指定物料入库明细的详情信息',
    response_model=DynamicResponseModel[MaterialInboundDetailModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:query')],
)
async def query_detail_material_inbound_detail(
    request: Request,
    material_inbound_detail_id: Annotated[int, Path(description='物料入库明细ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    material_inbound_detail = await MaterialInboundDetailService.get_material_inbound_detail_detail_services(query_db, material_inbound_detail_id)
    logger.info('获取物料入库明细详情成功')
    return ResponseUtil.success(data=material_inbound_detail)
