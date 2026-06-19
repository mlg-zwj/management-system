"""供应商订单异常上报事务。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import get_settings
from backend.app.db.models import (
    ExternalCallbackOutbox,
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
)
from backend.app.modules.procurement.adapters.supplier_exception_payloads import (
    order_exception_payload,
    supplier_exception_callback_payload,
    supplier_exception_payload,
)
from backend.app.modules.procurement.handlers import erp_callback_outbox

UTC = timezone.utc

AssignmentIdentityMatcher = Callable[..., Awaitable[bool]]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]
QueueCallback = Callable[..., Awaitable[ExternalCallbackOutbox]]


@dataclass(slots=True)
class SupplierExceptionTransactionResult:
    result: dict[str, Any] | None
    supplier_task_payloads: list[dict[str, Any]]


async def record_supplier_exception_transaction(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    payload: dict[str, Any],
    assignment_matches_supplier_identity: AssignmentIdentityMatcher,
    order_supplier_payload: OrderSupplierPayload,
    queue_callback: QueueCallback | None = None,
) -> SupplierExceptionTransactionResult:
    async with session_factory() as session:
        assignment = await session.get(
            ProcurementOrderSupplier,
            UUID(str(order_supplier_id)),
        )
        if assignment is None:
            return SupplierExceptionTransactionResult(result=None, supplier_task_payloads=[])
        if not await assignment_matches_supplier_identity(
            session,
            assignment,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
        ):
            return SupplierExceptionTransactionResult(result=None, supplier_task_payloads=[])
        order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
        now = datetime.now(UTC)
        exception_payload = supplier_exception_payload(
            payload,
            assignment=assignment,
            order=order,
            now=now,
        )
        exception = ProcurementOrderException(
            order_supplier_id=assignment.id,
            supplier_auth_user_id=UUID(str(auth_user_id)) if auth_user_id else None,
            exception_type=str(exception_payload.get("exceptionType") or "delay"),
            part_name=_str_or_none(exception_payload.get("partName")),
            reason=str(exception_payload.get("reason") or "supplier_exception").strip(),
            requested_delivery_date=_str_or_none(
                exception_payload.get("requestedDeliveryDate")
            ),
            extra_days=_str_or_none(exception_payload.get("extraDays")),
            payload=exception_payload,
        )
        assignment.status = "exception_reported"
        session.add(exception)
        await session.flush()
        exception_payload["exceptionId"] = str(exception.id)
        exception.payload = dict(exception_payload)
        assignment_payload = _dict(assignment.payload)
        exceptions = _list_dicts(assignment_payload.get("exceptions"))
        exceptions.insert(0, dict(exception_payload))
        assignment.payload = {
            **assignment_payload,
            "latestException": dict(exception_payload),
            "exceptions": exceptions[:50],
        }
        if order is not None:
            settings = get_settings()
            callback = queue_callback or erp_callback_outbox.queue_callback
            await callback(
                session,
                event_type="supplier_followup_exception",
                aggregate_type="procurement_order_supplier",
                aggregate_id=str(assignment.id),
                callback_path=settings.procurement_callback_exception_path,
                payload=supplier_exception_callback_payload(
                    event_type="supplier_followup_exception",
                    assignment=assignment,
                    order=order,
                    exception=exception,
                    exception_payload=exception_payload,
                    occurred_at=now.isoformat(),
                ),
                now=now,
            )
        await session.commit()
        await session.refresh(exception)
        await session.refresh(assignment)
        supplier_task_payloads: list[dict[str, Any]] = []
        if order is not None:
            await session.refresh(order)
            supplier_task_payloads.append(order_supplier_payload(assignment, order))
        return SupplierExceptionTransactionResult(
            result=order_exception_payload(exception),
            supplier_task_payloads=supplier_task_payloads,
        )


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)
