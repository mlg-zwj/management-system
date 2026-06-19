"""本地供应商主数据、采购单发布和供应商异常服务。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings
from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementSupplier,
)
from backend.app.modules.procurement import procurement_event_dispatcher
from backend.app.modules.procurement.adapters.order_payloads import (
    order_supplier_payload,
    purchase_order_payload,
)
from backend.app.modules.procurement.adapters.order_payloads import (
    supplier_payload as _supplier_payload,
)
from backend.app.modules.procurement.core import (
    close_assignment as _close_assignment,
)
from backend.app.modules.procurement.handlers import (
    buyer_order_workflow,
    external_order_projection,
    local_order_publish,
    maintenance_workflow,
    order_queries,
    order_repository,
    supplier_order_workflow,
    supplier_timeout_workflow,
    supplier_registry,
    supplier_tasks,
)
from backend.app.platform.tasks.service import AgentTaskService

ACTIVE_SUPPLIER_ORDER_STATUSES = {
    "published",
    "accepted",
    "exception_reported",
    "quoted",
    "rejected",
    "timeout_pending_backend_decision",
    "submitted_to_erp",
    "expired",
}
PRICED_REPLY_TIMEOUT_MINUTES = 30
DEFAULT_QUOTE_TTL_HOURS = 24


@dataclass(slots=True)
class ProcurementOrderService:
    """管理本系统内的供应商主表与采购单发布记录。"""

    session_factory: Callable[[], AsyncSession]
    agent_tasks: AgentTaskService | None = None

    async def list_suppliers(self) -> list[ProcurementSupplier]:
        return await supplier_registry.list_suppliers(self.session_factory)

    async def create_supplier(self, payload: dict[str, Any]) -> ProcurementSupplier:
        return await supplier_registry.create_supplier(self.session_factory, payload)

    async def update_supplier(
        self,
        supplier_id: str | UUID,
        payload: dict[str, Any],
    ) -> ProcurementSupplier | None:
        return await supplier_registry.update_supplier(self.session_factory, supplier_id, payload)

    async def import_suppliers_from_file(self, file_path: str | Path) -> dict[str, Any]:
        return await supplier_registry.import_suppliers_from_file(self.session_factory, file_path)

    async def create_external_procurement_order(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Create or reuse an ERP-pushed procurement task by requestKey."""

        transaction = await external_order_projection.create_external_procurement_order(
            self.session_factory,
            payload,
            default_quote_ttl_hours=DEFAULT_QUOTE_TTL_HOURS,
            default_reply_timeout_minutes=PRICED_REPLY_TIMEOUT_MINUTES,
            dependencies=_external_order_projection_dependencies(),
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
            default_reply_timeout_minutes=PRICED_REPLY_TIMEOUT_MINUTES,
            dependencies=_external_order_projection_dependencies(),
        )
        await self._upsert_supplier_agent_tasks(transaction.supplier_task_payloads)
        return transaction.result

    async def publish_purchase_order_from_file(
        self,
        *,
        buyer_user_id: str | UUID,
        source_session_id: str | UUID,
        file_path: str | Path,
        source_file_id: str | None,
        source_filename: str | None,
        supplier_category: str | None = None,
        supplier_start: int | None = None,
        supplier_end: int | None = None,
    ) -> dict[str, Any]:
        transaction = await local_order_publish.publish_purchase_order_from_file(
            self.session_factory,
            buyer_user_id=buyer_user_id,
            source_session_id=source_session_id,
            file_path=file_path,
            source_file_id=source_file_id,
            source_filename=source_filename,
            supplier_category=supplier_category,
            supplier_start=supplier_start,
            supplier_end=supplier_end,
            default_quote_ttl_hours=DEFAULT_QUOTE_TTL_HOURS,
            default_reply_timeout_minutes=PRICED_REPLY_TIMEOUT_MINUTES,
        )
        return transaction.result

    async def list_supplier_orders(
        self,
        *,
        auth_user_id: str | UUID,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        return await order_queries.list_supplier_orders(
            self.session_factory,
            auth_user_id=auth_user_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def list_supplier_orders_for_supplier(
        self,
        *,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        return await order_queries.list_supplier_orders_for_supplier(
            self.session_factory,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            supplier_identity_conditions=_supplier_identity_conditions,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order(
        self,
        *,
        auth_user_id: str | UUID,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order(
            self.session_factory,
            auth_user_id=auth_user_id,
            order_supplier_id=order_supplier_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order_by_id(
        self,
        *,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order_by_id(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            order_supplier_payload=order_supplier_payload,
        )

    async def get_supplier_order_for_supplier(
        self,
        *,
        order_supplier_id: str | UUID,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        return await order_queries.get_supplier_order_for_supplier(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            active_statuses=ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None,
            supplier_identity_conditions=_supplier_identity_conditions,
            order_supplier_payload=order_supplier_payload,
        )

    async def list_purchase_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        return await buyer_order_workflow.list_purchase_orders(
            self.session_factory,
            erp_token=erp_token,
            settings=settings,
            assignments_for_order=_assignments_for_order,
            purchase_order_payload_fn=purchase_order_payload,
            order_supplier_payload_fn=order_supplier_payload,
        )

    async def submit_quotes_to_erp(
        self,
        purchase_order_id: str | UUID,
        *,
        erp_token: str | None = None,
        direct_award: bool = False,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        return await buyer_order_workflow.submit_purchase_order_quotes(
            self.session_factory,
            purchase_order_id,
            erp_token=erp_token,
            direct_award=direct_award,
            settings=settings,
            default_reply_timeout_minutes=PRICED_REPLY_TIMEOUT_MINUTES,
            award_external_procurement_order=self.award_external_procurement_order,
            assignments_for_order=_assignments_for_order,
            enriched_quote_results_fn=_enriched_quote_results,
            submit_quote_results_to_erp_fn=_submit_quote_results_to_erp,
            call_erp_procurement_action_fn=_call_erp_procurement_action,
            purchase_order_payload_fn=purchase_order_payload,
            order_supplier_payload_fn=order_supplier_payload,
        )

    async def run_maintenance_tick(
        self,
        settings: Settings | None = None,
        *,
        erp_token: str | None = None,
    ) -> dict[str, int]:
        return await maintenance_workflow.run_maintenance_tick(
            settings=settings,
            erp_token=erp_token,
            expire_due_quote_orders=self.expire_due_quote_orders,
            ensure_followup_tasks_for_accepted_orders=self.ensure_followup_tasks_for_accepted_orders,
            process_due_followup_tasks=self.process_due_followup_tasks,
            dispatch_pending_callbacks=self.dispatch_pending_callbacks,
        )

    async def expire_due_quote_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        return await maintenance_workflow.expire_due_quote_orders(
            self.session_factory,
            erp_token=erp_token,
            settings=settings,
            submit_purchase_order_quotes=self.submit_quotes_to_erp,
            assignments_for_order=_assignments_for_order,
            submit_quote_results_to_erp_fn=_submit_quote_results_to_erp,
            purchase_order_payload_fn=purchase_order_payload,
        )

    async def ensure_followup_tasks_for_accepted_orders(self) -> int:
        return await maintenance_workflow.ensure_followup_tasks_for_accepted_orders(
            self.session_factory
        )

    async def process_due_followup_tasks(self) -> int:
        return await maintenance_workflow.process_due_followup_tasks(self.session_factory)

    async def dispatch_pending_callbacks(self, settings: Settings) -> dict[str, int]:
        return await maintenance_workflow.dispatch_pending_callbacks(
            self.session_factory,
            settings,
        )

    async def record_supplier_reply(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        reply: dict[str, Any],
        queue_acceptance_callback: bool = True,
    ) -> dict[str, Any] | None:
        return await supplier_order_workflow.record_supplier_reply(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            reply=reply,
            queue_acceptance_callback=queue_acceptance_callback,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
            assignment_matches_supplier_identity=_assignment_matches_supplier_identity,
            order_supplier_payload_fn=order_supplier_payload,
            apply_quote_reply_to_order=supplier_order_workflow.apply_quote_reply_to_order,
            apply_acceptance_to_order_fn=_apply_acceptance_to_order,
            apply_rejection_to_order_fn=_apply_rejection_to_order,
        )

    async def _upsert_supplier_agent_tasks(self, assignments: list[dict[str, Any]]) -> None:
        await supplier_tasks.upsert_supplier_agent_tasks(
            agent_tasks=self.agent_tasks,
            assignments=assignments,
            dispatcher=procurement_event_dispatcher,
        )

    async def mark_priced_order_timeouts(
        self,
        *,
        timeout_minutes: int = PRICED_REPLY_TIMEOUT_MINUTES,
    ) -> list[dict[str, Any]]:
        return await supplier_timeout_workflow.mark_priced_order_timeouts(
            timeout_minutes=timeout_minutes
        )

    async def report_supplier_exception(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        return await supplier_order_workflow.report_supplier_exception(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            payload=payload,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
            assignment_matches_supplier_identity=_assignment_matches_supplier_identity,
            order_supplier_payload_fn=order_supplier_payload,
        )

    async def record_supplier_shipment(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        shipment: dict[str, Any],
    ) -> dict[str, Any] | None:
        return await supplier_order_workflow.record_supplier_shipment(
            self.session_factory,
            order_supplier_id=order_supplier_id,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
            shipment=shipment,
            upsert_supplier_agent_tasks=self._upsert_supplier_agent_tasks,
            assignment_matches_supplier_identity=_assignment_matches_supplier_identity,
            order_supplier_payload_fn=order_supplier_payload,
        )

_get_order_by_request_key = order_repository.get_order_by_request_key
_ensure_supplier_from_external = supplier_registry.ensure_supplier_from_external


def _external_order_projection_dependencies() -> external_order_projection.ExternalOrderProjectionDependencies:
    return external_order_projection.default_external_order_projection_dependencies(
        get_order_by_request_key=_get_order_by_request_key,
        assignments_for_order=_assignments_for_order,
        ensure_supplier_from_external=_ensure_supplier_from_external,
    )


_assignments_for_order = order_repository.assignments_for_order
_next_queued_supplier = order_repository.next_queued_supplier
_enriched_quote_results = buyer_order_workflow.enriched_quote_results
_call_erp_procurement_action = buyer_order_workflow.call_erp_procurement_action


async def _submit_quote_results_to_erp(session: AsyncSession, **kwargs: Any) -> bool:
    return await buyer_order_workflow.submit_quote_results_to_erp(
        session,
        assignments_for_order=_assignments_for_order,
        **kwargs,
    )


async def _apply_acceptance_to_order(session: AsyncSession, **kwargs: Any) -> None:
    await supplier_order_workflow.apply_acceptance_to_order(
        session,
        assignments_for_order=_assignments_for_order,
        **kwargs,
    )


async def _apply_rejection_to_order(
    session: AsyncSession,
    **kwargs: Any,
) -> ProcurementOrderSupplier | None:
    return await supplier_order_workflow.apply_rejection_to_order(
        session,
        assignments_for_order=_assignments_for_order,
        next_queued_supplier=_next_queued_supplier,
        **kwargs,
    )


def _supplier_identity_conditions(
    *,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> list[Any]:
    return supplier_registry.supplier_identity_conditions(
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
    )


async def _assignment_matches_supplier_identity(
    session: AsyncSession,
    assignment: ProcurementOrderSupplier,
    *,
    auth_user_id: str | UUID | None = None,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> bool:
    return await supplier_registry.assignment_matches_supplier_identity(
        session,
        assignment,
        auth_user_id=auth_user_id,
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
    )


def supplier_payload(row: ProcurementSupplier) -> dict[str, Any]:
    return _supplier_payload(row)
