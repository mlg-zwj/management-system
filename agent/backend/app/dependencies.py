from __future__ import annotations

# 模块职责：集中提供 FastAPI 依赖，包括用户解析、会话归属校验、
# 服务构造和 LLM 适配器选择。
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request
from redis.asyncio import Redis

from backend.app.agent import AgentService
from backend.app.agent.skills.erp_context import run_erp_context_skill
from backend.app.auth import decode_access_token
from backend.app.auth_db.models import AuthUser
from backend.app.auth_db.session import auth_session_factory
from backend.app.config.settings import get_settings
from backend.app.db.session import async_session_factory
from backend.app.erp_handoff import verify_erp_handoff
from backend.app.erp_identity import (
    primary_role_resident_key,
    role_resident_profile,
    user_can_access_role_resident,
)
from backend.app.events import event_bus
from backend.app.llm import DeepSeekLLM, LLMAdapter, LocalQwenLLM, MockLLM
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.platform.workflows.service import WorkflowService
from backend.app.modules.procurement.handlers.buyer_order_workflow import (
    BuyerOrderWorkflow,
)
from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
)
from backend.app.modules.procurement.handlers.external_order_workflow import (
    ExternalOrderWorkflow,
)
from backend.app.modules.procurement.handlers.maintenance_workflow import (
    ProcurementMaintenanceWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_order_query import SupplierOrderQuery
from backend.app.modules.procurement.handlers.supplier_order_workflow import (
    SupplierOrderWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_registry_workflow import (
    SupplierRegistryWorkflow,
)
from backend.app.modules.procurement.handlers.supplier_timeout_workflow import (
    SupplierTimeoutWorkflow,
)
from backend.app.modules.procurement.tracing.service import ProcurementTraceService
from backend.app.services import (
    AIConversationWriter,
    AuditLogWriter,
    EventStore,
    ProcurementOrderService,
    ProcurementSupplierInquiryService,
    SessionStateService,
    UserService,
)
from backend.app.services.session_state import SessionSnapshot


@dataclass(frozen=True, slots=True)
class ErpUserContext:
    """通过 ERP 登录 token 解析出的当前用户身份。"""

    token: str
    scope_type: str
    user_id: str
    user_name: str
    nick_name: str | None
    role_keys: tuple[str, ...]
    permissions: tuple[str, ...]
    partner_id: str | None
    partner_name: str | None
    dept: dict[str, Any]
    site: dict[str, Any]
    raw: dict[str, Any]

    @property
    def is_admin(self) -> bool:
        return self.scope_type == "admin" or "admin" in self.role_keys

    @property
    def is_supplier(self) -> bool:
        return self.scope_type == "supplier" or self.partner_id not in (None, "")

    @property
    def is_buyer_like(self) -> bool:
        return self.is_admin or self.scope_type in {"buyer", "purchase", "procurement"}

    @property
    def partner_id_int(self) -> int | None:
        if self.partner_id in (None, ""):
            return None
        try:
            return int(str(self.partner_id))
        except ValueError:
            return None

    @property
    def display_role(self) -> str:
        if self.is_admin:
            return "admin"
        if self.is_supplier:
            return "supplier"
        return "buyer"

    @property
    def role_resident_key(self) -> str:
        return primary_role_resident_key(
            role_keys=self.role_keys,
            scope_type=self.scope_type,
            permissions=self.permissions,
        )


def _token_value(header: str | None) -> str | None:
    value = (header or "").strip()
    if not value:
        return None
    scheme, _, token = value.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()
    return value


async def get_current_erp_user_optional(
    request: Request,
    x_procurement_token: Annotated[str | None, Header(alias="x-procurement-token")] = None,
    x_erp_token: Annotated[str | None, Header(alias="x-erp-token")] = None,
    x_erp_authorization: Annotated[str | None, Header(alias="x-erp-authorization")] = None,
    x_procurement_handoff: Annotated[str | None, Header(alias="x-procurement-handoff")] = None,
) -> ErpUserContext | None:
    """从 ERP token 读取当前用户身份；没有 token 时不报错。"""

    settings = get_settings()
    token = (
        _token_value(x_procurement_token)
        or _token_value(x_erp_token)
        or _token_value(x_erp_authorization)
    )
    handoff_context: dict[str, Any] | None = None
    if x_procurement_handoff:
        handoff_context = verify_erp_handoff(x_procurement_handoff, settings)
    if not token and x_procurement_handoff:
        return _erp_user_context_from_payload(
            handoff_context or {},
            token=_token_value(x_procurement_handoff) or "",
        )
    if not token:
        return None
    result = run_erp_context_skill(
        base_url=settings.procurement_base_url,
        token=token,
        timeout=10.0,
    )
    if result.get("status") != "ok":
        if result.get("status") == "connection_error":
            request.state.erp_user_context_status = "connection_error"
            request.state.erp_user_context_error = str(
                result.get("message") or "连接 ERP 当前用户接口失败。"
            )
            return None
        raise HTTPException(
            status_code=401,
            detail=str(result.get("message") or "ERP 登录 token 无效或已过期。"),
        )
    context = result.get("context") if isinstance(result.get("context"), dict) else {}
    context = _merge_erp_handoff_context(context, handoff_context)
    return _erp_user_context_from_payload(context, token=token)


def _erp_user_context_from_payload(context: dict[str, Any], *, token: str) -> ErpUserContext:
    user_id = context.get("userId")
    if user_id in (None, ""):
        raise HTTPException(status_code=401, detail="ERP 当前用户缺少 userId。")
    role_keys = context.get("roleKeys")
    permissions = context.get("permissions")
    return ErpUserContext(
        token=token,
        scope_type=str(context.get("scopeType") or "buyer"),
        user_id=str(user_id),
        user_name=str(context.get("userName") or user_id),
        nick_name=str(context.get("nickName"))
        if context.get("nickName") not in (None, "")
        else None,
        role_keys=tuple(str(item) for item in role_keys if item)
        if isinstance(role_keys, list)
        else (),
        permissions=tuple(str(item) for item in permissions if item)
        if isinstance(permissions, list)
        else (),
        partner_id=str(context.get("partnerId"))
        if context.get("partnerId") not in (None, "")
        else None,
        partner_name=str(context.get("partnerName"))
        if context.get("partnerName") not in (None, "")
        else None,
        dept=dict(context.get("dept") or {}) if isinstance(context.get("dept"), dict) else {},
        site=dict(context.get("site") or {}) if isinstance(context.get("site"), dict) else {},
        raw=context,
    )


def _merge_erp_handoff_context(
    context: dict[str, Any],
    handoff_context: dict[str, Any] | None,
) -> dict[str, Any]:
    if not handoff_context:
        return context
    token_user_id = context.get("userId")
    handoff_user_id = handoff_context.get("userId")
    if token_user_id not in (None, "") and handoff_user_id not in (None, ""):
        if str(token_user_id) != str(handoff_user_id):
            return context
    merged = dict(context)
    # ERP token 仍用于写 ERP；handoff 只补齐短期身份票据中更稳定的供应商绑定信息。
    for key in ("partnerId", "partnerName"):
        if merged.get(key) in (None, "") and handoff_context.get(key) not in (None, ""):
            merged[key] = handoff_context[key]
    if (
        merged.get("scopeType") in (None, "", "buyer")
        and handoff_context.get("scopeType") == "supplier"
    ):
        merged["scopeType"] = "supplier"
    if not isinstance(merged.get("roleKeys"), list) and isinstance(
        handoff_context.get("roleKeys"), list
    ):
        merged["roleKeys"] = handoff_context["roleKeys"]
    return merged


async def get_current_erp_user(
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
) -> ErpUserContext:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="缺少 ERP 登录 token。")
    return erp_user


async def get_current_auth_user_optional(
    authorization: Annotated[str | None, Header()] = None,
) -> AuthUser | None:
    """在允许匿名调用的前提下解析可选 bearer token。"""

    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="登录凭证格式不正确")
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    async with auth_session_factory() as session:
        user = await session.get(AuthUser, UUID(str(payload.user_id)))
        if user is None:
            raise HTTPException(status_code=401, detail="用户不存在")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="账号已停用")
        return user


