"""用户注册、认证、查询和管理员更新服务。"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.policy import VALID_AUTH_ROLES
from backend.app.auth import hash_password, verify_password
from backend.app.auth_db.models import AuthUser

PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
UTC = timezone.utc


class UserExistsError(ValueError):
    pass


class InvalidCredentialsError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class UserCreateInput:
    username: str
    phone: str
    password: str


class UserService:
    """封装认证数据库访问和凭证校验。"""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def register(self, data: UserCreateInput) -> AuthUser:
        username = data.username.strip()
        phone = data.phone.strip()
        if len(username) < 2:
            raise ValueError("用户名至少需要 2 个字符")
        if not PHONE_PATTERN.fullmatch(phone):
            raise ValueError("手机号格式不正确")
        if len(data.password) < 6:
            raise ValueError("密码至少需要 6 位")

        async with self._session_factory() as session:
            existing = await session.execute(
                select(AuthUser).where(or_(AuthUser.username == username, AuthUser.phone == phone))
            )
            if existing.scalar_one_or_none() is not None:
                raise UserExistsError("用户名或手机号已被注册")

            user_count = await session.scalar(select(func.count()).select_from(AuthUser))
            user = AuthUser(
                email=f"{phone}@phone.platform1.local",
                username=username,
                phone=phone,
                hashed_password=hash_password(data.password),
                role="admin" if user_count == 0 else "user",
                is_active=True,
            )
            session.add(user)
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise UserExistsError("用户名或手机号已被注册") from exc
            await session.refresh(user)
            return user

    async def authenticate(self, identifier: str, password: str) -> AuthUser:
        normalized = identifier.strip()
        async with self._session_factory() as session:
            result = await session.execute(
                select(AuthUser).where(
                    or_(AuthUser.username == normalized, AuthUser.phone == normalized)
                )
            )
            user = result.scalar_one_or_none()
            if user is None or not verify_password(password, user.hashed_password):
                raise InvalidCredentialsError("账号不存在或密码错误")
            if not user.is_active:
                raise InvalidCredentialsError("账号已停用，请联系管理员")
            user.last_login_at = datetime.now(UTC)
            await session.commit()
            await session.refresh(user)
            return user

    async def get_user(self, user_id: UUID) -> AuthUser | None:
        async with self._session_factory() as session:
            return await session.get(AuthUser, user_id)

    async def list_users(self) -> list[AuthUser]:
        async with self._session_factory() as session:
            result = await session.execute(select(AuthUser).order_by(AuthUser.created_at.desc()))
            return list(result.scalars().all())

    async def update_user(
        self,
        user_id: UUID,
        *,
        is_active: bool | None = None,
        role: str | None = None,
    ) -> AuthUser | None:
        if role is not None and role not in VALID_AUTH_ROLES:
            raise ValueError("用户角色只能是 admin、buyer、supplier 或 user")

        async with self._session_factory() as session:
            user = await session.get(AuthUser, user_id)
            if user is None:
                return None
            if is_active is not None:
                user.is_active = is_active
            if role is not None:
                user.role = role
            await session.commit()
            await session.refresh(user)
            return user
