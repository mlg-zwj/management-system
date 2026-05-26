from datetime import datetime
from typing import Annotated

from fastapi import Form, Path, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.outsource_order_vo import (
    DeleteOutsourceOrderModel,
    OutsourceOrderExportModel,
    OutsourceOrderMoldModel,
    OutsourceOrderMoldPageQueryModel,
    OutsourceOrderModel,
    OutsourceOrderPageQueryModel,
    OutsourceTrackingModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.bom_service import BomService
from module_admin.service.outsource_order_service import OutsourceOrderService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

outsource_order_controller = APIRouterPro(
    prefix='/system/outsourceOrder',
    order_num=12,
    tags=['系统管理-委外管理'],
    dependencies=[PreAuthDependency()],
)


@outsource_order_controller.get(
    '/list',
    summary='获取委外工单分页列表接口',
    description='用于获取委外工单分页列表',
    response_model=PageResponseModel[OutsourceOrderModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:list')],
)
async def get_system_outsource_order_list(
    request: Request,
    outsource_order_page_query: Annotated[OutsourceOrderPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    outsource_order_page_query_result = await OutsourceOrderService.get_outsource_order_list_services(
        query_db, outsource_order_page_query, is_page=True
    )
    logger.info('获取委外工单列表成功')
    return ResponseUtil.success(model_content=outsource_order_page_query_result)


@outsource_order_controller.post(
    '/exportByMold',
    summary='按模具导出委外采购单接口',
    description='用于按模具生成委外采购单 Excel',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:list')],
)
@Log(title='委外采购单', business_type=BusinessType.EXPORT)
async def export_outsource_purchase_by_mold(
    request: Request,
    outsource_order_export_query: Annotated[OutsourceOrderExportModel, Form()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    outsource_order_list = await OutsourceOrderService.get_outsource_order_export_data_services(
        query_db, outsource_order_export_query
    )
    export_result = await OutsourceOrderService.export_outsource_purchase_by_mold_services(outsource_order_list)
    export_result = await BomService.append_related_bom_sheet_services(query_db, export_result, outsource_order_list)
    logger.info('按模具导出委外采购单成功')
    return ResponseUtil.streaming(data=bytes2file_response(export_result))


@outsource_order_controller.get(
    '/moldList',
    summary='获取委外管理内模具分页列表接口',
    description='用于获取委外管理中已有委外明细的模具分页列表',
    response_model=PageResponseModel[OutsourceOrderMoldModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:list')],
)
async def get_system_outsource_order_mold_list(
    request: Request,
    outsource_order_mold_page_query: Annotated[OutsourceOrderMoldPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    outsource_order_mold_page_query_result = await OutsourceOrderService.get_outsource_order_mold_list_services(
        query_db, outsource_order_mold_page_query, is_page=True
    )
    logger.info('获取委外管理内模具列表成功')
    return ResponseUtil.success(model_content=outsource_order_mold_page_query_result)


@outsource_order_controller.get(
    '/{outsource_order_id}',
    summary='获取委外工单详情接口',
    description='用于获取指定委外工单的详情信息',
    response_model=DynamicResponseModel[OutsourceOrderModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:query')],
)
async def query_detail_system_outsource_order(
    request: Request,
    outsource_order_id: Annotated[int, Path(description='委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_outsource_order_result = await OutsourceOrderService.get_outsource_order_detail_services(
        query_db, outsource_order_id
    )
    logger.info(f'获取outsource_order_id为{outsource_order_id}的信息成功')
    outsource_order_model = (
        OutsourceOrderModel.model_validate(detail_outsource_order_result) if detail_outsource_order_result else None
    )
    return ResponseUtil.success(model_content=outsource_order_model)


@outsource_order_controller.post(
    '',
    summary='新增委外工单接口',
    description='用于新增委外工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:add')],
)
@Log(title='委外工单', business_type=BusinessType.INSERT)
async def add_system_outsource_order(
    request: Request,
    add_outsource_order: OutsourceOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_outsource_order.created_by = current_user.user.user_id
    add_outsource_order.created_at = datetime.now()
    await OutsourceOrderService.add_outsource_order_services(query_db, add_outsource_order, current_user.user.user_id)
    logger.info('新增委外工单成功')
    return ResponseUtil.success(msg='新增成功')


@outsource_order_controller.put(
    '',
    summary='编辑委外工单接口',
    description='用于编辑委外工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:edit')],
)
@Log(title='委外工单', business_type=BusinessType.UPDATE)
async def edit_system_outsource_order(
    request: Request,
    edit_outsource_order: OutsourceOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_outsource_order.updated_at = datetime.now()
    edit_outsource_order.updated_by = current_user.user.user_id
    await OutsourceOrderService.edit_outsource_order_services(query_db, edit_outsource_order, current_user.user.user_id)
    logger.info('编辑委外工单成功')
    return ResponseUtil.success(msg='修改成功')


@outsource_order_controller.delete(
    '/{outsource_order_ids}',
    summary='删除委外工单接口',
    description='用于删除委外工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:remove')],
)
@Log(title='委外工单', business_type=BusinessType.DELETE)
async def delete_system_outsource_order(
    request: Request,
    outsource_order_ids: Annotated[str, Path(description='需要删除的委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_outsource_order = DeleteOutsourceOrderModel(ids=outsource_order_ids)
    await OutsourceOrderService.delete_outsource_order_services(query_db, delete_outsource_order)
    logger.info('删除委外工单成功')
    return ResponseUtil.success(msg='删除成功')


@outsource_order_controller.post(
    '/send/{outsource_order_id}',
    summary='发单接口',
    description='用于发送委外工单给供应商',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:edit')],
)
@Log(title='委外工单', business_type=BusinessType.UPDATE)
async def send_outsource_order(
    request: Request,
    outsource_order_id: Annotated[int, Path(description='委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceOrderService.send_order_services(query_db, outsource_order_id, current_user.user.user_id)
    logger.info('发单成功')
    return ResponseUtil.success(msg='发单成功')


@outsource_order_controller.post(
    '/complete/{outsource_order_id}',
    summary='完成委外工单接口',
    description='用于标记委外工单完成',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:edit')],
)
@Log(title='委外工单', business_type=BusinessType.UPDATE)
async def complete_outsource_order(
    request: Request,
    outsource_order_id: Annotated[int, Path(description='委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceOrderService.complete_order_services(query_db, outsource_order_id, current_user.user.user_id)
    logger.info('完成委外工单成功')
    return ResponseUtil.success(msg='完成成功')


@outsource_order_controller.post(
    '/cancel/{outsource_order_id}',
    summary='取消委外工单接口',
    description='用于取消委外工单',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:edit')],
)
@Log(title='委外工单', business_type=BusinessType.UPDATE)
async def cancel_outsource_order(
    request: Request,
    outsource_order_id: Annotated[int, Path(description='委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceOrderService.cancel_order_services(query_db, outsource_order_id, current_user.user.user_id)
    logger.info('取消委外工单成功')
    return ResponseUtil.success(msg='取消成功')


@outsource_order_controller.get(
    '/tracking/{outsource_order_id}',
    summary='获取委外跟踪记录接口',
    description='用于获取指定委外工单的跟踪记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:query')],
)
async def get_outsource_tracking_list(
    request: Request,
    outsource_order_id: Annotated[int, Path(description='委外工单ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    tracking_list = await OutsourceOrderService.get_tracking_list_services(query_db, outsource_order_id)
    logger.info(f'获取委外跟踪记录成功')
    return ResponseUtil.success(rows=tracking_list)


@outsource_order_controller.post(
    '/tracking',
    summary='新增委外跟踪记录接口',
    description='用于新增委外跟踪记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceOrder:edit')],
)
@Log(title='委外跟踪', business_type=BusinessType.INSERT)
async def add_outsource_tracking(
    request: Request,
    tracking: OutsourceTrackingModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceOrderService.add_tracking_services(query_db, tracking, current_user.user.user_id)
    logger.info('新增委外跟踪记录成功')
    return ResponseUtil.success(msg='新增成功')
