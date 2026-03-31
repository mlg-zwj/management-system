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
from module_admin.entity.vo.work_order_vo import (
    WorkOrderModel,
    WorkOrderPageQueryModel,
    DeleteWorkOrderModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.work_order_service import WorkOrderService
from utils.log_util import logger
from utils.response_util import ResponseUtil

work_order_controller = APIRouterPro(
    prefix='/production/workOrder', order_num=30, tags=['生产管理-工单管理'], dependencies=[PreAuthDependency()]
)


@work_order_controller.get(
    '/list',
    summary='获取工单分页列表接口',
    description='用于获取工单分页列表',
    response_model=PageResponseModel[WorkOrderModel],
    dependencies=[UserInterfaceAuthDependency('production:workOrder:list')],
)
async def get_work_order_list(
    request: Request,
    work_order_page_query: Annotated[WorkOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_order_page_query_result = await WorkOrderService.get_work_order_list_services(
        query_db, work_order_page_query, is_page=True
    )
    logger.info('获取工单列表成功')
    return ResponseUtil.success(model_content=work_order_page_query_result)


@work_order_controller.post(
    '',
    summary='新增工单接口',
    description='用于新增工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:add')],
)
@Log(title='工单管理', business_type=BusinessType.INSERT)
async def add_work_order(
    request: Request,
    add_work_order: WorkOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    add_work_order.created_by = current_user.user.user_id
    add_work_order.created_at = datetime.now()
    await WorkOrderService.add_work_order_services(query_db, add_work_order)
    logger.info('新增工单成功')
    return ResponseUtil.success(msg='新增成功')


@work_order_controller.put(
    '',
    summary='编辑工单接口',
    description='用于编辑工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:edit')],
)
@Log(title='工单管理', business_type=BusinessType.UPDATE)
async def edit_work_order(
    request: Request,
    edit_work_order: WorkOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    edit_work_order.updated_at = datetime.now()
    edit_work_order.updated_by = current_user.user.user_id
    await WorkOrderService.edit_work_order_services(query_db, edit_work_order)
    logger.info('编辑工单成功')
    return ResponseUtil.success(msg='修改成功')


@work_order_controller.delete(
    '/{work_order_ids}',
    summary='删除工单接口',
    description='用于删除工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:workOrder:remove')],
)
@Log(title='工单管理', business_type=BusinessType.DELETE)
async def delete_work_order(
    request: Request,
    work_order_ids: Annotated[str, Path(description='需要删除的工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()]
) -> Response:
    delete_work_order = DeleteWorkOrderModel(ids=work_order_ids)
    await WorkOrderService.delete_work_order_services(query_db, delete_work_order)
    logger.info('删除工单成功')
    return ResponseUtil.success(msg='删除成功')


@work_order_controller.get(
    '/{work_order_id}',
    summary='获取工单详情接口',
    description='用于获取指定工单的详情信息',
    response_model=DynamicResponseModel[WorkOrderModel],
    dependencies=[UserInterfaceAuthDependency('production:workOrder:query')],
)
async def query_detail_work_order(
    request: Request,
    work_order_id: Annotated[int, Path(description='工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()]
) -> Response:
    work_order = await WorkOrderService.get_work_order_detail_services(query_db, work_order_id)
    logger.info('获取工单详情成功')
    return ResponseUtil.success(data=work_order)
