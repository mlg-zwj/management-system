"""采购 API 层共享上下文、鉴权和事件派发。"""

from __future__ import annotations

from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import HTTPException

from backend.app.agent.policy import CAPABILITY_PROCUREMENT, policy_for_role
from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import get_settings
from backend.app.dependencies import ErpUserContext
from backend.app.modules.procurement import procurement_event_dispatcher
from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    procurement_order_published_event,
)
from backend.app.services.event_store import EventStore
from backend.app.services.session_state import SessionStateService
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


def clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value not in (None, "")}


async def dispatch_order_published(
    *,
    session_state: SessionStateService,
    event_store: EventStore,
    assignment: dict[str, Any],
    actor: dict[str, Any],
    source: str,
) -> None:
    event = procurement_order_published_event(
        assignment,
        source=source,
        actor=actor,
    )
    await procurement_event_dispatcher.dispatch(
        event,
        ProcurementEventContext(
            session_state=session_state,
            event_store=event_store,
        ),
    )


async def dispatch_supplier_status_event(
    event: Any,
    *,
    session_state: SessionStateService,
    event_store: EventStore,
) -> None:
    await procurement_event_dispatcher.dispatch(
        event,
        ProcurementEventContext(
            session_state=session_state,
            event_store=event_store,
        ),
    )


def actor_payload(user: AuthUser | None, erp_user: ErpUserContext | None) -> dict[str, Any]:
    if erp_user is not None:
        return {
            "source": "erp",
            "residentUserId": str(resident_user_id(user, erp_user)),
            "userId": str(erp_user.user_id),
            "roleKey": erp_user.role_resident_key,
            "roleKeys": list(erp_user.role_keys),
            "partnerId": erp_user.partner_id_int,
        }
    if user is not None:
        return {
            "source": "agent",
            "residentUserId": str(user.id),
            "userId": str(user.id),
            "roleKey": user.role,
        }
    return {"source": "anonymous"}


def erp_supplier_client(token: str) -> ProcurementApiClient:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置 ERP 地址，不能执行供应商采购动作。")
    return ProcurementApiClient(base_url, token=token, timeout=20.0)


def list_erp_procurement_suppliers(token: str) -> list[dict[str, Any]]:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise HTTPException(status_code=503, detail="尚未配置采购系统地址，不能读取供应商列表。")
    try:
        payload = ProcurementApiClient(
            base_url,
            token=token,
            timeout=20.0,
        ).list_procurement_suppliers(limit=500)
    except ProcurementApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403} else 502,
            detail=f"读取供应商列表失败：{exc.message}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    items = payload.get("items") if isinstance(payload, dict) else None
    if items is None and isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, dict):
            items = data.get("items")
    if not isinstance(items, list):
        raise HTTPException(status_code=502, detail="ERP 供应商列表响应格式不正确。")
    return [item for item in items if isinstance(item, dict)]


def require_capability(user: AuthUser, capability: str, detail: str) -> None:
    if not policy_for_role(user.role).allows(capability):
        raise HTTPException(status_code=403, detail=detail)


def require_procurement_actor(
    user: AuthUser | None,
    erp_user: ErpUserContext | None,
    detail: str,
) -> None:
    if erp_user is not None:
        if erp_user.is_buyer_like:
            return
        raise HTTPException(status_code=403, detail=detail)
    if user is not None:
        require_capability(user, CAPABILITY_PROCUREMENT, detail)
        return
    raise HTTPException(status_code=403 if erp_user else 401, detail=detail)


def require_erp_supplier(erp_user: ErpUserContext | None, detail: str) -> None:
    if erp_user is None:
        raise HTTPException(status_code=401, detail="请先通过 ERP 登录。")
    if not erp_user.is_supplier:
        raise HTTPException(status_code=403, detail=detail)
    if erp_user.partner_id_int is None:
        raise HTTPException(status_code=403, detail="ERP 供应商账号缺少 partnerId。")


def resident_user_id(user: AuthUser | None, erp_user: ErpUserContext | None) -> UUID:
    if erp_user is not None:
        return uuid5(NAMESPACE_URL, f"agent:erp-user:{erp_user.user_id}")
    if user is not None:
        return user.id
    raise HTTPException(status_code=401, detail="请先登录。")


def session_response(snapshot: Any) -> dict[str, Any]:
    return {
        "session_id": str(snapshot.id),
        "user_id": str(snapshot.user_id),
        "title": snapshot.title,
        "state": dict(snapshot.state or {}),
    }


def published_supplier_assignments(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [
        item
        for item in value
        if isinstance(item, dict) and item.get("status") == "published"
    ]
