from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.schedule_trigger_event_vo import (
    ScheduleTriggerEventHandleModel,
    ScheduleTriggerEventModel,
    ScheduleTriggerEventPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.schedule_trigger_event_service import ScheduleTriggerEventService
from utils.log_util import logger
from utils.response_util import ResponseUtil

schedule_trigger_event_controller = APIRouterPro(
    prefix='/schedule/triggerEvent',
    order_num=104,
    tags=['Production Management - Schedule Trigger Event'],
    dependencies=[PreAuthDependency()],
)


@schedule_trigger_event_controller.get(
    '/list',
    summary='Get schedule trigger event list',
    description='Get paginated schedule trigger event list',
    response_model=PageResponseModel[ScheduleTriggerEventModel],
    dependencies=[UserInterfaceAuthDependency('production:schedule:list')],
)
async def get_schedule_trigger_event_list(
    request: Request,
    query_object: Annotated[ScheduleTriggerEventPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ScheduleTriggerEventService.get_list_services(query_db, query_object, is_page=True)
    logger.info('Get schedule trigger event list successfully')
    return ResponseUtil.success(model_content=result)


@schedule_trigger_event_controller.get(
    '/{event_id}',
    summary='Get schedule trigger event detail',
    description='Get schedule trigger event detail by id',
    response_model=DynamicResponseModel[ScheduleTriggerEventModel],
    dependencies=[UserInterfaceAuthDependency('production:schedule:query')],
)
async def query_detail_schedule_trigger_event(
    request: Request,
    event_id: Annotated[int, Path(description='Schedule trigger event ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    event = await ScheduleTriggerEventService.get_detail_services(query_db, event_id)
    logger.info('Get schedule trigger event detail successfully')
    event_model = ScheduleTriggerEventModel.model_validate(event) if event else None
    return ResponseUtil.success(data=event_model)


@schedule_trigger_event_controller.put(
    '/{event_id}/handle',
    summary='Handle schedule trigger event',
    description='Mark schedule trigger event as handled',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:schedule:edit')],
)
@Log(title='Schedule Trigger Event', business_type=BusinessType.UPDATE)
async def handle_schedule_trigger_event(
    request: Request,
    event_id: Annotated[int, Path(description='Schedule trigger event ID')],
    handle_model: ScheduleTriggerEventHandleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ScheduleTriggerEventService.handle_event_services(
        query_db,
        event_id,
        'handled',
        handled_by=current_user.user.user_id,
        handled_remark=handle_model.handled_remark
        or f'{current_user.user.nick_name or getattr(current_user.user, "user_name", "")} 已处理',
    )
    logger.info('Handle schedule trigger event successfully')
    return ResponseUtil.success(msg='处理成功')


@schedule_trigger_event_controller.put(
    '/{event_id}/ignore',
    summary='Ignore schedule trigger event',
    description='Mark schedule trigger event as ignored',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('production:schedule:edit')],
)
@Log(title='Schedule Trigger Event', business_type=BusinessType.UPDATE)
async def ignore_schedule_trigger_event(
    request: Request,
    event_id: Annotated[int, Path(description='Schedule trigger event ID')],
    handle_model: ScheduleTriggerEventHandleModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await ScheduleTriggerEventService.handle_event_services(
        query_db,
        event_id,
        'ignored',
        handled_by=current_user.user.user_id,
        handled_remark=handle_model.handled_remark
        or f'{current_user.user.nick_name or getattr(current_user.user, "user_name", "")} 已忽略',
    )
    logger.info('Ignore schedule trigger event successfully')
    return ResponseUtil.success(msg='已忽略')
