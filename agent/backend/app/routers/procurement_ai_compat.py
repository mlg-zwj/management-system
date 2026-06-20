"""ERP 采购 AI 会话兼容入口。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict

from backend.app.config.settings import get_settings
from backend.app.dependencies import get_session_state_service
from backend.app.services import SessionSnapshot, SessionStateService

router = APIRouter(tags=["procurement-ai-compat"])


class SupplierSessionBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    supplierCode: str | None = None
    supplierName: str | None = None
    requestKey: str | None = None
    externalInquiryId: str | None = None
    category: str | None = None
    contactPhone: str | None = None
    isDemo: bool | None = None
    isActive: bool | None = None


class SupplierSessionMessageBody(BaseModel):
    model_config = ConfigDict(extra="allow")

    content: str
    orderId: str | None = None
    actorRole: str | None = None


async def require_admin_token(
    x_admin_token: Annotated[str | None, Header(alias="x-admin-token")] = None,
    x_procurement_token: Annotated[str | None, Header(alias="x-procurement-token")] = None,
) -> None:
    settings = get_settings()
    expected = (settings.admin_token or settings.procurement_token or "").strip()
    if not expected and settings.is_dev:
        return
    provided = (x_admin_token or x_procurement_token or "").strip()
    if not expected or provided != expected:
        raise HTTPException(status_code=401, detail="采购 AI 管理凭证无效。")


@router.post("/api/admin/procurement/supplier-session", dependencies=[Depends(require_admin_token)])
async def ensure_supplier_session(
    body: SupplierSessionBody,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
) -> dict[str, Any]:
    supplier_code = _clean_text(body.supplierCode)
    supplier_name = _clean_text(body.supplierName) or supplier_code or "供应商"
    request_key = _clean_text(body.requestKey)
    external_inquiry_id = _clean_text(body.externalInquiryId)
    if not supplier_code:
        raise HTTPException(status_code=400, detail="缺少供应商编码。")

    owner = await session_state.ensure_role_resident_identity("supplier")
    existing = await _find_supplier_session(
        session_state,
        user_id=owner.id,
        supplier_code=supplier_code,
        request_key=request_key,
        external_inquiry_id=external_inquiry_id,
    )
    state_patch = {
        "status": "supplier_ai_session",
        "sessionKind": "procurement_supplier_ai_session",
        "roleResidentKey": "supplier",
        "roleResidentLabel": "供应商",
        "roleResidentTitle": "供应商 AI 会话",
        "procurement": {
            "supplier_code": supplier_code,
            "supplier_name": supplier_name,
            "request_key": request_key or None,
            "external_inquiry_id": external_inquiry_id or None,
            "category": _clean_text(body.category),
            "contact_phone": _clean_text(body.contactPhone),
            "is_demo": bool(body.isDemo),
            "is_active": body.isActive is not False,
        },
    }
    if existing is None:
        snapshot = await session_state.create_session(
            user_id=owner.id,
            title=f"供应商 AI 会话 - {supplier_name}",
            initial_state={
                **state_patch,
                "messages": [
                    _message(
                        role="assistant",
                        content=f"已建立供应商 {supplier_name} 的采购 AI 会话。",
                    )
                ],
            },
        )
    else:
        snapshot = await session_state.patch_state(str(existing.id), state_patch)
    return _supplier_session_payload(snapshot)


@router.post("/api/admin/supplier-sessions/{session_id}/messages", dependencies=[Depends(require_admin_token)])
async def send_supplier_session_message(
    session_id: str,
    body: SupplierSessionMessageBody,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
) -> dict[str, Any]:
    snapshot = await session_state.get_session(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")
    messages = _state_messages(snapshot.state)
    item = _message(
        role=_actor_role(body.actorRole),
        content=body.content,
        order_id=body.orderId,
    )
    messages.append(item)
    await session_state.patch_state(str(snapshot.id), {"messages": messages})
    return {
        "message_id": item["id"],
        "message": item["content"],
        "role": item["role"],
        "created_at": item["created_at"],
    }


@router.get("/api/admin/supplier-sessions/{session_id}/events/snapshot", dependencies=[Depends(require_admin_token)])
async def list_supplier_session_events(
    session_id: str,
    session_state: Annotated[SessionStateService, Depends(get_session_state_service)],
) -> dict[str, Any]:
    snapshot = await session_state.get_session(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")
    return {
        "session_id": str(snapshot.id),
        "events": [
            {
                "id": item.get("id") or f"message-{index}",
                "type": "assistant.message" if item.get("role") == "assistant" else "user.message",
                "role": item.get("role") or "system",
                "content": item.get("content") or "",
                "created_at": item.get("created_at"),
                "data": item,
            }
            for index, item in enumerate(_state_messages(snapshot.state))
        ],
    }


async def _find_supplier_session(
    session_state: SessionStateService,
    *,
    user_id,
    supplier_code: str,
    request_key: str,
    external_inquiry_id: str,
) -> SessionSnapshot | None:
    snapshots = await session_state.list_sessions_for_users([user_id])
    unscoped_match: SessionSnapshot | None = None
    for snapshot in snapshots:
        state = dict(snapshot.state or {})
        procurement = state.get("procurement") if isinstance(state.get("procurement"), dict) else {}
        if state.get("sessionKind") != "procurement_supplier_ai_session":
            continue
        if str(procurement.get("supplier_code") or "") != supplier_code:
            continue
        if request_key or external_inquiry_id:
            if request_key and str(procurement.get("request_key") or "") == request_key:
                return snapshot
            if external_inquiry_id and str(procurement.get("external_inquiry_id") or "") == external_inquiry_id:
                return snapshot
            if not procurement.get("request_key") and not procurement.get("external_inquiry_id"):
                unscoped_match = snapshot
            continue
        if not procurement.get("request_key") and not procurement.get("external_inquiry_id"):
            return snapshot
    return unscoped_match


def _supplier_session_payload(snapshot: SessionSnapshot) -> dict[str, Any]:
    return {
        "session_id": str(snapshot.id),
        "sessionId": str(snapshot.id),
        "state": snapshot.state,
        "createdAt": snapshot.created_at.isoformat() if snapshot.created_at else None,
        "updatedAt": snapshot.updated_at.isoformat() if snapshot.updated_at else None,
    }


def _state_messages(state: dict[str, Any]) -> list[dict[str, Any]]:
    messages = state.get("messages")
    if not isinstance(messages, list):
        return []
    return [dict(item) for item in messages if isinstance(item, dict)]


def _message(*, role: str, content: str, order_id: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": str(uuid4()),
        "role": role,
        "content": content,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if order_id:
        payload["order_id"] = order_id
    return payload


def _actor_role(value: str | None) -> str:
    role = str(value or "").strip().lower()
    if role in {"buyer", "purchase", "purchaser"}:
        return "buyer"
    if role in {"supplier", "vendor"}:
        return "supplier"
    if role in {"assistant", "system"}:
        return role
    return "buyer"


def _clean_text(value: str | None) -> str:
    return str(value or "").strip()
