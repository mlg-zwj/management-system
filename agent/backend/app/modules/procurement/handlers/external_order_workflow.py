"""外部采购单创建 workflow facade。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.procurement.handlers import (
    external_order_projection,
    order_repository,
    supplier_registry,
    supplier_tasks,
)
from backend.app.platform.tasks.service import AgentTaskService

DEFAULT_QUOTE_TTL_HOURS = 24
DEFAULT_REPLY_TIMEOUT_MINUTES = 30


@dataclass(slots=True)
class ExternalOrderWorkflow:
    session_factory: Callable[[], AsyncSession]
    agent_tasks: AgentTaskService | None = None
    default_quote_ttl_hours: int = DEFAULT_QUOTE_TTL_HOURS
    default_reply_timeout_minutes: int = DEFAULT_REPLY_TIMEOUT_MINUTES

    async def create_external_procurement_order(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        transaction = await external_order_projection.create_external_procurement_order(
            self.session_factory,
            payload,
            default_quote_ttl_hours=self.default_quote_ttl_hours,
            default_reply_timeout_minutes=self.default_reply_timeout_minutes,
            dependencies=external_order_projection.default_external_order_projection_dependencies(
                get_order_by_request_key=order_repository.get_order_by_request_key,
                assignments_for_order=order_repository.assignments_for_order,
                ensure_supplier_from_external=supplier_registry.ensure_supplier_from_external,
            ),
        )
        await self._upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
        return transaction.result

    async def award_external_procurement_order(
        self,
        order_id: str | UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        transaction = await external_order_projection.award_external_procurement_order(
            self.session_factory,
            order_id,
            payload,
            default_reply_timeout_minutes=self.default_reply_timeout_minutes,
            dependencies=external_order_projection.default_external_order_projection_dependencies(
                get_order_by_request_key=order_repository.get_order_by_request_key,
                assignments_for_order=order_repository.assignments_for_order,
                ensure_supplier_from_external=supplier_registry.ensure_supplier_from_external,
            ),
        )
        await self._upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
        return transaction.result

    async def _upsert_supplier_agent_tasks(self, assignments: list[dict[str, Any]]) -> None:
        from backend.app.modules.procurement import procurement_event_dispatcher

        await supplier_tasks.upsert_supplier_agent_tasks(
            agent_tasks=self.agent_tasks,
            assignments=assignments,
            dispatcher=procurement_event_dispatcher,
        )
