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
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.material_supplier_vo import (
    DeleteMaterialSupplierModel,
    MaterialSupplierModel,
    MaterialSupplierPageQueryModel,
)
from module_admin.entity.vo.partner_vo import PartnerModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.material_supplier_service import MaterialSupplierService
from utils.log_util import logger
from utils.response_util import ResponseUtil

material_supplier_controller = APIRouterPro(
    prefix='/system/material/supplier',
    order_num=18,
    tags=['material-supplier'],
    dependencies=[PreAuthDependency()],
)


@material_supplier_controller.get(
    '/list',
    response_model=PageResponseModel[MaterialSupplierModel],
    summary='Get material supplier list',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def list_material_supplier(
    query: Annotated[MaterialSupplierPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialSupplierService.get_list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@material_supplier_controller.get(
    '/options/{material_id}',
    response_model=DataResponseModel[list[MaterialSupplierModel]],
    summary='Get active suppliers for material',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def get_material_supplier_options(
    material_id: Annotated[int, Path(description='material id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialSupplierService.get_options_by_material_services(query_db, material_id)
    return ResponseUtil.success(data=result)


@material_supplier_controller.get(
    '/requirement-options/{requirement_id}',
    response_model=DataResponseModel[list[MaterialSupplierModel]],
    summary='Get active suppliers for material requirement',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def get_material_requirement_supplier_options(
    requirement_id: Annotated[int, Path(description='material requirement id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialSupplierService.get_options_by_requirement_services(query_db, requirement_id)
    return ResponseUtil.success(data=result)


@material_supplier_controller.get(
    '/partner-options',
    response_model=DataResponseModel[list[PartnerModel]],
    summary='Get supplier partner options',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def get_supplier_partner_options(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialSupplierService.get_partner_options_services(query_db)
    models = [
        {
            'id': item.id,
            'partnerCode': item.partner_code,
            'partnerName': item.partner_name,
            'partnerType': item.partner_type,
            'contactName': item.contact_name,
            'contactPhone': item.contact_phone,
            'paymentTerms': item.payment_terms,
            'status': item.status,
            'remark': item.remark,
        }
        for item in result
    ]
    return ResponseUtil.success(data=models)


@material_supplier_controller.get(
    '/{id}',
    response_model=DynamicResponseModel[MaterialSupplierModel],
    summary='Get material supplier detail',
    dependencies=[UserInterfaceAuthDependency('system:material:list')],
)
async def get_material_supplier(
    id: Annotated[int, Path(description='material supplier id')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await MaterialSupplierService.get_detail_services(query_db, id)
    model = MaterialSupplierModel.model_validate(result) if result else None
    return ResponseUtil.success(model_content=model)


@material_supplier_controller.post(
    '',
    response_model=ResponseBaseModel,
    summary='Add material supplier',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='Material supplier', business_type=BusinessType.INSERT)
async def add_material_supplier(
    request: Request,
    model: MaterialSupplierModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.created_by = current_user.user.user_id
    model.created_at = datetime.now()
    await MaterialSupplierService.add_services(query_db, model)
    logger.info('add material supplier success')
    return ResponseUtil.success(msg='add success')


@material_supplier_controller.put(
    '',
    response_model=ResponseBaseModel,
    summary='Edit material supplier',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='Material supplier', business_type=BusinessType.UPDATE)
async def edit_material_supplier(
    request: Request,
    model: MaterialSupplierModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    model.updated_by = current_user.user.user_id
    model.updated_at = datetime.now()
    await MaterialSupplierService.edit_services(query_db, model)
    logger.info('edit material supplier success')
    return ResponseUtil.success(msg='edit success')


@material_supplier_controller.delete(
    '/{ids}',
    response_model=ResponseBaseModel,
    summary='Delete material supplier',
    dependencies=[UserInterfaceAuthDependency('system:material:edit')],
)
@Log(title='Material supplier', business_type=BusinessType.DELETE)
async def delete_material_supplier(
    request: Request,
    ids: Annotated[str, Path(description='material supplier ids')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MaterialSupplierService.delete_services(query_db, DeleteMaterialSupplierModel(ids=ids))
    logger.info('delete material supplier success')
    return ResponseUtil.success(msg='delete success')
