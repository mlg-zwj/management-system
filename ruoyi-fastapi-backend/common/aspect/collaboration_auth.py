import os
from secrets import compare_digest

from fastapi import Depends, Request, params
from sqlalchemy.ext.asyncio import AsyncSession

from common.context import RequestContext
from config.get_db import get_db
from exceptions.exception import AuthException
from module_admin.entity.vo.user_vo import CurrentUserModel, UserInfoModel
from module_admin.service.login_service import LoginService


def _extract_token(raw_token: str | None) -> str:
    if not raw_token:
        return ''
    token = raw_token.strip()
    if token.lower().startswith('bearer '):
        return token[7:].strip()
    return token


def _build_collaboration_user() -> CurrentUserModel:
    user_id = int(os.getenv('MANAGEMENT_SYSTEM_COLLAB_API_USER_ID', '0') or '0')
    user_name = os.getenv('MANAGEMENT_SYSTEM_COLLAB_API_USER_NAME', 'mold_scheduling_api')
    user = UserInfoModel(
        user_id=user_id,
        user_name=user_name,
        nick_name='Mold Scheduling API',
        user_type='0',
        status='0',
        del_flag='0',
    )
    return CurrentUserModel(
        permissions=['warehouse:partInventory:collaboration'],
        roles=['integration'],
        user=user,
    )


class CollaborationAuth:
    """Authenticate inventory collaboration calls by system token or normal login token."""

    async def __call__(self, request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUserModel:
        raw_token = request.headers.get('Authorization') or request.cookies.get('Admin-Token')
        token = _extract_token(raw_token)
        system_token = os.getenv('MANAGEMENT_SYSTEM_COLLAB_API_TOKEN', '').strip()

        if system_token and token and compare_digest(token, system_token):
            current_user = _build_collaboration_user()
            RequestContext.set_current_user(current_user)
            request.state.auth_source = 'collaboration_api_token'
            return current_user

        if not raw_token:
            raise AuthException(data='', message='用户未登录，请先完成登录')

        current_user = await LoginService.get_current_user(request, raw_token, db)
        request.state.auth_source = 'login_token'
        return current_user


class CollaborationCurrentUser:
    async def __call__(self, request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUserModel:
        try:
            return RequestContext.get_current_user()
        except Exception:
            return await CollaborationAuth()(request, db)


def CollaborationAuthDependency() -> params.Depends:  # noqa: N802
    return Depends(CollaborationAuth())


def CollaborationCurrentUserDependency() -> params.Depends:  # noqa: N802
    return Depends(CollaborationCurrentUser())
