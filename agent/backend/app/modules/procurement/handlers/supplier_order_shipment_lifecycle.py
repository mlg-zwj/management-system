"""供应商订单发货登记事务。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementPurchaseOrder
from backend.app.modules.procurement.adapters import supplier_shipment_payloads

UTC = timezone.utc

AssignmentIdentityMatcher = Callable[..., Awaitable[bool]]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]


@dataclass(slots=True)
class SupplierShipmentTransactionResult:
    result: dict[str, Any] | None
    supplier_task_payloads: list[dict[str, Any]]


async def record_supplier_shipment_transaction(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    auth_user_id: str | UUID | None,
    supplier_external_id: int | None,
    supplier_code: str | None,
    shipment: dict[str, Any],
    assignment_matches_supplier_identity: AssignmentIdentityMatcher,
    order_supplier_payload: OrderSupplierPayload,
) -> SupplierShipmentTransactionResult:
    async with session_factory() as session:
        assignment = await session.get(
            ProcurementOrderSupplier,
            UUID(str(order_supplier_id)),
        )
        if assignment is None:
            return SupplierShipmentTransactionResult(result=None, supplier_task_payloads=[])
        if not await assignment_matches_supplier_identity(
            session,
            assignment,
            auth_user_id=auth_user_id,
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
        ):
            return SupplierShipmentTransactionResult(result=None, supplier_task_payloads=[])
        order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
        if order is None:
            return SupplierShipmentTransactionResult(result=None, supplier_task_payloads=[])
        if assignment.status not in {"accepted", "exception_reported"}:
            raise ValueError("只有已接单订单可以登记发货。")

        now = datetime.now(UTC)
        shipment_payload = supplier_shipment_payloads.supplier_shipment_record_payload(
            shipment,
            now=now,
        )
        assignment.status = "delivery_created"
        assignment.payload = supplier_shipment_payloads.supplier_assignment_shipment_payload(
            assignment.payload,
            shipment=shipment_payload,
        )
        order.payload = supplier_shipment_payloads.supplier_order_shipment_payload(
            order.payload,
            shipment=shipment_payload,
            now=now,
        )
        await session.commit()
        await session.refresh(assignment)
        await session.refresh(order)
        result = order_supplier_payload(assignment, order)
        return SupplierShipmentTransactionResult(
            result=result,
            supplier_task_payloads=[result],
        )
