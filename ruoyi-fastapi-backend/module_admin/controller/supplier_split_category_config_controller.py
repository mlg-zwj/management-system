from datetime import datetime
from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.supplier_split_category_config_vo import (
    SupplierSplitCategoryConfigModel,
    SupplierSplitCategoryConfigPageQueryModel,
)
from module_admin.service.supplier_split_category_config_service import SupplierSplitCategoryConfigService
from utils.response_util import ResponseUtil

supplier_split_category_config_controller = APIRouterPro(
    prefix='/master/supplierSplitCategoryConfig',
    order_num=24,
    tags=['Master - Supplier Split Category Config'],
    dependencies=[PreAuthDependency()],
)


@supplier_split_category_config_controller.get(
    '/list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('master:supplierSplitCategoryConfig:list')],
)
async def get_supplier_split_category_config_list(
    request: Request,
    query: Annotated[SupplierSplitCategoryConfigPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await SupplierSplitCategoryConfigService.get_list_services(query_db, query, True)
    return ResponseUtil.success(model_content=result)


@supplier_split_category_config_controller.post(
    '',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplierSplitCategoryConfig:add')],
)
async def add_supplier_split_category_config(
    request: Request,
    model: SupplierSplitCategoryConfigModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    model.created_at = datetime.now()
    await SupplierSplitCategoryConfigService.add_services(query_db, model)
    return ResponseUtil.success(msg='add success')


@supplier_split_category_config_controller.put(
    '',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('master:supplierSplitCategoryConfig:edit')],
)
async def edit_supplier_split_category_config(
    request: Request,
    model: SupplierSplitCategoryConfigModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    model.updated_at = datetime.now()
    await SupplierSplitCategoryConfigService.edit_services(query_db, model)
    return ResponseUtil.success(msg='edit success')
