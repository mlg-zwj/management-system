"""ERP 定标后的外部采购单投影事务。"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters import (
    erp_award_identity_payloads,
    external_order_assignment_payloads,
    external_order_inputs,
    external_order_order_payloads,
    external_order_trace_payloads,
)
from backend.app.modules.procurement.core import award_assignment_state_plan, award_order_state_plan
from backend.app.modules.procurement.handlers.external_order_projection_common import (
    AwardExternalProcurementOrderResult,
    ExternalOrderProjectionDependencies,
    default_external_order_projection_dependencies,
)

UTC = timezone.utc


async def award_external_procurement_order(
    session_factory: Callable[[], AsyncSession],
    order_id: str | UUID,
    payload: dict[str, Any],
    *,
    default_reply_timeout_minutes: int,
    dependencies: ExternalOrderProjectionDependencies | None = None,
) -> AwardExternalProcurementOrderResult:
    deps = dependencies or default_external_order_projection_dependencies()
    normalized = external_order_inputs.normalize_award_external_order_input(
        payload,
        default_reply_timeout_minutes=default_reply_timeout_minutes,
        purchase_stage_selected_suppliers=deps.purchase_stage_selected_suppliers,
    )

    now = datetime.now(UTC)
    async with session_factory() as session:
        order = await session.get(ProcurementPurchaseOrder, UUID(str(order_id)))
        if order is None:
            return AwardExternalProcurementOrderResult(
                result=None,
                supplier_task_payloads=[],
            )
        details = external_order_inputs.award_order_details(
            payload,
            current_payload=order.payload,
        )
        suppliers = []
        for index, supplier_payload_item in enumerate(normalized.suppliers, start=1):
            suppliers.append(
                await deps.ensure_supplier_from_external(
                    session,
                    supplier_payload_item,
                    fallback_index=index,
                )
            )
        candidate_suppliers = deps.external_candidate_suppliers_payload(
            suppliers=suppliers,
            raw_suppliers=normalized.suppliers,
        )

        assignments = await deps.assignments_for_order(session, order.id)
        assignments_by_supplier_id = {item.supplier_id: item for item in assignments}
        selected_ids = {supplier.id for supplier in suppliers}
        erp_award_identity = erp_award_identity_payloads.erp_award_identity_payload(payload)
        changed_assignments: list[ProcurementOrderSupplier] = []
        changed_assignment_ids: set[UUID] = set()
        for assignment in assignments:
            if assignment.supplier_id not in selected_ids:
                deps.close_assignment(assignment, now=now, reason="not_awarded_by_erp")
                changed_assignments.append(assignment)
                changed_assignment_ids.add(assignment.id)

        awarded_assignments: list[ProcurementOrderSupplier] = []
        for index, supplier in enumerate(suppliers, start=1):
            assignment = assignments_by_supplier_id.get(supplier.id)
            state_plan = award_assignment_state_plan(priority_index=index, now=now)
            assignment_payload = (
                external_order_assignment_payloads.external_award_assignment_payload(
                    order=order,
                    supplier=supplier,
                    raw_supplier=(
                        normalized.suppliers[index - 1]
                        if index - 1 < len(normalized.suppliers)
                        else {}
                    ),
                    details=details,
                    candidate_suppliers=candidate_suppliers,
                    deadline_at=state_plan.deadline_at,
                    priority_index=index,
                    delivery_date=deps.delivery_text_from_mapping(payload),
                    award_payload=payload,
                    erp_award_identity=erp_award_identity,
                    assignment_payload_builder=deps.external_assignment_payload,
                )
            )
            if assignment is None:
                assignment = ProcurementOrderSupplier(
                    purchase_order_id=order.id,
                    supplier_id=supplier.id,
                    supplier_auth_user_id=supplier.auth_user_id,
                    supplier_code=supplier.supplier_code,
                    supplier_name=supplier.supplier_name,
                )
                session.add(assignment)
            assignment.priority_index = index
            assignment.status = state_plan.status
            assignment.payload = assignment_payload
            assignment.reply = None
            assignment.published_at = state_plan.published_at
            assignment.deadline_at = state_plan.deadline_at
            assignment.submitted_at = None
            assignment.replied_at = None
            assignment.closed_at = state_plan.closed_at
            assignment.closed_reason = state_plan.closed_reason
            awarded_assignments.append(assignment)
            if assignment.id not in changed_assignment_ids:
                changed_assignments.append(assignment)
                changed_assignment_ids.add(assignment.id)

        order_state_plan = award_order_state_plan()
        order.business_stage = order_state_plan.business_stage
        order.status = order_state_plan.status
        order.external_order_id = external_order_order_payloads.external_award_order_id(
            award_payload=payload,
            erp_award_identity=erp_award_identity,
            fallback=order.external_order_id,
        )
        order.quote_expires_at = order_state_plan.quote_expires_at
        order.payload = external_order_order_payloads.external_award_order_payload(
            current_payload=order.payload,
            award_payload=payload,
            erp_award_identity=erp_award_identity,
            details=details,
            candidate_suppliers=candidate_suppliers,
            timeout_minutes=normalized.timeout_minutes,
            now=now,
        )
        session.add(
            external_order_trace_payloads.external_award_trace_event(order, occurred_at=now)
        )
        await session.commit()
        await session.refresh(order)
        for assignment in changed_assignments:
            await session.refresh(assignment)
        result = {
            "order": deps.purchase_order_payload(order),
            "assignments": [
                deps.order_supplier_payload(item, order) for item in awarded_assignments
            ],
        }
        supplier_task_payloads = [
            deps.order_supplier_payload(item, order) for item in changed_assignments
        ]
    return AwardExternalProcurementOrderResult(
        result=result,
        supplier_task_payloads=supplier_task_payloads,
    )
