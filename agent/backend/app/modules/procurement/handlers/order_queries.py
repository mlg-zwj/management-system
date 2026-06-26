"""采购订单只读投影查询。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings, get_settings
from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)
from backend.app.modules.procurement.handlers import order_snapshot_enrichment
from backend.app.modules.procurement.adapters import order_snapshot_db, order_visibility


OrderSupplierPayload = Callable[[ProcurementOrderSupplier, ProcurementPurchaseOrder | None], dict[str, Any]]
PurchaseOrderPayload = Callable[[ProcurementPurchaseOrder], dict[str, Any] | None]
AssignmentsForOrder = Callable[[AsyncSession, UUID], Awaitable[list[ProcurementOrderSupplier]]]
SupplierIdentityConditions = Callable[..., list[Any]]

async def list_supplier_orders(
    session_factory: Callable[[], AsyncSession],
    *,
    auth_user_id: str | UUID,
    active_statuses: set[str] | None,
    order_supplier_payload: OrderSupplierPayload,
) -> list[dict[str, Any]]:
    async with session_factory() as session:
        stmt = (
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .where(ProcurementOrderSupplier.supplier_auth_user_id == UUID(str(auth_user_id)))
            .order_by(ProcurementOrderSupplier.created_at.desc())
        )
        if active_statuses is not None:
            stmt = stmt.where(ProcurementOrderSupplier.status.in_(active_statuses))
        result = await session.execute(stmt)
        return [order_supplier_payload(assignment, order) for assignment, order in result.all()]


async def list_supplier_orders_for_supplier(
    session_factory: Callable[[], AsyncSession],
    *,
    supplier_external_id: int | None,
    supplier_code: str | None,
    active_statuses: set[str] | None,
    supplier_identity_conditions: SupplierIdentityConditions,
    order_supplier_payload: OrderSupplierPayload,
) -> list[dict[str, Any]]:
    conditions = supplier_identity_conditions(
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
    )
    if not conditions:
        return []
    async with session_factory() as session:
        stmt = (
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .join(
                ProcurementSupplier,
                ProcurementOrderSupplier.supplier_id == ProcurementSupplier.id,
            )
            .where(or_(*conditions))
            .order_by(ProcurementOrderSupplier.created_at.desc())
        )
        if active_statuses is not None:
            stmt = stmt.where(ProcurementOrderSupplier.status.in_(active_statuses))
        result = await session.execute(stmt)
        return [order_supplier_payload(assignment, order) for assignment, order in result.all()]


async def get_supplier_order(
    session_factory: Callable[[], AsyncSession],
    *,
    auth_user_id: str | UUID,
    order_supplier_id: str | UUID,
    active_statuses: set[str] | None,
    order_supplier_payload: OrderSupplierPayload,
) -> dict[str, Any] | None:
    async with session_factory() as session:
        stmt = (
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .where(
                ProcurementOrderSupplier.id == UUID(str(order_supplier_id)),
                ProcurementOrderSupplier.supplier_auth_user_id == UUID(str(auth_user_id)),
            )
        )
        if active_statuses is not None:
            stmt = stmt.where(ProcurementOrderSupplier.status.in_(active_statuses))
        result = await session.execute(stmt)
        row = result.one_or_none()
        if row is None:
            return None
        assignment, order = row
        return order_supplier_payload(assignment, order)


async def get_supplier_order_by_id(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    active_statuses: set[str] | None,
    order_supplier_payload: OrderSupplierPayload,
) -> dict[str, Any] | None:
    async with session_factory() as session:
        stmt = (
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .where(ProcurementOrderSupplier.id == UUID(str(order_supplier_id)))
        )
        if active_statuses is not None:
            stmt = stmt.where(ProcurementOrderSupplier.status.in_(active_statuses))
        result = await session.execute(stmt)
        row = result.one_or_none()
        if row is None:
            return None
        assignment, order = row
        return order_supplier_payload(assignment, order)


async def get_supplier_order_for_supplier(
    session_factory: Callable[[], AsyncSession],
    *,
    order_supplier_id: str | UUID,
    supplier_external_id: int | None,
    supplier_code: str | None,
    active_statuses: set[str] | None,
    supplier_identity_conditions: SupplierIdentityConditions,
    order_supplier_payload: OrderSupplierPayload,
) -> dict[str, Any] | None:
    conditions = supplier_identity_conditions(
        supplier_external_id=supplier_external_id,
        supplier_code=supplier_code,
    )
    if not conditions:
        return None
    async with session_factory() as session:
        stmt = (
            select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
            .join(
                ProcurementPurchaseOrder,
                ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
            )
            .join(
                ProcurementSupplier,
                ProcurementOrderSupplier.supplier_id == ProcurementSupplier.id,
            )
            .where(
                ProcurementOrderSupplier.id == UUID(str(order_supplier_id)),
                or_(*conditions),
            )
        )
        if active_statuses is not None:
            stmt = stmt.where(ProcurementOrderSupplier.status.in_(active_statuses))
        result = await session.execute(stmt)
        row = result.one_or_none()
        if row is None:
            return None
        assignment, order = row
        return order_supplier_payload(assignment, order)


async def list_purchase_orders(
    session_factory: Callable[[], AsyncSession],
    *,
    erp_token: str | None,
    settings: Settings | None,
    assignments_for_order: AssignmentsForOrder,
    purchase_order_payload: PurchaseOrderPayload,
    order_supplier_payload: OrderSupplierPayload,
) -> list[dict[str, Any]]:
    runtime_settings = settings or get_settings()
    authoritative_payloads = await order_snapshot_enrichment.list_erp_authoritative_purchase_orders(
        erp_token=erp_token,
        settings=runtime_settings,
    )
    if authoritative_payloads is not None:
        db_payloads = await order_snapshot_db.active_purchase_workbench_payloads(runtime_settings)
        return order_snapshot_db.merge_workbench_payloads(authoritative_payloads, db_payloads)

    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementPurchaseOrder).order_by(
                ProcurementPurchaseOrder.created_at.desc()
            )
        )
        orders = list(result.scalars().all())
        payloads = []
        for order in orders:
            if not order_visibility.local_purchase_order_is_visible(order):
                continue
            assignments = await assignments_for_order(session, order.id)
            order_payload = purchase_order_payload(order)
            if order_payload is not None:
                order_payload["assignments"] = [
                    order_supplier_payload(assignment, order) for assignment in assignments
                ]
            payloads.append(order_payload)
    visible_payloads = await order_visibility.filter_visible_local_payloads(
        [item for item in payloads if item is not None],
        runtime_settings,
    )
    await order_snapshot_enrichment.attach_erp_purchase_order_snapshots(
        visible_payloads,
        erp_token=erp_token,
        settings=runtime_settings,
        filter_authoritative=bool(erp_token),
    )
    db_payloads = await order_snapshot_db.active_purchase_workbench_payloads(runtime_settings)
    return order_snapshot_db.merge_workbench_payloads(visible_payloads, db_payloads)
