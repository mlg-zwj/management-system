"""ERP 采购单推送与定标后的 Agent 本地投影事务。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)
from backend.app.modules.procurement.adapters import erp_buyer_actions
from backend.app.modules.procurement.adapters import external_order_inputs
from backend.app.modules.procurement.adapters import external_order_payloads
from backend.app.modules.procurement.adapters.followup_payloads import (
    delivery_text_from_mapping as default_delivery_text_from_mapping,
)
from backend.app.modules.procurement.adapters.order_payloads import (
    order_supplier_payload as default_order_supplier_payload,
    purchase_order_payload as default_purchase_order_payload,
)
from backend.app.modules.procurement.core import award_assignment_state_plan
from backend.app.modules.procurement.core import award_order_state_plan
from backend.app.modules.procurement.core import close_assignment as close_supplier_assignment
from backend.app.modules.procurement.core import create_assignment_state_plan
from backend.app.modules.procurement.core import create_order_state_plan
from backend.app.modules.procurement.core import external_payload_has_price as default_external_payload_has_price
from backend.app.modules.procurement.core import superseded_quote_order_state_plan
from backend.app.modules.procurement.handlers import order_repository, supplier_registry

UTC = timezone.utc
AssignmentsForOrder = Callable[
    [AsyncSession, UUID],
    Awaitable[list[ProcurementOrderSupplier]],
]
GetOrderByRequestKey = Callable[
    [AsyncSession, str],
    Awaitable[ProcurementPurchaseOrder | None],
]
EnsureSupplierFromExternal = Callable[..., Awaitable[ProcurementSupplier]]
ExternalCandidateSuppliersPayload = Callable[..., list[dict[str, Any]]]
ExternalAssignmentPayload = Callable[..., dict[str, Any]]
PurchaseStageSelectedSuppliers = Callable[
    [dict[str, Any], list[dict[str, Any]]],
    list[dict[str, Any]],
]
PurchaseOrderPayload = Callable[[ProcurementPurchaseOrder | None], dict[str, Any] | None]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]
DeliveryTextFromMapping = Callable[[dict[str, Any]], str | None]
CloseAssignment = Callable[..., None]
ExternalPayloadHasPrice = Callable[[dict[str, Any]], bool]


@dataclass(slots=True)
class ExternalProcurementOrderResult:
    result: dict[str, Any]
    supplier_task_payloads: list[dict[str, Any]]


@dataclass(slots=True)
class AwardExternalProcurementOrderResult:
    result: dict[str, Any] | None
    supplier_task_payloads: list[dict[str, Any]]


@dataclass(slots=True)
class ExternalOrderProjectionDependencies:
    get_order_by_request_key: GetOrderByRequestKey
    assignments_for_order: AssignmentsForOrder
    ensure_supplier_from_external: EnsureSupplierFromExternal
    external_candidate_suppliers_payload: ExternalCandidateSuppliersPayload
    external_assignment_payload: ExternalAssignmentPayload
    purchase_stage_selected_suppliers: PurchaseStageSelectedSuppliers
    purchase_order_payload: PurchaseOrderPayload
    order_supplier_payload: OrderSupplierPayload
    delivery_text_from_mapping: DeliveryTextFromMapping
    external_payload_has_price: ExternalPayloadHasPrice
    close_assignment: CloseAssignment


def default_external_order_projection_dependencies(
    *,
    get_order_by_request_key: GetOrderByRequestKey = order_repository.get_order_by_request_key,
    assignments_for_order: AssignmentsForOrder = order_repository.assignments_for_order,
    ensure_supplier_from_external: EnsureSupplierFromExternal = supplier_registry.ensure_supplier_from_external,
) -> ExternalOrderProjectionDependencies:
    return ExternalOrderProjectionDependencies(
        get_order_by_request_key=get_order_by_request_key,
        assignments_for_order=assignments_for_order,
        ensure_supplier_from_external=ensure_supplier_from_external,
        external_candidate_suppliers_payload=external_order_payloads.external_candidate_suppliers_payload,
        external_assignment_payload=external_order_payloads.external_assignment_payload,
        purchase_stage_selected_suppliers=external_order_payloads.purchase_stage_selected_suppliers,
        purchase_order_payload=default_purchase_order_payload,
        order_supplier_payload=default_order_supplier_payload,
        delivery_text_from_mapping=default_delivery_text_from_mapping,
        external_payload_has_price=default_external_payload_has_price,
        close_assignment=close_supplier_assignment,
    )


async def create_external_procurement_order(
    session_factory: Callable[[], AsyncSession],
    payload: dict[str, Any],
    *,
    default_quote_ttl_hours: int,
    default_reply_timeout_minutes: int,
    dependencies: ExternalOrderProjectionDependencies | None = None,
) -> ExternalProcurementOrderResult:
    deps = dependencies or default_external_order_projection_dependencies()
    now = datetime.now(UTC)
    normalized = external_order_inputs.normalize_create_external_order_input(
        payload,
        now=now,
        default_quote_ttl_hours=default_quote_ttl_hours,
        default_reply_timeout_minutes=default_reply_timeout_minutes,
        external_payload_has_price=deps.external_payload_has_price,
        purchase_stage_selected_suppliers=deps.purchase_stage_selected_suppliers,
    )

    async with session_factory() as session:
        existing = await deps.get_order_by_request_key(session, normalized.request_key)
        if existing is not None:
            if normalized.stage == "purchase":
                await _close_related_decision_quote_orders(
                    session,
                    payload=payload,
                    purchase_order=existing,
                    now=now,
                )
                await session.commit()
                await session.refresh(existing)
            assignments = await deps.assignments_for_order(session, existing.id)
            return ExternalProcurementOrderResult(
                result={
                    "created": False,
                    "order": deps.purchase_order_payload(existing),
                    "assignments": [
                        deps.order_supplier_payload(item, existing) for item in assignments
                    ],
                },
                supplier_task_payloads=[],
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

        order_payload = external_order_payloads.external_create_order_payload(
            raw_payload=payload,
            normalized=normalized,
            candidate_suppliers=candidate_suppliers,
        )
        order_state_plan = create_order_state_plan(
            stage=normalized.stage,
            quote_expires_at=normalized.quote_expires_at,
        )
        order = ProcurementPurchaseOrder(
            buyer_user_id=normalized.buyer_user_id,
            request_key=normalized.request_key,
            external_order_id=normalized.external_order_id,
            order_no=normalized.order_no,
            request_no=normalized.request_no,
            order_type=normalized.order_type,
            price_status=normalized.price_status,
            business_stage=order_state_plan.business_stage,
            status=order_state_plan.status,
            payload=order_payload,
            published_at=now,
            quote_expires_at=order_state_plan.quote_expires_at,
        )
        session.add(order)
        await session.flush()

        assignments: list[ProcurementOrderSupplier] = []
        for index, supplier in enumerate(suppliers, start=1):
            state_plan = create_assignment_state_plan(
                stage=normalized.stage,
                priority_index=index,
                quote_expires_at=normalized.quote_expires_at,
                now=now,
            )
            assignment = ProcurementOrderSupplier(
                purchase_order_id=order.id,
                supplier_id=supplier.id,
                supplier_auth_user_id=supplier.auth_user_id,
                supplier_code=supplier.supplier_code,
                supplier_name=supplier.supplier_name,
                priority_index=index,
                status=state_plan.status,
                payload=deps.external_assignment_payload(
                    order=order,
                    supplier=supplier,
                    raw_supplier=(
                        normalized.suppliers[index - 1]
                        if index - 1 < len(normalized.suppliers)
                        else {}
                    ),
                    details=normalized.details,
                    candidate_suppliers=candidate_suppliers,
                    requires_price=normalized.requires_price,
                    deadline_at=state_plan.deadline_at,
                    priority_index=index,
                    delivery_date=deps.delivery_text_from_mapping(payload),
                ),
                published_at=state_plan.published_at,
                deadline_at=state_plan.deadline_at,
                closed_at=state_plan.closed_at,
                closed_reason=state_plan.closed_reason,
            )
            session.add(assignment)
            assignments.append(assignment)
        if normalized.stage == "purchase":
            await _close_related_decision_quote_orders(
                session,
                payload=payload,
                purchase_order=order,
                now=now,
            )
        await session.commit()
        await session.refresh(order)
        for assignment in assignments:
            await session.refresh(assignment)

    result = {
        "created": True,
        "order": deps.purchase_order_payload(order),
        "assignments": [deps.order_supplier_payload(item, order) for item in assignments],
    }
    return ExternalProcurementOrderResult(
        result=result,
        supplier_task_payloads=list(result["assignments"]),
    )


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
        erp_award_identity = erp_buyer_actions.erp_award_identity_payload(payload)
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
            assignment_payload = external_order_payloads.external_award_assignment_payload(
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
        order.external_order_id = external_order_payloads.external_award_order_id(
            award_payload=payload,
            erp_award_identity=erp_award_identity,
            fallback=order.external_order_id,
        )
        order.quote_expires_at = order_state_plan.quote_expires_at
        order.payload = external_order_payloads.external_award_order_payload(
            current_payload=order.payload,
            award_payload=payload,
            erp_award_identity=erp_award_identity,
            details=details,
            candidate_suppliers=candidate_suppliers,
            timeout_minutes=normalized.timeout_minutes,
            now=now,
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


async def _close_related_decision_quote_orders(
    session: AsyncSession,
    *,
    payload: dict[str, Any],
    purchase_order: ProcurementPurchaseOrder,
    now: datetime,
) -> None:
    related_quote = external_order_inputs.related_decision_quote_input(payload)

    conditions = []
    if related_quote.request_keys:
        conditions.append(
            ProcurementPurchaseOrder.request_key.in_(sorted(related_quote.request_keys))
        )
    if related_quote.group_id:
        conditions.append(ProcurementPurchaseOrder.external_order_id == related_quote.group_id)
    if related_quote.group_no:
        conditions.append(ProcurementPurchaseOrder.order_no == related_quote.group_no)
    if not conditions:
        return

    result = await session.execute(
        select(ProcurementPurchaseOrder).where(
            ProcurementPurchaseOrder.id != purchase_order.id,
            ProcurementPurchaseOrder.business_stage == "quote",
            ProcurementPurchaseOrder.status != "closed",
            or_(*conditions),
        )
    )
    stale_orders = list(result.scalars().all())
    for stale_order in stale_orders:
        state_plan = superseded_quote_order_state_plan(now=now)
        stale_order.status = state_plan.status
        stale_order.closed_at = state_plan.closed_at
        stale_order.closed_reason = state_plan.closed_reason
        stale_order.quote_expires_at = state_plan.quote_expires_at
        stale_order.payload = external_order_payloads.superseded_quote_order_payload(
            current_payload=stale_order.payload,
            purchase_order=purchase_order,
            now=now,
        )
        for assignment in await _assignments_for_order(session, stale_order.id):
            close_supplier_assignment(
                assignment,
                now=now,
                reason="superseded_by_purchase_order",
            )


async def _assignments_for_order(
    session: AsyncSession,
    order_id: UUID,
) -> list[ProcurementOrderSupplier]:
    result = await session.execute(
        select(ProcurementOrderSupplier).where(
            ProcurementOrderSupplier.purchase_order_id == order_id
        )
    )
    return list(result.scalars().all())
