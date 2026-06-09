from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.supplier_process_confirm_vo import (
    SupplierProcessCancelExecuteModel,
    SupplierProcessConfirmCreateModel,
    SupplierProcessConfirmModel,
    SupplierProcessConfirmPageQueryModel,
    SupplierProcessConfirmSubmitModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from module_admin.service.supplier_process_confirm_service import SupplierProcessConfirmService
from utils.log_util import logger
from utils.response_util import ResponseUtil

supplier_process_confirm_controller = APIRouterPro(
    prefix='/supplier-process-confirm',
    order_num=22,
    tags=['Supplier Process Confirm'],
    dependencies=[PreAuthDependency()],
)


def _current_partner_id(current_user: CurrentUserModel) -> int:
    return PurchaseSupplierDeliveryService.require_supplier_partner_id(getattr(current_user.user, 'partner_id', None))


@supplier_process_confirm_controller.post(
    '/create',
    summary='Create supplier process confirmation',
    response_model=DataResponseModel[SupplierProcessConfirmModel],
    dependencies=[UserInterfaceAuthDependency('supplierProcessConfirm:create')],
)
@Log(title='Supplier Process Confirm', business_type=BusinessType.INSERT)
async def create_supplier_process_confirm(
    request: Request,
    payload: SupplierProcessConfirmCreateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await SupplierProcessConfirmService.create_confirm_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Create supplier process confirmation successfully')
    return ResponseUtil.success(data=result, msg='已发起供应商确认')


@supplier_process_confirm_controller.get(
    '/list',
    summary='Get supplier process confirmation list',
    response_model=PageResponseModel[SupplierProcessConfirmModel],
    dependencies=[UserInterfaceAuthDependency('supplierProcessConfirm:list')],
)
async def get_supplier_process_confirm_list(
    request: Request,
    query: Annotated[SupplierProcessConfirmPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await SupplierProcessConfirmService.get_confirm_list_services(query_db, query, is_page=True)
    logger.info('Get supplier process confirmation list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_process_confirm_controller.post(
    '/confirm',
    summary='Supplier confirms processing state',
    response_model=DataResponseModel[SupplierProcessConfirmModel],
    dependencies=[UserInterfaceAuthDependency('supplier:processConfirm:confirm')],
)
@Log(title='Supplier Process Confirm', business_type=BusinessType.UPDATE)
async def confirm_supplier_process_state(
    request: Request,
    payload: SupplierProcessConfirmSubmitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await SupplierProcessConfirmService.confirm_services(
        query_db,
        payload,
        _current_partner_id(current_user),
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Supplier confirmed processing state successfully')
    return ResponseUtil.success(data=result, msg='确认成功')


@supplier_process_confirm_controller.get(
    '/supplier/list',
    summary='Supplier process confirmation list',
    response_model=PageResponseModel[SupplierProcessConfirmModel],
    dependencies=[UserInterfaceAuthDependency('supplier:processConfirm:list')],
)
async def get_supplier_own_process_confirm_list(
    request: Request,
    query: Annotated[SupplierProcessConfirmPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    query.supplier_id = _current_partner_id(current_user)
    result = await SupplierProcessConfirmService.get_confirm_list_services(query_db, query, is_page=True)
    logger.info('Get supplier own process confirmation list successfully')
    return ResponseUtil.success(model_content=result)


@supplier_process_confirm_controller.post(
    '/cancel/execute',
    summary='Execute cancel after supplier confirmation',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('supplierProcessConfirm:cancel')],
)
@Log(title='Supplier Process Confirm Cancel', business_type=BusinessType.UPDATE)
async def execute_cancel_after_supplier_confirm(
    request: Request,
    payload: SupplierProcessCancelExecuteModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await SupplierProcessConfirmService.execute_cancel_services(
        query_db,
        payload,
        current_user.user.user_id,
    )
    logger.info('Execute cancel after supplier confirmation successfully')
    return ResponseUtil.success(data=result, msg='撤单成功')
