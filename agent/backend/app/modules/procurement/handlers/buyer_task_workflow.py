"""采购员前置拆单、选地区任务工作流。"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, Any
from uuid import UUID

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters import buyer_resident_tasks
from backend.app.modules.procurement.adapters.buyer_split_inquiry_groups import (
    DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES,
)
from backend.app.modules.procurement.handlers import (
    buyer_split_publish,
    buyer_split_refresh,
    buyer_task_terminal_guard,
    buyer_task_identity,
    buyer_task_projection,
    buyer_task_sync_delete,
)
from backend.app.modules.procurement.ports.order_projection import CreateProcurementOrder
from backend.app.workflow.procurement.client import ProcurementApiClient

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from backend.app.db.models.user import User
    from backend.app.platform.tasks.service import AgentTaskService
    from backend.app.services.event_store import EventStore
    from backend.app.services.session_state import SessionStateService

ERP_SPLIT_TIMEOUT_SECONDS = 30.0


class BuyerProcurementTaskWorkflow:
    """管理 ERP 审批后落到采购员常驻会话里的待处理任务。"""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        auth_session_factory: Callable[[], AsyncSession],
        *,
        session_state: SessionStateService,
        event_store: EventStore,
        create_procurement_order: CreateProcurementOrder,
        agent_tasks: AgentTaskService | None = None,
        close_purchase_orders_by_keys: Callable[..., Any] | None = None,
        erp_client_factory: Callable[[str, str, float], Any] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._auth_session_factory = auth_session_factory
        self._session_state = session_state
        self._event_store = event_store
        self._create_procurement_order = create_procurement_order
        self._agent_tasks = agent_tasks
        self._close_purchase_orders_by_keys = close_purchase_orders_by_keys
        self._erp_client_factory = erp_client_factory or (
            lambda base_url, token, timeout: ProcurementApiClient(
                base_url,
                token=token,
                timeout=timeout,
            )
        )

    async def create_from_external_payload(
        self,
        payload: dict[str, Any],
        *,
        settings: Settings | None = None,
    ) -> dict[str, Any]:
        runtime_settings = settings or get_settings()
        normalized_payload = _normalize_intake_payload(payload)
        buyer_user = await self._resolve_buyer_user(normalized_payload, runtime_settings)
        return await buyer_task_projection.create_from_external_payload(
            session_state=self._session_state,
            event_store=self._event_store,
            agent_tasks=self._agent_tasks,
            buyer_user=buyer_user,
            payload=payload,
            normalized_payload=normalized_payload,
            settings=runtime_settings,
        )

    async def sync_delete_from_external_payload(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return await buyer_task_sync_delete.sync_delete_buyer_procurement_task(
            session_state=self._session_state,
            agent_tasks=self._agent_tasks,
            payload=payload,
            close_purchase_orders_by_keys=self._close_purchase_orders_by_keys,
        )

    async def list_current_external_tasks(self) -> dict[str, Any]:
        return await buyer_task_sync_delete.list_current_buyer_procurement_tasks(
            session_state=self._session_state,
            agent_tasks=self._agent_tasks,
        )

    async def refresh_split_detail(
        self,
        *,
        task_id: str | UUID,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        return await buyer_split_refresh.refresh_split_detail(
            session_state=self._session_state,
            erp_client_factory=self._erp_client_factory,
            upsert_task_in_resident=self._upsert_task_in_resident,
            task_id=task_id,
            erp_token=erp_token,
            settings=runtime_settings,
            split_timeout_seconds=ERP_SPLIT_TIMEOUT_SECONDS,
        )

    async def publish_inquiry(
        self,
        *,
        task_id: str | UUID,
        actor_user_id: str | UUID,
        payload: dict[str, Any],
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        task = await buyer_task_terminal_guard.resident_task(self._session_state, str(task_id))
        if task is not None:
            await buyer_task_terminal_guard.reject_terminal_purchase_request(
                task,
                settings=runtime_settings,
                sync_delete=self.sync_delete_from_external_payload,
            )
        return await buyer_split_publish.publish_inquiry_task(
            session_state=self._session_state,
            event_store=self._event_store,
            erp_client_factory=self._erp_client_factory,
            create_procurement_order=self._create_procurement_order,
            agent_tasks=self._agent_tasks,
            upsert_task_in_resident=self._upsert_task_in_resident,
            upsert_unified_task_projection=self._upsert_unified_task_projection,
            task_id=str(task_id),
            payload=payload,
            erp_token=erp_token,
            settings=runtime_settings,
            split_timeout_seconds=ERP_SPLIT_TIMEOUT_SECONDS,
            default_reply_timeout_minutes=DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES,
        )

    async def publish_inquiry_for_request_id(
        self,
        *,
        request_id: str | int,
        actor_user_id: str | UUID,
        payload: dict[str, Any],
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        task = await self._ensure_request_id_task(
            request_id=request_id,
            actor_user_id=actor_user_id,
            erp_token=erp_token,
            settings=runtime_settings,
        )
        if task is None:
            return None
        return await self.publish_inquiry(
            task_id=task["id"],
            actor_user_id=actor_user_id,
            payload=payload,
            erp_token=erp_token,
            settings=runtime_settings,
        )

    async def _resolve_buyer_user(self, payload: dict[str, Any], settings: Settings) -> User:
        return await buyer_task_identity.resolve_buyer_user(
            auth_session_factory=self._auth_session_factory,
            session_state=self._session_state,
            payload=payload,
            settings=settings,
        )

    async def _upsert_task_in_resident(
        self,
        session_id: str | UUID,
        task: dict[str, Any],
        *,
        announce: bool,
    ):
        return await buyer_task_projection.upsert_task_in_resident(
            session_state=self._session_state,
            event_store=self._event_store,
            session_id=session_id,
            task=task,
            announce=announce,
        )

    async def _upsert_unified_task_projection(self, task: dict[str, Any]) -> None:
        await buyer_task_projection.upsert_unified_task_projection(
            agent_tasks=self._agent_tasks,
            task=task,
        )

    async def _ensure_request_id_task(
        self,
        *,
        request_id: str | int,
        actor_user_id: str | UUID,
        erp_token: str | None,
        settings: Settings,
    ) -> dict[str, Any] | None:
        resident_owner = await self._session_state.ensure_role_resident_identity("purchase_user")
        resident = await self._session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
        request_id_text = str(request_id).strip()
        if not request_id_text:
            return None
        await buyer_task_terminal_guard.reject_terminal_purchase_request(
            {"requestId": request_id_text},
            settings=settings,
            sync_delete=self.sync_delete_from_external_payload,
        )
        split_detail = await self._load_split_request_detail(request_id_text, erp_token, settings)
        if not split_detail:
            return None
        request_no = _first_text(
            split_detail.get("requestNo"),
            split_detail.get("request_no"),
            split_detail.get("orderNo"),
            split_detail.get("order_no"),
        )
        request_key = f"purchase-approved:{request_no or request_id_text}"
        existing_task = buyer_resident_tasks.find_task_by_request_key(resident.state, request_key)
        if existing_task is None:
            existing_task = buyer_resident_tasks.find_task_history_by_request_key(
                resident.state,
                request_key,
            )
        if existing_task is None:
            existing_task = _find_task_by_request_identity(resident.state, request_id_text)
        if existing_task is not None:
            return existing_task
        create_payload = {
            **split_detail,
            "requestKey": request_key,
            "requestId": request_id_text,
            "requestNo": request_no,
            "orderNo": request_no,
            "orderType": "quote",
            "priceStatus": "pending_split",
            "buyerAuthUserId": str(actor_user_id) if str(actor_user_id).strip() else None,
            "splitDetail": split_detail,
        }
        projection = await self.create_from_external_payload(create_payload, settings=settings)
        return projection.get("task")

    async def _load_split_request_detail(
        self,
        request_id: str,
        erp_token: str | None,
        settings: Settings,
    ) -> dict[str, Any] | None:
        token = str(erp_token or "").strip()
        base_url = str(settings.procurement_base_url or "").strip()
        if not token or not base_url:
            return None
        try:
            request_int = int(str(request_id))
        except (TypeError, ValueError):
            return None
        client = self._erp_client_factory(base_url, token, ERP_SPLIT_TIMEOUT_SECONDS)
        try:
            response = await asyncio.to_thread(client.get_split_detail, request_int)
        except Exception:
            return None
        return _erp_data_object(response)


def _find_task_by_request_identity(state: dict[str, Any], request_id: str) -> dict[str, Any] | None:
    tasks = state.get("buyer_procurement_tasks")
    if not isinstance(tasks, list):
        return None
    normalized = request_id.strip().lower()
    if not normalized:
        return None
    for item in tasks:
        if isinstance(item, dict) and _task_matches_request_identity(item, normalized):
            return dict(item)
    history = state.get("buyer_procurement_task_history")
    if isinstance(history, list):
        for item in history:
            if isinstance(item, dict) and _task_matches_request_identity(item, normalized):
                return dict(item)
    return None


def _task_matches_request_identity(task: dict[str, Any], request_id: str) -> bool:
    candidates = [
        task.get("requestKey"),
        task.get("requestNo"),
        task.get("orderNo"),
        task.get("externalRequestId"),
        task.get("externalOrderId"),
    ]
    erp_payload = task.get("erpPayload")
    if isinstance(erp_payload, dict):
        candidates.extend(
            [
                erp_payload.get("requestKey"),
                erp_payload.get("requestNo"),
                erp_payload.get("orderNo"),
                erp_payload.get("requestId"),
            ]
        )
    payload = task.get("payload")
    if isinstance(payload, dict):
        nested_erp_payload = payload.get("erpPayload")
        if isinstance(nested_erp_payload, dict):
            candidates.extend(
                [
                    nested_erp_payload.get("requestKey"),
                    nested_erp_payload.get("requestNo"),
                    nested_erp_payload.get("orderNo"),
                    nested_erp_payload.get("requestId"),
                ]
            )
    for candidate in candidates:
        if candidate in (None, ""):
            continue
        if str(candidate).strip().lower() == request_id:
            return True
    return False


def _first_text(*values: Any) -> str | None:
    for value in values:
        if value in (None, ""):
            continue
        text = str(value).strip()
        if text:
            return text
    return None


def _erp_data_object(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict):
        return dict(data)
    return dict(payload) if isinstance(payload, dict) else {}