async def get_current_auth_user(
    user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
) -> AuthUser:
    if user is None:
        raise HTTPException(status_code=401, detail="请先登录")
    return user


@lru_cache
def get_session_state_service() -> SessionStateService:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return SessionStateService(async_session_factory, redis_client=redis_client)


async def get_effective_user(
    current_user: Annotated[AuthUser | None, Depends(get_current_auth_user_optional)],
    erp_user: Annotated[ErpUserContext | None, Depends(get_current_erp_user_optional)],
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
):
    settings = get_settings()
    if erp_user is not None:
        return await session_state.ensure_erp_user_identity(
            erp_user.user_id,
            user_name=erp_user.user_name,
        )
    if current_user is not None:
        return await session_state.ensure_auth_user_identity(current_user.id)
    if settings.is_dev:
        return await session_state.ensure_dev_user()
    raise HTTPException(status_code=401, detail="请先登录")


_SESSION_STATE_DEPENDENCY = Depends(get_session_state_service)
_CURRENT_AUTH_USER_OPTIONAL_DEPENDENCY = Depends(get_current_auth_user_optional)
_CURRENT_ERP_USER_OPTIONAL_DEPENDENCY = Depends(get_current_erp_user_optional)


async def require_session_owner(
    session_id: str,
    request: Request = None,  # type: ignore[assignment]
    session_state: SessionStateService = _SESSION_STATE_DEPENDENCY,
    current_user: AuthUser | None = _CURRENT_AUTH_USER_OPTIONAL_DEPENDENCY,
    erp_user: ErpUserContext | None = _CURRENT_ERP_USER_OPTIONAL_DEPENDENCY,
) -> SessionSnapshot:
    """在路由逻辑执行前加载会话，并拒绝非归属用户访问。"""

    snapshot = await session_state.get_session(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")
    if erp_user is not None:
        user = await session_state.ensure_erp_user_identity(
            erp_user.user_id,
            user_name=erp_user.user_name,
        )
    elif current_user is not None:
        user = await session_state.ensure_auth_user_identity(current_user.id)
    elif get_settings().is_dev:
        user = await session_state.ensure_dev_user()
    else:
        raise HTTPException(status_code=401, detail="请先登录")
    state = dict(snapshot.state or {})
    role_resident_key = str(state.get("roleResidentKey") or "").strip().lower()
    if role_resident_key:
        if erp_user is not None:
            if erp_user.is_admin:
                return snapshot
            if erp_user.is_supplier:
                if _is_supplier_owned_session(snapshot, state, user.id, erp_user):
                    return snapshot
                raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")
            if user_can_access_role_resident(
                role_resident_key,
                role_keys=erp_user.role_keys,
                permissions=erp_user.permissions,
                scope_type=erp_user.scope_type,
                is_admin=False,
                is_supplier=erp_user.is_supplier,
            ):
                return snapshot
        elif current_user is not None:
            if current_user.role == "admin":
                return snapshot
            if user_can_access_role_resident(
                role_resident_key,
                current_auth_role=current_user.role,
            ):
                return snapshot
        elif request is not None and await _request_matches_role_resident_fallback(
            request, role_resident_key
        ):
            return snapshot
    if erp_user is not None and erp_user.is_supplier:
        if _is_supplier_owned_session(snapshot, state, user.id, erp_user):
            return snapshot
    if snapshot.user_id != user.id:
        raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")
    return snapshot


async def _request_matches_role_resident_fallback(request: Request, role_resident_key: str) -> bool:
    if getattr(request.state, "erp_user_context_status", None) != "connection_error":
        return False
    if request.method.upper() not in {"POST", "PUT", "PATCH"}:
        return False
    try:
        payload = await request.json()
    except Exception:
        return False
    if not isinstance(payload, dict):
        return False
    active_role_key = str(
        payload.get("activeRoleKey") or payload.get("active_role_key") or ""
    ).strip().lower()
    return bool(active_role_key) and active_role_key == role_resident_key
def _is_supplier_owned_session(
    snapshot: SessionSnapshot,
    state: dict[str, Any],
    user_id: UUID,
    erp_user: ErpUserContext,
) -> bool:
    if state.get("sessionKind") not in {"supplier_resident", "supplier_order_followup"}:
        return False
    if snapshot.user_id == user_id:
        return True
    if erp_user.partner_id_int is None:
        return False
    try:
        return int(str(state.get("erpPartnerId") or "")) == erp_user.partner_id_int
    except (TypeError, ValueError):
        return False


def _role_resident_key_for_auth_user(user: AuthUser) -> str:
    profile = role_resident_profile(user.role)
    return profile.key if profile is not None else user.role


@lru_cache
def get_audit_log_writer() -> AuditLogWriter:
    return AuditLogWriter(async_session_factory)


@lru_cache
def get_event_store() -> EventStore:
    return EventStore(async_session_factory, live_bus=event_bus)


@lru_cache
def get_ai_conversation_writer() -> AIConversationWriter:
    return AIConversationWriter(async_session_factory)


@lru_cache
def get_procurement_supplier_inquiry_service() -> ProcurementSupplierInquiryService:
    return ProcurementSupplierInquiryService(async_session_factory)


@lru_cache
def get_agent_task_service() -> AgentTaskService:
    return AgentTaskService(async_session_factory)


@lru_cache
def get_procurement_trace_service() -> ProcurementTraceService:
    return ProcurementTraceService(async_session_factory)


@lru_cache
def get_workflow_service() -> WorkflowService:
    return WorkflowService(
        async_session_factory,
        agent_tasks=get_agent_task_service(),
    )


@lru_cache
def get_procurement_order_service() -> ProcurementOrderService:
    return ProcurementOrderService(
        async_session_factory,
        agent_tasks=get_agent_task_service(),
    )


@lru_cache
def get_buyer_order_workflow() -> BuyerOrderWorkflow:
    return BuyerOrderWorkflow(
        async_session_factory,
        agent_tasks=get_agent_task_service(),
    )


@lru_cache
def get_external_order_workflow() -> ExternalOrderWorkflow:
    return ExternalOrderWorkflow(
        async_session_factory,
        agent_tasks=get_agent_task_service(),
    )


@lru_cache
def get_procurement_maintenance_workflow() -> ProcurementMaintenanceWorkflow:
    return ProcurementMaintenanceWorkflow(
        async_session_factory,
        submit_purchase_order_quotes=get_buyer_order_workflow().submit_quotes_to_erp,
    )


@lru_cache
def get_supplier_order_workflow() -> SupplierOrderWorkflow:
    return SupplierOrderWorkflow(
        async_session_factory,
        agent_tasks=get_agent_task_service(),
    )


@lru_cache
def get_supplier_order_query() -> SupplierOrderQuery:
    return SupplierOrderQuery(async_session_factory)


@lru_cache
def get_supplier_registry_workflow() -> SupplierRegistryWorkflow:
    return SupplierRegistryWorkflow(async_session_factory)


@lru_cache
def get_supplier_timeout_workflow() -> SupplierTimeoutWorkflow:
    return SupplierTimeoutWorkflow()


@lru_cache
def get_buyer_procurement_task_workflow() -> BuyerProcurementTaskWorkflow:
    return BuyerProcurementTaskWorkflow(
        async_session_factory,
        auth_session_factory,
        session_state=get_session_state_service(),
        event_store=get_event_store(),
        create_procurement_order=(
            get_external_order_workflow().create_external_procurement_order
        ),
        agent_tasks=get_agent_task_service(),
    )


def get_buyer_procurement_task_service() -> BuyerProcurementTaskWorkflow:
    return get_buyer_procurement_task_workflow()


@lru_cache
def get_user_service() -> UserService:
    return UserService(auth_session_factory)


@lru_cache
def get_agent_service() -> AgentService:
    return AgentService(
        session_state=get_session_state_service(),
        event_bus=get_event_store(),  # type: ignore[arg-type]
        llm=get_llm_adapter(),
    )


@lru_cache
def get_llm_adapter() -> LLMAdapter:
    settings = get_settings()
    provider = settings.llm_provider.strip().lower()
    writer = get_ai_conversation_writer()
    if provider == "deepseek":
        return DeepSeekLLM(settings, writer=writer)
    if provider == "local_qwen":
        return LocalQwenLLM(settings, writer=writer)
    if provider == "mock":
        return MockLLM(writer=writer)
    raise HTTPException(status_code=500, detail=f"Unsupported LLM_PROVIDER: {provider}")


def get_admin_token() -> str:
    return get_settings().admin_token
