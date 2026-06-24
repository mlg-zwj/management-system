"""采购员前置拆单、选地区任务工作流。"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any
from uuid import UUID

from backend.app.config.settings import Settings, get_settings
from backend.app.modules.procurement.adapters.buyer_intake_payloads import (
    _normalize_intake_payload,
)
from backend.app.modules.procurement.adapters.buyer_split_inquiry_groups import (
    DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES,
)
from backend.app.modules.procurement.handlers import (
    buyer_split_publish,
    buyer_split_refresh,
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
