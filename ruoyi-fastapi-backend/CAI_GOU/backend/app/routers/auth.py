"""认证和管理员用户管理 API 路由。"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.agent.policy import VALID_AUTH_ROLES
from backend.app.auth import create_access_token
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import (
    ErpUserContext,
    get_audit_log_writer,
    get_current_auth_user,
    get_current_erp_user,
    get_user_service,
)
from backend.app.erp_identity import available_role_resident_payloads
from backend.app.services import (
    AuditLogWriter,
    InvalidCredentialsError,
    UserCreateInput,
    UserExistsError,
    UserService,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


async def require_admin_token(
    x_admin_token: Annotated[str | None, Header(alias="x-admin-token")] = None,
) -> None:
    settings = get_settings()
    if not settings.admin_token or x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="管理员 Token 无效")


class RegisterBody(BaseModel):
    """公开注册接口接收的注册请求体。"""

    username: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    password: str = Field(min_length=6, max_length=128)


class LoginBody(BaseModel):
    identifier: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    username: str
    phone: str | None
    email: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class AuthResponse(BaseModel):
    """登录/注册接口返回的用户资料和 bearer token。"""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ErpContextResponse(BaseModel):
    scopeType: str
    userId: str
    userName: str
    nickName: str | None = None
    roleKeys: list[str]
    permissions: list[str]
    partnerId: str | None = None
    partnerName: str | None = None
    dept: dict[str, object]
    site: dict[str, object]
    displayRole: str
    availableRoleResidents: list[dict[str, object]]


class UpdateUserBody(BaseModel):
    is_active: bool | None = None
    role: Literal["admin", "buyer", "supplier", "user"] | None = None


def serialize_user(user: AuthUser) -> UserResponse:
    role = user.role if user.role in VALID_AUTH_ROLES else "user"
    return UserResponse(
        id=str(user.id),
        username=user.username,
        phone=user.phone,
        email=user.email,
        role=role,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def auth_response(user: AuthUser) -> AuthResponse:
    return AuthResponse(access_token=create_access_token(user.id), user=serialize_user(user))


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(
    body: RegisterBody,
    request: Request,
    user_service: Annotated[UserService, Depends(get_user_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
) -> AuthResponse:
    try:
        user = await user_service.register(
            UserCreateInput(
                username=body.username,
                phone=body.phone,
                password=body.password,
            )
        )
    except UserExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await audit_log.write(
        action="auth.register",
        resource_type="user",
        actor_user_id=user.id,
        actor_ip=request.client.host if request.client else None,
        resource_id=str(user.id),
        metadata={"username": user.username, "phone": user.phone},
    )
    return auth_response(user)


@router.post("/login", response_model=AuthResponse)
async def login(
    body: LoginBody,
    request: Request,
    user_service: Annotated[UserService, Depends(get_user_service)],
    audit_log: Annotated[AuditLogWriter, Depends(get_audit_log_writer)],
) -> AuthResponse:
    try:
        user = await user_service.authenticate(body.identifier, body.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    await audit_log.write(
        action="auth.login",
        resource_type="user",
        actor_user_id=user.id,
        actor_ip=request.client.host if request.client else None,
        resource_id=str(user.id),
        metadata={"username": user.username},
    )
    return auth_response(user)


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[AuthUser, Depends(get_current_auth_user)]) -> UserResponse:
    return serialize_user(user)


@router.get("/erp-context", response_model=ErpContextResponse)
async def erp_context(
    erp_user: Annotated[ErpUserContext, Depends(get_current_erp_user)],
) -> ErpContextResponse:
    return ErpContextResponse(
        scopeType=erp_user.scope_type,
        userId=erp_user.user_id,
        userName=erp_user.user_name,
        nickName=erp_user.nick_name,
        roleKeys=list(erp_user.role_keys),
        permissions=list(erp_user.permissions),
        partnerId=erp_user.partner_id,
        partnerName=erp_user.partner_name,
        dept=erp_user.dept,
        site=erp_user.site,
        displayRole=erp_user.display_role,
        availableRoleResidents=available_role_resident_payloads(
            role_keys=erp_user.role_keys,
            permissions=erp_user.permissions,
            scope_type=erp_user.scope_type,
            is_admin=erp_user.is_admin,
            is_supplier=erp_user.is_supplier,
        ),
    )


@router.get(
    "/users",
    response_model=list[UserResponse],
    dependencies=[Depends(require_admin_token)],
)
async def list_users(
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> list[UserResponse]:
    return [serialize_user(user) for user in await user_service.list_users()]


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(require_admin_token)],
)
async def update_user(
    user_id: UUID,
    body: UpdateUserBody,
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> UserResponse:
    try:
        user = await user_service.update_user(user_id, is_active=body.is_active, role=body.role)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    return serialize_user(user)
