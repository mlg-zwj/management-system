from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.message_center_vo import (
    MessageCenterDeleteModel,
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
    prefix='/system/message',
    order_num=11,
    tags=['Message Center'],
    dependencies=[PreAuthDependency()],
)


@message_center_controller.get(
    '/list',
    summary='Get unified message center list',
    response_model=PageResponseModel[MessageCenterItemModel],
)
async def get_message_center_list(
    request: Request,
    query_object: Annotated[MessageCenterPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MessageCenterService.get_message_center_list_services(query_db, query_object, current_user)
    logger.info('Get unified message list successfully')
    return ResponseUtil.success(model_content=result)


@message_center_controller.get(
    '/detail',
    summary='Get unified message center detail',
    response_model=DataResponseModel[MessageCenterItemModel],
)
async def get_message_center_detail(
    request: Request,
    query_object: Annotated[MessageCenterDetailQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await MessageCenterService.get_message_center_detail_services(query_db, query_object, current_user)
    logger.info('Get unified message detail successfully')
    return ResponseUtil.success(data=result)


@message_center_controller.put(
    '/read',
    summary='Mark message read',
    response_model=ResponseBaseModel,
)
async def mark_message_center_read(
    request: Request,
    payload: MessageCenterReadModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MessageCenterService.mark_message_read_services(query_db, payload, current_user)
    logger.info('Mark unified message read successfully')
    return ResponseUtil.success(msg='标记已读成功')


@message_center_controller.put(
    '/readAll',
    summary='Mark all messages read',
    response_model=ResponseBaseModel,
)
async def mark_all_message_center_read(
    request: Request,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await MessageCenterService.mark_all_messages_read_services(query_db, current_user)
    logger.info('Mark all unified messages read successfully')
    return ResponseUtil.success(msg='全部标记已读成功')


@message_center_controller.delete(
    '/hardDelete/{message_ids}',
    summary='Hard delete notice messages',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:message:remove')],
)
async def hard_delete_message_center_notice(
    request: Request,
    message_ids: Annotated[str, Path(description='Notice message IDs')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    deleted_count = await MessageCenterService.hard_delete_notice_messages_services(
        query_db,
        MessageCenterDeleteModel(ids=message_ids),
        current_user,
    )
    logger.info(f'Hard deleted {deleted_count} message center notices')
    return ResponseUtil.success(msg=f'已硬删除{deleted_count}条消息')
