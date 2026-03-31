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
from module_admin.entity.vo.purchase_request_detail_vo import (
    PurchaseRequestDetailModel,
    PurchaseRequestDetailPageQueryModel,
    DeletePurchaseRequestDetailModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from utils.log_util import logger
from utils.response_util import ResponseUtil

purchase_request_detail_controller = APIRouterPro(
    prefix='/purchase/request/detail', order_num=21, tags=['采购管理-采购申请详情'], dependencies=[PreAuthDependency()]
)


@purchase_request_detail_controller.get(
    '/list',
    summary='获取采购申请详情分页列表接口',
    description='用于获取采购申请详情分页列表',
    response_model=PageResponseModel[PurchaseRequestDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:list')],
)
async def get_purchase_request_detail_list(
    request: Request,
    purchase_request_detail_page_query: Annotated[PurchaseRequestDetailPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_request_detail_page_query_result = await PurchaseRequestDetailService.get_purchase_request_detail_list_services(
        query_db, purchase_request_detail_page_query, is_page=True
    )
    logger.info('获取采购申请详情列表成功')
    return ResponseUtil.success(model_content=purchase_request_detail_page_query_result)


@purchase_request_detail_controller.post(
    '',
    summary='新增采购申请详情接口',
    description='用于新增采购申请详情',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:add')],
)
@Log(title='采购申请详情', business_type=BusinessType.INSERT)
async def add_purchase_request_detail(
    request: Request,
    add_purchase_request_detail: PurchaseRequestDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_purchase_request_detail.created_by = current_user.user.user_id
    add_purchase_request_detail.created_at = datetime.now()
    await PurchaseRequestDetailService.add_purchase_request_detail_services(query_db, add_purchase_request_detail)
    logger.info('新增采购申请详情成功')
    return ResponseUtil.success(msg='新增成功')


@purchase_request_detail_controller.put(
    '',
    summary='编辑采购申请详情接口',
    description='用于编辑采购申请详情',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:edit')],
)
@Log(title='采购申请详情', business_type=BusinessType.UPDATE)
async def edit_purchase_request_detail(
    request: Request,
    edit_purchase_request_detail: PurchaseRequestDetailModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_purchase_request_detail.updated_at = datetime.now()
    edit_purchase_request_detail.updated_by = current_user.user.user_id
    await PurchaseRequestDetailService.edit_purchase_request_detail_services(query_db, edit_purchase_request_detail)
    logger.info('编辑采购申请详情成功')
    return ResponseUtil.success(msg='修改成功')


@purchase_request_detail_controller.delete(
    '/{purchase_request_detail_ids}',
    summary='删除采购申请详情接口',
    description='用于删除采购申请详情',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:remove')],
)
@Log(title='采购申请详情', business_type=BusinessType.DELETE)
async def delete_purchase_request_detail(
    request: Request,
    purchase_request_detail_ids: Annotated[str, Path(description='需要删除的采购申请详情ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_purchase_request_detail = DeletePurchaseRequestDetailModel(ids=purchase_request_detail_ids)
    await PurchaseRequestDetailService.delete_purchase_request_detail_services(query_db, delete_purchase_request_detail)
    logger.info('删除采购申请详情成功')
    return ResponseUtil.success(msg='删除成功')


@purchase_request_detail_controller.get(
    '/{purchase_request_detail_id}',
    summary='获取采购申请详情详情接口',
    description='用于获取指定采购申请详情的详情信息',
    response_model=DynamicResponseModel[PurchaseRequestDetailModel],
    dependencies=[UserInterfaceAuthDependency('purchase:request:detail:query')],
)
async def query_detail_purchase_request_detail(
    request: Request,
    purchase_request_detail_id: Annotated[int, Path(description='采购申请详情ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    purchase_request_detail = await PurchaseRequestDetailService.get_purchase_request_detail_detail_services(query_db, purchase_request_detail_id)
    logger.info('获取采购申请详情详情成功')
    return ResponseUtil.success(data=purchase_request_detail)
