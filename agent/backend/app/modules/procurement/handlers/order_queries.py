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
        return dedupe_supplier_order_payloads(
            [order_supplier_payload(assignment, order) for assignment, order in result.all()]
        )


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
        return dedupe_supplier_order_payloads(
            [order_supplier_payload(assignment, order) for assignment, order in result.all()]
        )


def dedupe_supplier_order_payloads(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hide duplicate local projections for the same ERP dispatch in supplier queues."""

    selected: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in items:
        key = _supplier_order_dedupe_key(item)
        if key is None:
            selected[("row", _text(item.get("id")) or str(len(selected)), "")] = item
            continue
        current = selected.get(key)
        if current is None or _supplier_order_rank(item) > _supplier_order_rank(current):
            selected[key] = item
    return sorted(selected.values(), key=_supplier_order_sort_key, reverse=True)


def _supplier_order_dedupe_key(item: dict[str, Any]) -> tuple[str, str, str] | None:
    order = _dict(item.get("order"))
    payload = _dict(item.get("payload"))
    order_payload = _dict(order.get("payload"))
    supplier_key = _first_text(
        payload,
        item,
        "externalSupplierId",
        "external_supplier_id",
        "partnerId",
        "partner_id",
        "supplierCode",
        "supplier_code",
        "supplierName",
        "supplier_name",
    )
    if not supplier_key:
        return None
    dispatch_id = _first_text(
        payload,
        "dispatchId",
        "dispatch_id",
        "erpDispatchId",
        "erp_dispatch_id",
        "purchaseOrderSupplierId",
        "purchase_order_supplier_id",
    )
    if dispatch_id:
        return ("dispatch", supplier_key, dispatch_id)
    order_key = _first_text(
        order,
        order_payload,
        payload,
        "externalOrderId",
        "external_order_id",
        "groupId",
        "group_id",
        "orderNo",
        "order_no",
        "groupNo",
        "group_no",
    )
    if not order_key:
        return None
    return ("order", supplier_key, order_key)


def _supplier_order_rank(item: dict[str, Any]) -> tuple[int, str]:
    status_rank = {
        "accepted": 80,
        "quoted": 70,
        "submitted_to_erp": 65,
        "quote_submitted_to_erp": 65,
        "published": 50,
        "quote_pending": 50,
        "quote_collecting": 50,
        "rejected": 30,
        "expired": 20,
        "closed": 10,
    }
    status = str(item.get("status") or "").lower()
    return (status_rank.get(status, 0), _supplier_order_sort_time(item))


def _supplier_order_sort_key(item: dict[str, Any]) -> str:
    return _supplier_order_sort_time(item)


def _supplier_order_sort_time(item: dict[str, Any]) -> str:
    order = _dict(item.get("order"))
    return max(
        _text(item.get("repliedAt")) or "",
        _text(item.get("submittedAt")) or "",
        _text(item.get("createdAt")) or "",
        _text(order.get("createdAt")) or "",
    )


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None


def _first_text(*sources_and_keys: Any) -> str | None:
    sources: list[dict[str, Any]] = []
    keys: list[str] = []
    for item in sources_and_keys:
        if isinstance(item, dict):
            sources.append(item)
        elif isinstance(item, str):
            keys.append(item)
    for source in sources:
        for key in keys:
            value = _text(source.get(key))
            if value:
                return value
    return None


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
