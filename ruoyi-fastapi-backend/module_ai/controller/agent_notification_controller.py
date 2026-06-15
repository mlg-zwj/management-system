"""
AI 对话通知 Controller — 供 Agent 前端轮询
"""
from typing import Annotated

from fastapi import Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from module_admin.entity.vo.user_vo import CurrentUserModel
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_ai.service.agent_notification_service import AgentNotificationService
from utils.response_util import ResponseUtil

agent_notification_controller = APIRouterPro(
    prefix='/api/ai/agent-notification',
    order_num=26,
    tags=['AI Management - Agent Notification'],
    dependencies=[PreAuthDependency()],
)


@agent_notification_controller.get(
    '/list',
    summary='获取未读通知（轮询接口）',
    response_model=DataResponseModel,
)
async def get_notification_list(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    since_id: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    """Agent 前端每 10 秒轮询此接口获取新通知"""
    user_id = current_user.user.user_id if current_user.user else 0
    notifications = await AgentNotificationService.list_unread(
        query_db, user_id, since_id=since_id, limit=limit,
    )
    return ResponseUtil.success(data=notifications)


@agent_notification_controller.get(
    '/recent',
    summary='获取最近通知',
    response_model=DataResponseModel,
)
async def get_recent_notifications(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    user_id = current_user.user.user_id if current_user.user else 0
    notifications = await AgentNotificationService.list_recent(
        query_db, user_id, limit=limit,
    )
    return ResponseUtil.success(data=notifications)


@agent_notification_controller.post(
    '/{notification_id}/read',
    summary='标记通知已读',
    response_model=DataResponseModel,
)
async def mark_notification_read(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    notification_id: Annotated[int, Path()],
):
    user_id = current_user.user.user_id if current_user.user else 0
    await AgentNotificationService.mark_read(query_db, notification_id, user_id)
    await query_db.commit()
    return ResponseUtil.success(msg='已标记已读')


@agent_notification_controller.post(
    '/read-all',
    summary='全部标记已读',
    response_model=DataResponseModel,
)
async def mark_all_read(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    user_id = current_user.user.user_id if current_user.user else 0
    count = await AgentNotificationService.mark_all_read(query_db, user_id)
    await query_db.commit()
    return ResponseUtil.success(msg=f'已标记 {count} 条通知为已读')
