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
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_request_service import PurchaseRequestService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_request_controller = APIRouterPro(
    prefix='/purchase/request', order_num=20, tags=['采购管理-采购申请'], dependencies=[PreAuthDependency()]
)


@purchase_request_controller.get(
    '/list',
    summary='获取采购申请分页列表接口',
    description='用于获取采购申请分页列表',
    response_model=PageResponseModel[PurchaseRequestModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:list')],
)
async def get_purchase_request_list(
    request: Request,
    purchase_request_page_query: Annotated[PurchaseRequestPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_request_page_query_result = await PurchaseRequestService.get_purchase_request_list_services(
        query_db, purchase_request_page_query, is_page=True
    )
    logger.info('获取采购申请列表成功')
    return ResponseUtil.success(model_content=purchase_request_page_query_result)


@purchase_request_controller.post(
    '',
    summary='新增采购申请接口',
    description='用于新增采购申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:add')],
)
@Log(title='采购申请', business_type=BusinessType.INSERT)
async def add_purchase_request(
    request: Request,
    add_purchase_request: PurchaseRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_purchase_request.created_by = current_user.user.user_id
    add_purchase_request.created_at = datetime.now()
    add_purchase_request.applicant_id = current_user.user.user_id
    add_purchase_request.applicant_name = (
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None) or str(current_user.user.user_id)
    )
    purchase_request_id = await PurchaseRequestService.add_purchase_request_services(query_db, add_purchase_request)
    logger.info('新增采购申请成功')
    return ResponseUtil.success(data={'id': purchase_request_id})


@purchase_request_controller.put(
    '',
    summary='编辑采购申请接口',
    description='用于编辑采购申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:edit')],
)
@Log(title='采购申请', business_type=BusinessType.UPDATE)
async def edit_purchase_request(
    request: Request,
    edit_purchase_request: PurchaseRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_purchase_request.updated_at = datetime.now()
    edit_purchase_request.updated_by = current_user.user.user_id
    await PurchaseRequestService.edit_purchase_request_services(query_db, edit_purchase_request)
    logger.info('编辑采购申请成功')
    return ResponseUtil.success(msg='修改成功')


@purchase_request_controller.delete(
    '/{purchase_request_ids}',
    summary='删除采购申请接口',
    description='用于删除采购申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:remove')],
)
@Log(title='采购申请', business_type=BusinessType.DELETE)
async def delete_purchase_request(
    request: Request,
    purchase_request_ids: Annotated[str, Path(description='需要删除的采购申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_purchase_request = DeletePurchaseRequestModel(ids=purchase_request_ids)
    await PurchaseRequestService.delete_purchase_request_services(query_db, delete_purchase_request)
    logger.info('删除采购申请成功')
    return ResponseUtil.success(msg='删除成功')


@purchase_request_controller.get(
    '/{purchase_request_id}',
    summary='获取采购申请详情接口',
    description='用于获取指定采购申请的详情信息',
    response_model=DynamicResponseModel[PurchaseRequestModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:query')],
)
async def query_detail_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='采购申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_request = await PurchaseRequestService.get_purchase_request_detail_services(query_db, purchase_request_id)
    logger.info('获取采购申请详情成功')
    return ResponseUtil.success(data=purchase_request)


@purchase_request_controller.put(
    '/approve/{purchase_request_id}',
    summary='审批采购申请接口',
    description='用于审批采购申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:approve')],
)
@Log(title='采购申请', business_type=BusinessType.UPDATE)
async def approve_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='采购申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await PurchaseRequestService.approve_purchase_request_services(
        query_db, purchase_request_id, current_user.user.user_id, current_user.user.nick_name
    )
    logger.info('审批采购申请成功')
    return ResponseUtil.success(msg='审批成功')


@purchase_request_controller.put(
    '/cancel/{purchase_request_id}',
    summary='取消采购申请接口',
    description='用于取消采购申请',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:cancel')],
)
@Log(title='采购申请', business_type=BusinessType.UPDATE)
async def cancel_purchase_request(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='采购申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    await PurchaseRequestService.cancel_purchase_request_services(
        query_db,
        purchase_request_id,
        current_user.user.nick_name or getattr(current_user.user, 'user_name', None) or str(current_user.user.user_id),
    )
    logger.info('取消采购申请成功')
    return ResponseUtil.success(msg='取消成功')
