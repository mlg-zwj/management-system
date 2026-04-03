from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.message_center_vo import (
    MessageCenterDetailQueryModel,
    MessageCenterItemModel,
    MessageCenterPageQueryModel,
    MessageCenterReadModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.message_center_service import MessageCenterService
from utils.log_util import logger
from utils.response_util import ResponseUtil

message_center_controller = APIRouterPro(
    prefix='/system/message', order_num=11, tags=['工作台-消息中心'], dependencies=[PreAuthDependency()]
)


@message_center_controller.get(
    '/list',
    summary='获取统一消息分页列表接口',
    description='用于获取统一消息中心分页列表',
    response_model=PageResponseModel[MessageCenterItemModel],
)
async def get_message_center_list(
    request: Request,
    query_object: Annotated[MessageCenterPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MessageCenterService.get_message_center_list_services(query_db, query_object, current_user)
    logger.info('获取统一消息列表成功')
    return ResponseUtil.success(model_content=result)


@message_center_controller.get(
    '/detail',
    summary='获取统一消息详情接口',
    description='用于获取统一消息详情',
    response_model=DataResponseModel[MessageCenterItemModel],
)
async def get_message_center_detail(
    request: Request,
    query_object: Annotated[MessageCenterDetailQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MessageCenterService.get_message_center_detail_services(query_db, query_object, current_user)
    logger.info('获取统一消息详情成功')
    return ResponseUtil.success(data=result)


@message_center_controller.put(
    '/read',
    summary='标记消息已读接口',
    description='用于标记指定消息为已读',
    response_model=ResponseBaseModel,
)
async def mark_message_center_read(
    request: Request,
    payload: MessageCenterReadModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MessageCenterService.mark_message_read_services(query_db, payload, current_user)
    logger.info('标记统一消息已读成功')
    return ResponseUtil.success(msg='标记已读成功')


@message_center_controller.put(
    '/readAll',
    summary='全部标记已读接口',
    description='用于标记当前用户所有可见消息为已读',
    response_model=ResponseBaseModel,
)
async def mark_all_message_center_read(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MessageCenterService.mark_all_messages_read_services(query_db, current_user)
    logger.info('全部标记统一消息已读成功')
    return ResponseUtil.success(msg='全部标记已读成功')
