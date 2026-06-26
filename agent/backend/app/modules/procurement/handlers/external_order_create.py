"""ERP 外部采购单创建投影事务。"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters import (
    external_order_inputs,
    external_order_order_payloads,
)
from backend.app.modules.procurement.core import close_assignment as close_supplier_assignment
from backend.app.modules.procurement.core import (
    create_assignment_state_plan,
    create_order_state_plan,
    superseded_quote_order_state_plan,
)
from backend.app.modules.procurement.handlers.external_order_projection_common import (
    AssignmentsForOrder,
    ExternalOrderProjectionDependencies,
    ExternalProcurementOrderResult,
    default_external_order_projection_dependencies,
)

UTC = timezone.utc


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
        if existing is None and normalized.stage == "quote":
            existing = await _find_existing_quote_order_by_erp_source(
                session,
                normalized=normalized,
            )
        if existing is not None:
            if normalized.stage == "purchase":
                await _close_related_decision_quote_orders(
                    session,
                    payload=payload,
                    purchase_order=existing,
                    now=now,
                )
            assignments = await deps.assignments_for_order(session, existing.id)
            updated_assignment_identity = _sync_existing_assignment_erp_dispatches(
                assignments,
                normalized.suppliers,
            )
            if normalized.stage == "purchase" or updated_assignment_identity:
                await session.commit()
                await session.refresh(existing)
                for assignment in assignments:
                    await session.refresh(assignment)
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

        order_payload = external_order_order_payloads.external_create_order_payload(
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


async def _find_existing_quote_order_by_erp_source(
    session: AsyncSession,
    *,
    normalized: external_order_inputs.CreateExternalOrderInput,
) -> ProcurementPurchaseOrder | None:
    conditions = []
    if normalized.external_order_id:
        conditions.append(
            ProcurementPurchaseOrder.external_order_id == normalized.external_order_id
        )
    order_nos = {
        value
        for value in (normalized.order_no, normalized.external_order_no)
        if value
    }
    if order_nos:
        conditions.append(ProcurementPurchaseOrder.order_no.in_(sorted(order_nos)))
    if not conditions:
        return None
    result = await session.execute(
        select(ProcurementPurchaseOrder)
        .where(
            ProcurementPurchaseOrder.business_stage == "quote",
            ProcurementPurchaseOrder.status.notin_(("closed", "cancelled")),
            or_(*conditions),
        )
        .order_by(ProcurementPurchaseOrder.created_at.desc())
    )
    rows = result.scalars().all()
    return rows[0] if rows else None


def _sync_existing_assignment_erp_dispatches(
    assignments: list[ProcurementOrderSupplier],
    raw_suppliers: list[dict[str, Any]],
) -> bool:
    updated = False
    for assignment in assignments:
        raw_supplier = _matching_raw_supplier(assignment, raw_suppliers)
        if raw_supplier is None:
            continue
        dispatch_id = _int_or_none(
            raw_supplier.get("dispatchId")
            or raw_supplier.get("dispatch_id")
            or raw_supplier.get("erpDispatchId")
            or raw_supplier.get("erp_dispatch_id")
        )
        if dispatch_id is None:
            continue
        payload = dict(assignment.payload or {})
        if payload.get("dispatchId") == dispatch_id and payload.get("erpDispatchId") == dispatch_id:
            continue
        assignment.payload = {
            **payload,
            "dispatchId": dispatch_id,
            "erpDispatchId": dispatch_id,
        }
        updated = True
    return updated


def _matching_raw_supplier(
    assignment: ProcurementOrderSupplier,
    raw_suppliers: list[dict[str, Any]],
) -> dict[str, Any] | None:
    assignment_external_id = _int_or_none(_payload_supplier_value(assignment.payload, "externalSupplierId", "partnerId"))
    assignment_code = str(assignment.supplier_code or "").strip()
    for raw in raw_suppliers:
        raw_external_id = _int_or_none(
            raw.get("externalSupplierId")
            or raw.get("external_supplier_id")
            or raw.get("partnerId")
            or raw.get("partner_id")
            or raw.get("supplierId")
            or raw.get("supplier_id")
        )
        if assignment_external_id is not None and raw_external_id == assignment_external_id:
            return raw
        raw_code = str(raw.get("supplierCode") or raw.get("supplier_code") or "").strip()
        if assignment_code and raw_code and assignment_code == raw_code:
            return raw
    return None


def _payload_supplier_value(payload: Any, *keys: str) -> Any:
    source = payload if isinstance(payload, dict) else {}
    supplier = source.get("supplier") if isinstance(source.get("supplier"), dict) else {}
    for key in keys:
        if key in source:
            return source.get(key)
        if key in supplier:
            return supplier.get(key)
    return None


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


async def _close_related_decision_quote_orders(
    session: AsyncSession,
    *,
    payload: dict[str, Any],
    purchase_order: ProcurementPurchaseOrder,
    now: datetime,
    assignments_for_order: AssignmentsForOrder | None = None,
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
    assignment_loader = assignments_for_order or _assignments_for_order
    for stale_order in stale_orders:
        state_plan = superseded_quote_order_state_plan(now=now)
        stale_order.status = state_plan.status
        stale_order.closed_at = state_plan.closed_at
        stale_order.closed_reason = state_plan.closed_reason
        stale_order.quote_expires_at = state_plan.quote_expires_at
        stale_order.payload = external_order_order_payloads.superseded_quote_order_payload(
            current_payload=stale_order.payload,
            purchase_order=purchase_order,
            now=now,
        )
        for assignment in await assignment_loader(session, stale_order.id):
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
