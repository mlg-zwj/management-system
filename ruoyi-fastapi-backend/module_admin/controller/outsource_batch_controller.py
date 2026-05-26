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
from module_admin.entity.vo.outsource_batch_vo import (
    DeleteOutsourceBatchItemModel,
    DeleteOutsourceBatchModel,
    OutsourceBatchAddItemsModel,
    OutsourceBatchItemModel,
    OutsourceBatchItemPageQueryModel,
    OutsourceBatchModel,
    OutsourceBatchPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.outsource_batch_service import OutsourceBatchService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

outsource_batch_controller = APIRouterPro(
    prefix='/system/outsourceBatch',
    order_num=13,
    tags=['系统管理-委外批次'],
    dependencies=[PreAuthDependency()],
)


@outsource_batch_controller.get(
    '/list',
    summary='获取委外批次分页列表接口',
    response_model=PageResponseModel[OutsourceBatchModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:list')],
)
async def get_system_outsource_batch_list(
    request: Request,
    outsource_batch_page_query: Annotated[OutsourceBatchPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await OutsourceBatchService.get_outsource_batch_list_services(
        query_db, outsource_batch_page_query, is_page=True
    )
    logger.info('获取委外批次列表成功')
    return ResponseUtil.success(model_content=result)


@outsource_batch_controller.get(
    '/{batch_id}',
    summary='获取委外批次详情接口',
    response_model=DynamicResponseModel[OutsourceBatchModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:query')],
)
async def query_detail_system_outsource_batch(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await OutsourceBatchService.get_outsource_batch_detail_services(query_db, batch_id)
    logger.info('获取委外批次详情成功')
    return ResponseUtil.success(data=result)


@outsource_batch_controller.post(
    '',
    summary='新增委外批次接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:add')],
)
@Log(title='委外批次', business_type=BusinessType.INSERT)
async def add_system_outsource_batch(
    request: Request,
    add_outsource_batch: OutsourceBatchModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_outsource_batch.created_by = current_user.user.user_id
    add_outsource_batch.created_at = datetime.now()
    result = await OutsourceBatchService.add_outsource_batch_services(
        query_db, add_outsource_batch, current_user.user.user_id
    )
    logger.info('新增委外批次成功')
    return ResponseUtil.success(data={'id': result.id, 'batchNo': result.batch_no}, msg='新增成功')


@outsource_batch_controller.put(
    '',
    summary='编辑委外批次接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次', business_type=BusinessType.UPDATE)
async def edit_system_outsource_batch(
    request: Request,
    edit_outsource_batch: OutsourceBatchModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_outsource_batch.updated_by = current_user.user.user_id
    edit_outsource_batch.updated_at = datetime.now()
    await OutsourceBatchService.edit_outsource_batch_services(
        query_db, edit_outsource_batch, current_user.user.user_id
    )
    logger.info('编辑委外批次成功')
    return ResponseUtil.success(msg='修改成功')


@outsource_batch_controller.delete(
    '/{batch_ids}',
    summary='删除委外批次接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:remove')],
)
@Log(title='委外批次', business_type=BusinessType.DELETE)
async def delete_system_outsource_batch(
    request: Request,
    batch_ids: Annotated[str, Path(description='需要删除的委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.delete_outsource_batch_services(
        query_db, DeleteOutsourceBatchModel(ids=batch_ids), current_user.user.user_id
    )
    logger.info('删除委外批次成功')
    return ResponseUtil.success(msg='删除成功')


@outsource_batch_controller.post(
    '/{batch_id}/export',
    summary='按委外批次导出委外采购单接口',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:export')],
)
@Log(title='委外批次采购单', business_type=BusinessType.EXPORT)
async def export_outsource_batch_purchase(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    batch_ids: Annotated[str | None, Form(alias='batchIds')] = None,
    operation_no: Annotated[str | None, Form(alias='operationNo')] = None,
) -> Response:
    export_result = await OutsourceBatchService.export_outsource_batch_services(
        query_db, batch_id, current_user.user.user_id, batch_ids=batch_ids, operation_no=operation_no
    )
    logger.info('按委外批次导出委外采购单成功')
    return ResponseUtil.streaming(data=bytes2file_response(export_result))


@outsource_batch_controller.post(
    '/send/{batch_id}',
    summary='委外批次发外接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次', business_type=BusinessType.UPDATE)
async def send_outsource_batch(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.send_outsource_batch_services(query_db, batch_id, current_user.user.user_id)
    logger.info('委外批次发外成功')
    return ResponseUtil.success(msg='发外成功')


@outsource_batch_controller.post(
    '/complete/{batch_id}',
    summary='委外批次完成接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次', business_type=BusinessType.UPDATE)
async def complete_outsource_batch(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.complete_outsource_batch_services(query_db, batch_id, current_user.user.user_id)
    logger.info('委外批次完成成功')
    return ResponseUtil.success(msg='完成成功')


@outsource_batch_controller.post(
    '/cancel/{batch_id}',
    summary='委外批次作废接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次', business_type=BusinessType.UPDATE)
async def cancel_outsource_batch(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.cancel_outsource_batch_services(query_db, batch_id, current_user.user.user_id)
    logger.info('委外批次作废成功')
    return ResponseUtil.success(msg='作废成功')


@outsource_batch_controller.get(
    '/{batch_id}/items',
    summary='获取委外批次明细分页列表接口',
    response_model=PageResponseModel[OutsourceBatchItemModel],
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:query')],
)
async def get_system_outsource_batch_item_list(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    page_num: Annotated[int, Query(alias='pageNum')] = 1,
    page_size: Annotated[int, Query(alias='pageSize')] = 10,
) -> Response:
    query = OutsourceBatchItemPageQueryModel(batch_id=batch_id, page_num=page_num, page_size=page_size)
    result = await OutsourceBatchService.get_outsource_batch_item_list_services(query_db, query, is_page=True)
    logger.info('获取委外批次明细列表成功')
    return ResponseUtil.success(model_content=result)


@outsource_batch_controller.post(
    '/{batch_id}/items',
    summary='批量加入委外批次明细接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次明细', business_type=BusinessType.INSERT)
async def add_system_outsource_batch_items(
    request: Request,
    batch_id: Annotated[int, Path(description='委外批次ID')],
    add_items: OutsourceBatchAddItemsModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.add_outsource_batch_items_services(
        query_db, batch_id, add_items, current_user.user.user_id
    )
    logger.info('加入委外批次明细成功')
    return ResponseUtil.success(msg='加入成功')


@outsource_batch_controller.delete(
    '/items/{item_ids}',
    summary='移除委外批次明细接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:outsourceBatch:edit')],
)
@Log(title='委外批次明细', business_type=BusinessType.DELETE)
async def delete_system_outsource_batch_items(
    request: Request,
    item_ids: Annotated[str, Path(description='需要移除的委外批次明细ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourceBatchService.delete_outsource_batch_items_services(
        query_db, DeleteOutsourceBatchItemModel(ids=item_ids), current_user.user.user_id
    )
    logger.info('移除委外批次明细成功')
    return ResponseUtil.success(msg='移除成功')
