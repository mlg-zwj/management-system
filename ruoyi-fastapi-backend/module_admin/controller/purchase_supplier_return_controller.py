from typing import Annotated

from fastapi import Path, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel
from module_admin.entity.vo.purchase_supplier_return_vo import (
    PurchaseSupplierReturnCreateModel,
    PurchaseSupplierReturnCreateResultModel,
    PurchaseSupplierReturnSummaryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_supplier_return_service import PurchaseSupplierReturnService
from utils.log_util import logger
from utils.response_util import ResponseUtil


purchase_supplier_return_controller = APIRouterPro(
    prefix='/purchase/supplier-return',
    order_num=25,
    tags=['Purchase Management - Supplier Return'],
    dependencies=[PreAuthDependency()],
)


@purchase_supplier_return_controller.get(
    '/inbound/{inbound_id}/summary',
    summary='Get supplier return summary by inbound',
    response_model=DynamicResponseModel[PurchaseSupplierReturnSummaryModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:query')],
)
async def get_supplier_return_summary(
    request: Request,
    inbound_id: Annotated[int, Path(description='Inbound ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseSupplierReturnService.get_summary_services(query_db, inbound_id)
    logger.info('Get supplier return summary successfully')
    return ResponseUtil.success(data=result)


@purchase_supplier_return_controller.post(
    '/inbound/{inbound_id}',
    summary='Create supplier return from inbound',
    response_model=DynamicResponseModel[PurchaseSupplierReturnCreateResultModel],
    dependencies=[UserInterfaceAuthDependency('material:inbound:edit')],
)
@Log(title='Supplier Return', business_type=BusinessType.INSERT)
async def create_supplier_return(
    request: Request,
    inbound_id: Annotated[int, Path(description='Inbound ID')],
    payload: PurchaseSupplierReturnCreateModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseSupplierReturnService.create_return_services(
        query_db,
        inbound_id,
        payload,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    logger.info('Create supplier return successfully')
    return ResponseUtil.success(data=result, msg='供应商退货已确认')
