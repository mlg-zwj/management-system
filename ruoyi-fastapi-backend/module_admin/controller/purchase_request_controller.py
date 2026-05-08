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
from module_admin.entity.vo.purchase_request_supplier_candidate_vo import PurchaseRequestSupplierBatchMatchResultModel
from module_admin.entity.vo.purchase_request_vo import (
    DeletePurchaseRequestModel,
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.purchase_request_supplier_match_service import PurchaseRequestSupplierMatchService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_request_controller = APIRouterPro(
    prefix='/purchase/request',
    order_num=20,
    tags=['Purchase Management - Purchase Request'],
    dependencies=[PreAuthDependency()],
)


@purchase_request_controller.get(
    '/list',
    summary='Get purchase request list',
    response_model=PageResponseModel[PurchaseRequestModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:list')],
)
async def get_purchase_request_list(
    request: Request,
    purchase_request_page_query: Annotated[PurchaseRequestPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_request_page_query_result = await PurchaseRequestService.get_purchase_request_list_services(
        query_db, purchase_request_page_query, is_page=True
    )
    logger.info('Get purchase request list successfully')
    return ResponseUtil.success(model_content=purchase_request_page_query_result)


@purchase_request_controller.post(
    '',
    summary='Add purchase request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:add')],
)
@Log(title='Purchase Request', business_type=BusinessType.INSERT)
async def add_purchase_request(
    request: Request,
    add_purchase_request: PurchaseRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_purchase_request.created_by = current_user.user.user_id
    add_purchase_request.created_at = datetime.now()
    add_purchase_request.applicant_id = current_user.user.user_id
    add_purchase_request.applicant_name = (
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None) or str(current_user.user.user_id)
    )
    purchase_request_id = await PurchaseRequestService.add_purchase_request_services(query_db, add_purchase_request)
    logger.info('Add purchase request successfully')
    return ResponseUtil.success(data={'id': purchase_request_id})


@purchase_request_controller.put(
    '',
    summary='Edit purchase request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:edit')],
)
@Log(title='Purchase Request', business_type=BusinessType.UPDATE)
async def edit_purchase_request(
    request: Request,
    edit_purchase_request: PurchaseRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_purchase_request.updated_at = datetime.now()
    edit_purchase_request.updated_by = current_user.user.user_id
    await PurchaseRequestService.edit_purchase_request_services(query_db, edit_purchase_request)
    logger.info('Edit purchase request successfully')
    return ResponseUtil.success(msg='淇敼鎴愬姛')


@purchase_request_controller.delete(
    '/{purchase_request_ids}',
    summary='Delete purchase request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:remove')],
)
@Log(title='Purchase Request', business_type=BusinessType.DELETE)
async def delete_purchase_request(
    request: Request,
    purchase_request_ids: Annotated[str, Path(description='Purchase request IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_purchase_request = DeletePurchaseRequestModel(ids=purchase_request_ids)
    await PurchaseRequestService.delete_purchase_request_services(query_db, delete_purchase_request)
    logger.info('Delete purchase request successfully')
    return ResponseUtil.success(msg='鍒犻櫎鎴愬姛')


@purchase_request_controller.get(
    '/{purchase_request_id}',
    summary='Get purchase request detail',
    response_model=DynamicResponseModel[PurchaseRequestModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:query')],
)
async def query_detail_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    purchase_request = await PurchaseRequestService.get_purchase_request_detail_services(query_db, purchase_request_id)
    logger.info('Get purchase request detail successfully')
    return ResponseUtil.success(data=purchase_request)


@purchase_request_controller.put(
    '/approve/{purchase_request_id}',
    summary='Approve purchase request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:approve')],
)
@Log(title='Purchase Request', business_type=BusinessType.UPDATE)
async def approve_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseRequestService.approve_purchase_request_services(
        query_db, purchase_request_id, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('Approve purchase request successfully')
    return ResponseUtil.success(msg='瀹℃壒鎴愬姛')


@purchase_request_controller.put(
    '/cancel/{purchase_request_id}',
    summary='Cancel purchase request',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:cancel')],
)
@Log(title='Purchase Request', business_type=BusinessType.UPDATE)
async def cancel_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseRequestService.cancel_purchase_request_services(
        query_db,
        purchase_request_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None) or str(current_user.user.user_id),
    )
    logger.info('Cancel purchase request successfully')
    return ResponseUtil.success(msg='鍙栨秷鎴愬姛')


@purchase_request_controller.post(
    '/{purchase_request_id}/resubmit-approval',
    summary='Resubmit rejected purchase request approval',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:edit')],
)
@Log(title='Purchase Request', business_type=BusinessType.UPDATE)
async def resubmit_purchase_request_approval(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await PurchaseRequestService.resubmit_purchase_request_approval_services(query_db, purchase_request_id)
    logger.info('Resubmit purchase request approval successfully')
    return ResponseUtil.success(msg='重新提交成功')


@purchase_request_controller.post(
    '/{purchase_request_id}/supplier-match',
    summary='Match supplier candidates for purchase request',
    response_model=DataResponseModel[PurchaseRequestSupplierBatchMatchResultModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:edit')],
)
@Log(title='Purchase Request Supplier Match', business_type=BusinessType.UPDATE)
async def match_purchase_request_suppliers(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseRequestSupplierMatchService.match_request_services(
        query_db,
        purchase_request_id,
        operator_id=current_user.user.user_id,
    )
    logger.info('Match purchase request suppliers successfully')
    return ResponseUtil.success(msg='渚涘簲鍟嗗尮閰嶅畬鎴?', data=result)
