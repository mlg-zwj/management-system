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
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.bom_vo import (
    BomModel,
    BomPageQueryModel,
    DeleteBomModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.bom_service import BomService
from utils.log_util import logger
from utils.response_util import ResponseUtil

bom_controller = APIRouterPro(
    prefix='/system/bom', order_num=15, tags=['系统管理-BOM管理'], dependencies=[PreAuthDependency()]
)

@bom_controller.get(
    '/list',
    summary='获取物料清单分页列表接口',
    description='用于获取物料清单分页列表',
    response_model=PageResponseModel[BomModel],
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_system_bom_list(
    request: Request,
    bom_page_query: Annotated[BomPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    bom_page_query_result = await BomService.get_bom_list_services(
        query_db, bom_page_query, is_page=True
    )
    logger.info('获取物料清单列表成功')
    return ResponseUtil.success(model_content=bom_page_query_result)

@bom_controller.post(
    '',
    summary='新增物料清单接口',
    description='用于新增物料清单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:add')],
)
@Log(title='BOM管理', business_type=BusinessType.INSERT)
async def add_system_bom(
    request: Request,
    add_bom: BomModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_bom.created_by = current_user.user.user_id
    add_bom.created_at = datetime.now()
    await BomService.add_bom_services(query_db, add_bom)
    logger.info('新增物料清单成功')
    return ResponseUtil.success(msg='新增成功')

@bom_controller.put(
    '',
    summary='编辑物料清单接口',
    description='用于编辑物料清单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:edit')],
)
@Log(title='BOM管理', business_type=BusinessType.UPDATE)
async def edit_system_bom(
    request: Request,
    edit_bom: BomModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_bom.updated_at = datetime.now()
    edit_bom.updated_by = current_user.user.user_id
    await BomService.edit_bom_services(query_db, edit_bom)
    logger.info('编辑物料清单成功')
    return ResponseUtil.success(msg='修改成功')

@bom_controller.delete(
    '/{bom_ids}',
    summary='删除物料清单接口',
    description='用于删除物料清单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:remove')],
)
@Log(title='BOM管理', business_type=BusinessType.DELETE)
async def delete_system_bom(
    request: Request,
    bom_ids: Annotated[str, Path(description='需要删除的BOM ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_bom = DeleteBomModel(ids=bom_ids)
    await BomService.delete_bom_services(query_db, delete_bom)
    logger.info('删除物料清单成功')
    return ResponseUtil.success(msg='删除成功')

@bom_controller.get(
    '/{bom_id}',
    summary='获取物料清单详情接口',
    description='用于获取指定物料清单的详情信息',
    response_model=DynamicResponseModel[BomModel],
    dependencies=[UserInterfaceAuthDependency('system:bom:query')],
)
async def query_detail_system_bom(
    request: Request,
    bom_id: Annotated[int, Path(description='BOM ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    detail_bom_result = await BomService.get_bom_detail_services(query_db, bom_id)
    logger.info(f'获取bom_id为{bom_id}的信息成功')
    bom_model = BomModel.model_validate(detail_bom_result) if detail_bom_result else None
    return ResponseUtil.success(model_content=bom_model)

@bom_controller.get(
    '/shortage/{mold_id}',
    summary='获取模具BOM缺料信息接口',
    description='用于获取指定模具的BOM缺料信息',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:bom:list')],
)
async def get_bom_shortage_by_mold(
    request: Request,
    mold_id: Annotated[int, Path(description='模具ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    bom_list = await BomService.get_bom_shortage_by_mold_services(query_db, mold_id)
    logger.info(f'获取模具{mold_id}的BOM缺料信息成功')
    return ResponseUtil.success(data=bom_list)
