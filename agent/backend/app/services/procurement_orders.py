"""本地供应商主数据、采购单发布和供应商异常服务。"""

from __future__ import annotations

import asyncio
import csv
import hashlib
import json
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID
from xml.etree import ElementTree as ET

import asyncpg
import httpx
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config.settings import Settings, get_settings
from backend.app.db.models import (
    ExternalCallbackOutbox,
    ProcurementFollowupTask,
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)
from backend.app.modules.procurement import procurement_event_dispatcher
from backend.app.modules.procurement.core import (
    ProcurementEventContext,
    procurement_order_published_event,
    supplier_exception_reported_event,
    supplier_order_accepted_event,
    supplier_order_rejected_event,
    supplier_order_shipment_recorded_event,
    supplier_quote_submitted_event,
    supplier_reply_timed_out_event,
)
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

UTC = timezone.utc
XLSX_NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RELS_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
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
NIL_UUID = UUID("00000000-0000-0000-0000-000000000000")


@dataclass(frozen=True, slots=True)
class ParsedPurchaseOrder:
    order_no: str
    request_no: str | None
    order_type: str | None
    price_status: str | None
    has_price: bool
    total_price: float | None
    details: list[dict[str, Any]]
    title: str


@dataclass(slots=True)
class ProcurementOrderService:
    """管理本系统内的供应商主表与采购单发布记录。"""

    session_factory: Callable[[], AsyncSession]
    agent_tasks: AgentTaskService | None = None

    async def list_suppliers(self) -> list[ProcurementSupplier]:
        async with self.session_factory() as session:
            result = await session.execute(
                select(ProcurementSupplier).order_by(
                    ProcurementSupplier.supplier_rank.is_(None),
                    ProcurementSupplier.supplier_rank,
                    ProcurementSupplier.supplier_code,
                )
            )
            return list(result.scalars().all())

    async def create_supplier(self, payload: dict[str, Any]) -> ProcurementSupplier:
        supplier = ProcurementSupplier(**_supplier_fields(payload))
        async with self.session_factory() as session:
            session.add(supplier)
            await session.commit()
            await session.refresh(supplier)
            return supplier

    async def update_supplier(
        self,
        supplier_id: str | UUID,
        payload: dict[str, Any],
    ) -> ProcurementSupplier | None:
        fields = _supplier_fields(payload, partial=True)
        async with self.session_factory() as session:
            supplier = await session.get(ProcurementSupplier, UUID(str(supplier_id)))
            if supplier is None:
                return None
            for key, value in fields.items():
                setattr(supplier, key, value)
            if "auth_user_id" in fields:
                await _sync_supplier_assignment_auth(session, supplier)
            await session.commit()
            await session.refresh(supplier)
            return supplier

    async def import_suppliers_from_file(self, file_path: str | Path) -> dict[str, Any]:
        rows = parse_supplier_rows(Path(file_path))
        created = 0
        updated = 0
        async with self.session_factory() as session:
            for row in rows:
                code = str(row.get("supplier_code") or "").strip()
                if not code:
                    continue
                result = await session.execute(
                    select(ProcurementSupplier).where(
                        ProcurementSupplier.supplier_code == code
                    )
                )
                supplier = result.scalar_one_or_none()
                if supplier is None:
                    session.add(ProcurementSupplier(**row))
                    created += 1
                    continue
                for key, value in row.items():
                    if key == "auth_user_id" and value is None:
                        continue
                    setattr(supplier, key, value)
                updated += 1
            await session.commit()
        return {"created": created, "updated": updated, "total": created + updated}

    async def create_external_procurement_order(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Create or reuse an ERP-pushed procurement task by requestKey."""

        request_key = str(payload.get("requestKey") or "").strip()
        if not request_key:
            raise ValueError("requestKey 不能为空。")
        suppliers_payload = _list_dicts(payload.get("suppliers"))
        if not suppliers_payload:
            raise ValueError("供应商列表不能为空。")

        now = datetime.now(UTC)
        order_type = str(
            payload.get("orderType")
            or payload.get("businessType")
            or ("purchase" if _external_payload_has_price(payload) else "quote")
        )
        stage = "purchase" if order_type.lower() in {"purchase", "order", "acceptance"} else "quote"
        requires_price = stage == "quote"
        quote_ttl_hours = _positive_int(payload.get("quoteTtlHours"), DEFAULT_QUOTE_TTL_HOURS)
        timeout_minutes = _positive_int(
            payload.get("replyTimeoutMinutes"),
            PRICED_REPLY_TIMEOUT_MINUTES,
        )
        quote_expires_at = now + timedelta(hours=quote_ttl_hours) if stage == "quote" else None
        order_no = str(
            payload.get("orderNo")
            or payload.get("externalOrderNo")
            or payload.get("requestNo")
            or request_key
        )
        details = _list_dicts(payload.get("details"))
        selected_suppliers = sorted(
            suppliers_payload,
            key=lambda item: _positive_int(
                item.get("priorityIndex") or item.get("rank") or item.get("supplierRank"),
                suppliers_payload.index(item) + 1,
            ),
        )
        if stage == "purchase":
            selected_suppliers = _purchase_stage_selected_suppliers(payload, selected_suppliers)

        async with self.session_factory() as session:
            existing = await _get_order_by_request_key(session, request_key)
            if existing is not None:
                if stage == "purchase":
                    await _close_related_decision_quote_orders(
                        session,
                        payload=payload,
                        purchase_order=existing,
                        now=now,
                    )
                    await session.commit()
                    await session.refresh(existing)
                assignments = await _assignments_for_order(session, existing.id)
                return {
                    "created": False,
                    "order": purchase_order_payload(existing),
                    "assignments": [order_supplier_payload(item, existing) for item in assignments],
                }

            suppliers = []
            for index, supplier_payload_item in enumerate(selected_suppliers, start=1):
                suppliers.append(
                    await _ensure_supplier_from_external(
                        session,
                        supplier_payload_item,
                        fallback_index=index,
                    )
                )
            candidate_suppliers = _external_candidate_suppliers_payload(
                suppliers=suppliers,
                raw_suppliers=selected_suppliers,
            )

            order_payload = {
                "source": "erp_push",
                "requestKey": request_key,
                "externalOrderId": _str_or_none(payload.get("externalOrderId")),
                "externalOrderNo": _str_or_none(payload.get("externalOrderNo")),
                "orderNo": order_no,
                "requestNo": _str_or_none(payload.get("requestNo")),
                "businessStage": stage,
                "dispatchMode": (
                    "batch_quote" if stage == "quote" else "erp_awarded_supplier_acceptance"
                ),
                "requiresPrice": requires_price,
                "quoteTtlHours": quote_ttl_hours if stage == "quote" else None,
                "quoteExpiresAt": quote_expires_at.isoformat() if quote_expires_at else None,
                "replyTimeoutMinutes": timeout_minutes,
                "details": details,
                "candidateSuppliers": candidate_suppliers,
                "erpPayload": payload,
            }
            order = ProcurementPurchaseOrder(
                buyer_user_id=_uuid_or_nil(payload.get("buyerUserId")),
                request_key=request_key,
                external_order_id=_str_or_none(payload.get("externalOrderId")),
                order_no=order_no,
                request_no=_str_or_none(payload.get("requestNo")),
                order_type=order_type,
                price_status=_str_or_none(payload.get("priceStatus")),
                business_stage=stage,
                status="quote_collecting" if stage == "quote" else "awaiting_supplier_acceptance",
                payload=order_payload,
                published_at=now,
                quote_expires_at=quote_expires_at,
            )
            session.add(order)
            await session.flush()

            assignments: list[ProcurementOrderSupplier] = []
            for index, supplier in enumerate(suppliers, start=1):
                is_first = index == 1
                status = "published" if stage == "quote" or is_first else "closed"
                published_at = now if status == "published" else None
                deadline_at = quote_expires_at if stage == "quote" else None
                assignment = ProcurementOrderSupplier(
                    purchase_order_id=order.id,
                    supplier_id=supplier.id,
                    supplier_auth_user_id=supplier.auth_user_id,
                    supplier_code=supplier.supplier_code,
                    supplier_name=supplier.supplier_name,
                    priority_index=index,
                    status=status,
                    payload=_external_assignment_payload(
                        order=order,
                        supplier=supplier,
                        raw_supplier=selected_suppliers[index - 1] if index - 1 < len(selected_suppliers) else {},
                        details=details,
                        candidate_suppliers=candidate_suppliers,
                        requires_price=requires_price,
                        deadline_at=deadline_at,
                        priority_index=index,
                        delivery_date=_delivery_text_from_mapping(payload),
                    ),
                    published_at=published_at,
                    deadline_at=deadline_at,
                    closed_at=now if status == "closed" else None,
                    closed_reason="not_awarded_by_erp" if status == "closed" else None,
                )
                session.add(assignment)
                assignments.append(assignment)
            if stage == "purchase":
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
            "order": purchase_order_payload(order),
            "assignments": [order_supplier_payload(item, order) for item in assignments],
        }
        await self._upsert_supplier_agent_tasks(result["assignments"])
        return result

    async def award_external_procurement_order(
        self,
        order_id: str | UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        selected_payload = _list_dicts(payload.get("suppliers")) or _list_dicts(
            payload.get("selectedSuppliers")
        )
        if not selected_payload and payload.get("supplierCode"):
            selected_payload = [payload]
        if not selected_payload:
            raise ValueError("选中的供应商列表不能为空。")
        selected_payload = _purchase_stage_selected_suppliers(payload, selected_payload)

        now = datetime.now(UTC)
        timeout_minutes = _positive_int(
            payload.get("replyTimeoutMinutes"),
            PRICED_REPLY_TIMEOUT_MINUTES,
        )
        async with self.session_factory() as session:
            order = await session.get(ProcurementPurchaseOrder, UUID(str(order_id)))
            if order is None:
                return None
            details = _list_dicts(payload.get("details")) or _list_dicts(
                _dict(order.payload).get("details")
            )
            suppliers = []
            for index, supplier_payload_item in enumerate(selected_payload, start=1):
                suppliers.append(
                    await _ensure_supplier_from_external(
                        session,
                        supplier_payload_item,
                        fallback_index=index,
                    )
                )
            candidate_suppliers = _external_candidate_suppliers_payload(
                suppliers=suppliers,
                raw_suppliers=selected_payload,
            )

            assignments = await _assignments_for_order(session, order.id)
            assignments_by_supplier_id = {item.supplier_id: item for item in assignments}
            selected_ids = {supplier.id for supplier in suppliers}
            changed_assignments: list[ProcurementOrderSupplier] = []
            changed_assignment_ids: set[UUID] = set()
            for assignment in assignments:
                if assignment.supplier_id not in selected_ids:
                    _close_assignment(assignment, now=now, reason="not_awarded_by_erp")
                    changed_assignments.append(assignment)
                    changed_assignment_ids.add(assignment.id)

            awarded_assignments: list[ProcurementOrderSupplier] = []
            for index, supplier in enumerate(suppliers, start=1):
                assignment = assignments_by_supplier_id.get(supplier.id)
                status = "published" if index == 1 else "closed"
                deadline_at = None
                assignment_payload = _external_assignment_payload(
                    order=order,
                    supplier=supplier,
                    raw_supplier=selected_payload[index - 1] if index - 1 < len(selected_payload) else {},
                    details=details,
                    candidate_suppliers=candidate_suppliers,
                    requires_price=False,
                    deadline_at=deadline_at,
                    priority_index=index,
                    delivery_date=_delivery_text_from_mapping(payload),
                )
                assignment_payload.update(_erp_award_identity_payload(payload))
                assignment_payload["awardPayload"] = payload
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
                assignment.status = status
                assignment.payload = assignment_payload
                assignment.reply = None
                assignment.published_at = now if status == "published" else None
                assignment.deadline_at = deadline_at
                assignment.submitted_at = None
                assignment.replied_at = None
                assignment.closed_at = None if status == "published" else now
                assignment.closed_reason = None if status == "published" else "not_awarded_by_erp"
                awarded_assignments.append(assignment)
                if assignment.id not in changed_assignment_ids:
                    changed_assignments.append(assignment)
                    changed_assignment_ids.add(assignment.id)

            erp_award_identity = _erp_award_identity_payload(payload)
            order.business_stage = "purchase"
            order.status = "awaiting_supplier_acceptance"
            order.external_order_id = (
                _str_or_none(erp_award_identity.get("erpOrderId"))
                or _str_or_none(erp_award_identity.get("purchaseOrderErpId"))
                or _str_or_none(payload.get("externalOrderId"))
                or order.external_order_id
            )
            order.quote_expires_at = None
            order.payload = {
                **_dict(order.payload),
                "businessStage": "purchase",
                "dispatchMode": "erp_awarded_supplier_acceptance",
                "requiresPrice": False,
                "replyTimeoutMinutes": timeout_minutes,
                "awardPayload": payload,
                **erp_award_identity,
                "details": details,
                "candidateSuppliers": candidate_suppliers,
                "backendReturn": {
                    "type": "erp_award_received",
                    "status": "awaiting_supplier_acceptance",
                    "updatedAt": now.isoformat(),
                },
            }
            await session.commit()
            await session.refresh(order)
            for assignment in changed_assignments:
                await session.refresh(assignment)
            result = {
                "order": purchase_order_payload(order),
                "assignments": [
                    order_supplier_payload(item, order) for item in awarded_assignments
                ],
            }
            supplier_task_payloads = [
                order_supplier_payload(item, order) for item in changed_assignments
            ]
        await self._upsert_supplier_agent_tasks(supplier_task_payloads)
        return result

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
        parsed = parse_purchase_order_file(Path(file_path))
        selected_category = supplier_category or parsed.order_type
        suppliers = await self._select_suppliers(
            category=selected_category,
            supplier_start=supplier_start,
            supplier_end=supplier_end,
        )
        if not suppliers:
            category_note = f"（品类：{selected_category}）" if selected_category else ""
            raise ValueError(f"供应商列表为空{category_note}，请先在本系统维护并启用供应商。")

        now = datetime.now(UTC)
        quote_expires_at = (
            None
            if parsed.has_price
            else now + timedelta(hours=DEFAULT_QUOTE_TTL_HOURS)
        )
        order_payload = {
            "title": parsed.title,
            "hasPrice": parsed.has_price,
            "totalPrice": parsed.total_price,
            "dispatchMode": (
                "acceptance_priority_round_robin" if parsed.has_price else "batch_quote"
            ),
            "replyTimeoutMinutes": (
                PRICED_REPLY_TIMEOUT_MINUTES if parsed.has_price else None
            ),
            "businessStage": "purchase" if parsed.has_price else "quote",
            "quoteExpiresAt": quote_expires_at.isoformat() if quote_expires_at else None,
            "details": parsed.details,
            "supplierCategory": selected_category,
            "supplierCategorySource": "message" if supplier_category else "order_type",
            "supplierRange": {
                "start": supplier_start,
                "end": supplier_end,
            },
            "sourceFile": {
                "fileId": source_file_id,
                "filename": source_filename,
                "path": str(file_path),
            },
        }
        async with self.session_factory() as session:
            order = ProcurementPurchaseOrder(
                source_session_id=UUID(str(source_session_id)),
                buyer_user_id=UUID(str(buyer_user_id)),
                order_no=parsed.order_no,
                request_no=parsed.request_no,
                order_type=parsed.order_type,
                price_status=parsed.price_status,
                business_stage="purchase" if parsed.has_price else "quote",
                status="awaiting_supplier_acceptance" if parsed.has_price else "quote_collecting",
                source_file_id=source_file_id,
                source_filename=source_filename,
                source_file_path=str(file_path),
                payload=order_payload,
                published_at=now,
                quote_expires_at=quote_expires_at,
            )
            session.add(order)
            await session.flush()

            assignments: list[ProcurementOrderSupplier] = []
            for index, supplier in enumerate(suppliers):
                assignment_payload = _assignment_payload(parsed, supplier, order.id)
                assignment_payload["dispatchMode"] = order_payload["dispatchMode"]
                assignment_payload["supplierPriorityIndex"] = index + 1
                status = "published"
                published_at = now
                deadline_at = quote_expires_at
                if parsed.has_price and index > 0:
                    status = "queued"
                    published_at = None
                    deadline_at = None
                    assignment_payload["queuedReason"] = "waiting_backend_round_robin_decision"
                elif parsed.has_price:
                    deadline_at = None
                assignment = ProcurementOrderSupplier(
                    purchase_order_id=order.id,
                    supplier_id=supplier.id,
                    supplier_auth_user_id=supplier.auth_user_id,
                    supplier_code=supplier.supplier_code,
                    supplier_name=supplier.supplier_name,
                    priority_index=index + 1,
                    status=status,
                    payload=assignment_payload,
                    published_at=published_at,
                    deadline_at=deadline_at,
                )
                session.add(assignment)
                assignments.append(assignment)

            await session.commit()
            await session.refresh(order)
            for assignment in assignments:
                await session.refresh(assignment)

        return {
            "order": purchase_order_payload(order),
            "assignments": [order_supplier_payload(item, order) for item in assignments],
        }

    async def list_supplier_orders(
        self,
        *,
        auth_user_id: str | UUID,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        statuses = ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None
        async with self.session_factory() as session:
            stmt = (
                select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
                .join(
                    ProcurementPurchaseOrder,
                    ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
                )
                .where(ProcurementOrderSupplier.supplier_auth_user_id == UUID(str(auth_user_id)))
                .order_by(ProcurementOrderSupplier.created_at.desc())
            )
            if statuses is not None:
                stmt = stmt.where(ProcurementOrderSupplier.status.in_(statuses))
            result = await session.execute(stmt)
            items = []
            for assignment, order in result.all():
                items.append(order_supplier_payload(assignment, order))
            return items

    async def list_supplier_orders_for_supplier(
        self,
        *,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        conditions = _supplier_identity_conditions(
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
        )
        if not conditions:
            return []
        statuses = ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None
        async with self.session_factory() as session:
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
            if statuses is not None:
                stmt = stmt.where(ProcurementOrderSupplier.status.in_(statuses))
            result = await session.execute(stmt)
            return [
                order_supplier_payload(assignment, order)
                for assignment, order in result.all()
            ]

    async def get_supplier_order(
        self,
        *,
        auth_user_id: str | UUID,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        statuses = ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None
        async with self.session_factory() as session:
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
            if statuses is not None:
                stmt = stmt.where(ProcurementOrderSupplier.status.in_(statuses))
            result = await session.execute(stmt)
            row = result.one_or_none()
            if row is None:
                return None
            assignment, order = row
            return order_supplier_payload(assignment, order)

    async def get_supplier_order_by_id(
        self,
        *,
        order_supplier_id: str | UUID,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        statuses = ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None
        async with self.session_factory() as session:
            stmt = (
                select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
                .join(
                    ProcurementPurchaseOrder,
                    ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
                )
                .where(ProcurementOrderSupplier.id == UUID(str(order_supplier_id)))
            )
            if statuses is not None:
                stmt = stmt.where(ProcurementOrderSupplier.status.in_(statuses))
            result = await session.execute(stmt)
            row = result.one_or_none()
            if row is None:
                return None
            assignment, order = row
            return order_supplier_payload(assignment, order)

    async def get_supplier_order_for_supplier(
        self,
        *,
        order_supplier_id: str | UUID,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        active_only: bool = True,
    ) -> dict[str, Any] | None:
        conditions = _supplier_identity_conditions(
            supplier_external_id=supplier_external_id,
            supplier_code=supplier_code,
        )
        if not conditions:
            return None
        statuses = ACTIVE_SUPPLIER_ORDER_STATUSES if active_only else None
        async with self.session_factory() as session:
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
            if statuses is not None:
                stmt = stmt.where(ProcurementOrderSupplier.status.in_(statuses))
            result = await session.execute(stmt)
            row = result.one_or_none()
            if row is None:
                return None
            assignment, order = row
            return order_supplier_payload(assignment, order)

    async def list_purchase_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        async with self.session_factory() as session:
            result = await session.execute(
                select(ProcurementPurchaseOrder).order_by(
                    ProcurementPurchaseOrder.created_at.desc()
                )
            )
            orders = list(result.scalars().all())
            payloads = []
            for order in orders:
                assignments = await _assignments_for_order(session, order.id)
                order_payload = purchase_order_payload(order)
                if order_payload is not None:
                    order_payload["assignments"] = [
                        order_supplier_payload(assignment, order) for assignment in assignments
                    ]
                payloads.append(order_payload)
        visible_payloads = [item for item in payloads if item is not None]
        await _attach_erp_purchase_order_snapshots(
            visible_payloads,
            erp_token=erp_token,
            settings=settings,
        )
        return visible_payloads

    async def submit_quotes_to_erp(
        self,
        purchase_order_id: str | UUID,
        *,
        erp_token: str | None = None,
        direct_award: bool = False,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        now = datetime.now(UTC)
        local_award_payload: dict[str, Any] | None = None
        async with self.session_factory() as session:
            order = await session.get(ProcurementPurchaseOrder, UUID(str(purchase_order_id)))
            if order is None:
                return None
            quote_results = _list_dicts(_dict(order.payload).get("quoteResults"))
            assignments = await _assignments_for_order(session, order.id)
            enriched_quotes = await _enriched_quote_results(
                session,
                quote_results=quote_results,
                assignments=assignments,
            )
            erp_submit_result: dict[str, Any] | None = None
            erp_award_result: dict[str, Any] | None = None
            if direct_award:
                if not (erp_token or "").strip():
                    raise ValueError("缺少 ERP 登录 token，不能截单比价并下单。请重新登录后再试。")
                quote_payload = _erp_quote_results_action_payload(order, enriched_quotes, now=now)
                selected_quote = _best_quote_result(enriched_quotes)
                award_payload = _erp_award_action_payload(order, selected_quote, now=now)
                erp_submit_result = _call_erp_procurement_action(
                    runtime_settings,
                    erp_token=erp_token,
                    path="/api/agent/procurement/actions/quote-results",
                    payload=quote_payload,
                    idempotency_key=_quote_action_idempotency_key(order, enriched_quotes),
                )
                erp_award_result = _call_erp_procurement_action(
                    runtime_settings,
                    erp_token=erp_token,
                    path="/api/agent/procurement/actions/award",
                    payload=award_payload,
                    idempotency_key=_award_action_idempotency_key(award_payload),
                )
                local_award_payload = _local_award_payload(
                    order,
                    selected_quote,
                    erp_submit_result=erp_submit_result,
                    erp_award_result=erp_award_result,
                    now=now,
                )
            await _submit_quote_results_to_erp(
                session,
                order=order,
                now=now,
                auto_submitted=False,
                queue_callback=not direct_award,
                erp_action_result=erp_submit_result,
                award_action_result=erp_award_result,
                quote_results_override=enriched_quotes if direct_award else None,
            )
            await session.commit()
            await session.refresh(order)
            assignments = await _assignments_for_order(session, order.id)
            order_payload = purchase_order_payload(order)
            if order_payload is not None:
                order_payload["assignments"] = [
                    order_supplier_payload(assignment, order) for assignment in assignments
                ]
        if local_award_payload is not None:
            awarded = await self.award_external_procurement_order(purchase_order_id, local_award_payload)
            if awarded is not None and isinstance(awarded.get("order"), dict):
                awarded_order = dict(awarded["order"])
                assignments = awarded.get("assignments")
                if isinstance(assignments, list):
                    awarded_order["assignments"] = assignments
                return awarded_order
        return order_payload

    async def run_maintenance_tick(
        self,
        settings: Settings | None = None,
        *,
        erp_token: str | None = None,
    ) -> dict[str, int]:
        runtime_settings = settings or get_settings()
        expired_quotes = await self.expire_due_quote_orders(
            erp_token=erp_token,
            settings=runtime_settings,
        )
        # 正式接单是否超时以 ERP 为准，Agent 不在后台自动切换供应商。
        timed_out: list[dict[str, Any]] = []
        followup_created = await self.ensure_followup_tasks_for_accepted_orders()
        followup_due = await self.process_due_followup_tasks()
        callbacks = await self.dispatch_pending_callbacks(runtime_settings)
        return {
            "expiredQuotes": len(expired_quotes),
            "timedOutAssignments": len(timed_out),
            "followupCreated": followup_created,
            "followupDue": followup_due,
            "callbacksSent": callbacks.get("sent", 0),
            "callbacksFailed": callbacks.get("failed", 0),
            "callbacksDeferred": callbacks.get("deferred", 0),
        }

    async def expire_due_quote_orders(
        self,
        *,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> list[dict[str, Any]]:
        now = datetime.now(UTC)
        runtime_settings = settings or get_settings()
        expired: list[ProcurementPurchaseOrder] = []
        direct_award_order_ids: list[UUID] = []
        async with self.session_factory() as session:
            result = await session.execute(
                select(ProcurementPurchaseOrder).where(
                    ProcurementPurchaseOrder.business_stage == "quote",
                    ProcurementPurchaseOrder.status.in_(
                        {"quote_collecting", "awaiting_backend_order"}
                    ),
                    ProcurementPurchaseOrder.quote_expires_at.is_not(None),
                    ProcurementPurchaseOrder.quote_expires_at <= now,
                )
            )
            for order in result.scalars().all():
                payload = _dict(order.payload)
                if _list_dicts(payload.get("quoteResults")):
                    if (erp_token or "").strip():
                        direct_award_order_ids.append(order.id)
                        continue
                    await _submit_quote_results_to_erp(
                        session,
                        order=order,
                        now=now,
                        auto_submitted=True,
                    )
                    expired.append(order)
                    continue

                assignments = await _assignments_for_order(session, order.id)
                for assignment in assignments:
                    if _assignment_requires_price(assignment) and assignment.status in {
                        "published",
                        "quoted",
                        "rejected",
                    }:
                        assignment.status = "expired"
                        assignment.closed_at = now
                        assignment.closed_reason = "quote_expired"
                        assignment.payload = {
                            **_dict(assignment.payload),
                            "closedReason": "quote_expired",
                            "closedAt": now.isoformat(),
                        }
                payload["backendReturn"] = {
                    "type": "quote_expired",
                    "status": "quote_expired",
                    "message": "询价窗口已过期，供应商不能继续提交报价。",
                    "updatedAt": now.isoformat(),
                }
                order.payload = payload
                order.status = "quote_expired"
                order.closed_at = now
                order.closed_reason = "quote_expired"
                expired.append(order)
            await session.commit()
            for order in expired:
                await session.refresh(order)
            expired_payloads = [
                item
                for item in (purchase_order_payload(order) for order in expired)
                if item is not None
            ]
        direct_award_payloads: list[dict[str, Any]] = []
        for order_id in direct_award_order_ids:
            awarded = await self.submit_quotes_to_erp(
                order_id,
                erp_token=erp_token,
                direct_award=True,
                settings=runtime_settings,
            )
            if awarded is not None:
                direct_award_payloads.append(awarded)
        return expired_payloads + direct_award_payloads

    async def ensure_followup_tasks_for_accepted_orders(self) -> int:
        now = datetime.now(UTC)
        created = 0
        async with self.session_factory() as session:
            result = await session.execute(
                select(ProcurementOrderSupplier, ProcurementPurchaseOrder)
                .join(
                    ProcurementPurchaseOrder,
                    ProcurementOrderSupplier.purchase_order_id == ProcurementPurchaseOrder.id,
                )
                .where(ProcurementOrderSupplier.status == "accepted")
            )
            for assignment, order in result.all():
                existing = await _followup_task_for_assignment(session, assignment.id)
                if existing is not None:
                    continue
                task = _followup_task_from_acceptance(
                    order=order,
                    assignment=assignment,
                    now=now,
                )
                if task is None:
                    continue
                session.add(task)
                created += 1
            await session.commit()
        return created

    async def process_due_followup_tasks(self) -> int:
        now = datetime.now(UTC)
        settings = get_settings()
        processed = 0
        async with self.session_factory() as session:
            result = await session.execute(
                select(ProcurementFollowupTask).where(
                    ProcurementFollowupTask.status == "pending",
                    ProcurementFollowupTask.due_at <= now,
                )
            )
            for task in result.scalars().all():
                event_type = "followup_due"
                delivery_date = _date_or_none(task.delivery_date)
                overdue = delivery_date is not None and delivery_date < now.date()
                if overdue:
                    event_type = "followup_exception"
                    task.status = "exception_pending_erp"
                else:
                    cadence = max(task.cadence_hours, 1)
                    task.due_at = now + timedelta(hours=cadence)
                    task.next_poll_at = task.due_at
                await _queue_callback(
                    session,
                    event_type=event_type,
                    aggregate_type="procurement_followup_task",
                    aggregate_id=str(task.id),
                    callback_path=(
                        settings.procurement_callback_exception_path
                        if overdue
                        else settings.procurement_callback_followup_path
                    ),
                    payload={
                        "eventType": event_type,
                        "taskId": str(task.id),
                        "purchaseOrderId": str(task.purchase_order_id),
                        "orderSupplierId": str(task.order_supplier_id),
                        "externalOrderId": task.external_order_id,
                        "deliveryDate": task.delivery_date,
                        "dueAt": now.isoformat(),
                        "payload": task.payload,
                    },
                    now=now,
                )
                processed += 1
            await session.commit()
        return processed

    async def dispatch_pending_callbacks(self, settings: Settings) -> dict[str, int]:
        now = datetime.now(UTC)
        sent = 0
        failed = 0
        deferred = 0
        async with self.session_factory() as session:
            result = await session.execute(
                select(ExternalCallbackOutbox)
                .where(
                    ExternalCallbackOutbox.status == "pending",
                    or_(
                        ExternalCallbackOutbox.next_attempt_at.is_(None),
                        ExternalCallbackOutbox.next_attempt_at <= now,
                    ),
                )
                .order_by(ExternalCallbackOutbox.created_at)
                .limit(max(settings.procurement_callback_batch_size, 1))
            )
            rows = list(result.scalars().all())
            for row in rows:
                base_url = settings.procurement_base_url.strip().rstrip("/")
                callback_path = (row.callback_path or "").strip()
                if not base_url or not callback_path:
                    row.last_error = "PROCUREMENT_BASE_URL 或 callback path 未配置"
                    row.next_attempt_at = now + timedelta(minutes=15)
                    deferred += 1
                    continue
                try:
                    await _post_callback(settings, row)
                except Exception as exc:  # noqa: BLE001 - store transport errors for retry.
                    row.attempts += 1
                    row.last_error = str(exc)
                    if row.attempts >= settings.procurement_callback_max_attempts:
                        row.status = "failed"
                        failed += 1
                    else:
                        row.next_attempt_at = now + timedelta(minutes=min(2**row.attempts, 30))
                        deferred += 1
                else:
                    row.status = "sent"
                    row.sent_at = datetime.now(UTC)
                    row.last_error = None
                    sent += 1
            await session.commit()
        return {"sent": sent, "failed": failed, "deferred": deferred}

    async def record_supplier_reply(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        reply: dict[str, Any],
    ) -> dict[str, Any] | None:
        async with self.session_factory() as session:
            assignment = await session.get(
                ProcurementOrderSupplier,
                UUID(str(order_supplier_id)),
            )
            if assignment is None:
                return None
            if not await _assignment_matches_supplier_identity(
                session,
                assignment,
                auth_user_id=auth_user_id,
                supplier_external_id=supplier_external_id,
                supplier_code=supplier_code,
            ):
                return None
            order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
            if order is None:
                return None
            now = datetime.now(UTC)
            _ensure_assignment_can_reply(order, assignment)
            reply = dict(reply)
            accepted = reply.get("accepted") is True
            requires_price = _assignment_requires_price(assignment)
            if accepted:
                reply = _supplier_reply_with_order_delivery(
                    order=order,
                    assignment=assignment,
                    reply=reply,
                )
            assignment.reply = reply
            next_assignment: ProcurementOrderSupplier | None = None
            if accepted and requires_price and not _reply_has_price(reply):
                raise ValueError("询价回复必须填写最终报价或明细报价。")
            if accepted and requires_price:
                assignment.status = "quoted"
                assignment.payload = _assignment_payload_with_quote(
                    assignment.payload,
                    reply=reply,
                    quoted_at=now,
                )
                await _apply_quote_reply_to_order(
                    session,
                    order=order,
                    assignment=assignment,
                    reply=reply,
                    now=now,
                )
            elif accepted:
                assignment.status = "accepted"
                await _apply_acceptance_to_order(
                    session,
                    order=order,
                    assignment=assignment,
                    reply=reply,
                    now=now,
                )
            else:
                assignment.status = "rejected"
                next_assignment = await _apply_rejection_to_order(
                    session,
                    order=order,
                    assignment=assignment,
                    requires_price=requires_price,
                    now=now,
                )
            assignment.replied_at = now
            await session.commit()
            await session.refresh(assignment)
            await session.refresh(order)
            result = order_supplier_payload(assignment, order)
            if next_assignment is not None:
                await session.refresh(next_assignment)
                result["nextAssignment"] = order_supplier_payload(next_assignment, order)
            supplier_task_payloads = [result]
            if isinstance(result.get("nextAssignment"), dict):
                supplier_task_payloads.append(result["nextAssignment"])
        await self._upsert_supplier_agent_tasks(supplier_task_payloads)
        return result

    async def _upsert_supplier_agent_tasks(self, assignments: list[dict[str, Any]]) -> None:
        if self.agent_tasks is None:
            return
        for assignment in assignments:
            event = _supplier_task_projection_event(assignment)
            await procurement_event_dispatcher.dispatch(
                event,
                ProcurementEventContext(agent_tasks=self.agent_tasks),
            )

    async def mark_priced_order_timeouts(
        self,
        *,
        timeout_minutes: int = PRICED_REPLY_TIMEOUT_MINUTES,
    ) -> list[dict[str, Any]]:
        # 历史兼容接口：正式采购单的超时和换供应商由 ERP 决策。
        _ = timeout_minutes
        return []

    async def report_supplier_exception(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        supplier_task_payload: dict[str, Any] | None = None
        async with self.session_factory() as session:
            assignment = await session.get(
                ProcurementOrderSupplier,
                UUID(str(order_supplier_id)),
            )
            if assignment is None:
                return None
            if not await _assignment_matches_supplier_identity(
                session,
                assignment,
                auth_user_id=auth_user_id,
                supplier_external_id=supplier_external_id,
                supplier_code=supplier_code,
            ):
                return None
            order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
            now = datetime.now(UTC)
            exception_payload = _supplier_exception_payload(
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
                await _queue_callback(
                    session,
                    event_type="supplier_followup_exception",
                    aggregate_type="procurement_order_supplier",
                    aggregate_id=str(assignment.id),
                    callback_path=settings.procurement_callback_exception_path,
                    payload=_supplier_exception_callback_payload(
                        event_type="supplier_followup_exception",
                        assignment=assignment,
                        order=order,
                        exception=exception,
                        exception_payload=exception_payload,
                        now=now,
                    ),
                    now=now,
                )
            await session.commit()
            await session.refresh(exception)
            await session.refresh(assignment)
            if order is not None:
                await session.refresh(order)
                supplier_task_payload = order_supplier_payload(assignment, order)
            result = order_exception_payload(exception)
        if supplier_task_payload is not None:
            await self._upsert_supplier_agent_tasks([supplier_task_payload])
        return result

    async def record_supplier_shipment(
        self,
        *,
        order_supplier_id: str | UUID,
        auth_user_id: str | UUID | None = None,
        supplier_external_id: int | None = None,
        supplier_code: str | None = None,
        shipment: dict[str, Any],
    ) -> dict[str, Any] | None:
        result: dict[str, Any] | None = None
        async with self.session_factory() as session:
            assignment = await session.get(
                ProcurementOrderSupplier,
                UUID(str(order_supplier_id)),
            )
            if assignment is None:
                return None
            if not await _assignment_matches_supplier_identity(
                session,
                assignment,
                auth_user_id=auth_user_id,
                supplier_external_id=supplier_external_id,
                supplier_code=supplier_code,
            ):
                return None
            order = await session.get(ProcurementPurchaseOrder, assignment.purchase_order_id)
            if order is None:
                return None
            if assignment.status not in {"accepted", "exception_reported"}:
                raise ValueError("只有已接单订单可以登记发货。")
            now = datetime.now(UTC)
            payload = _dict(assignment.payload)
            shipment_payload = {**shipment, "recordedAt": now.isoformat()}
            shipments = _list_dicts(payload.get("shipments"))
            shipments.insert(0, shipment_payload)
            assignment.status = "delivery_created"
            assignment.payload = {
                **payload,
                "shipments": shipments[:50],
                "lastShipment": shipment_payload,
            }

            order_payload = _dict(order.payload)
            order_shipments = _list_dicts(order_payload.get("shipments"))
            order_shipments.insert(0, shipment_payload)
            order.payload = {
                **order_payload,
                "shipments": order_shipments[:80],
                "lastShipment": shipment_payload,
                "backendReturn": {
                    "type": "supplier_delivery_created",
                    "status": "shipping",
                    "message": "供应商已登记发货，等待仓库到货确认。",
                    "updatedAt": now.isoformat(),
                },
            }
            await session.commit()
            await session.refresh(assignment)
            await session.refresh(order)
            result = order_supplier_payload(assignment, order)
        if result is not None:
            await self._upsert_supplier_agent_tasks([result])
        return result

    async def _select_suppliers(
        self,
        *,
        category: str | None,
        supplier_start: int | None,
        supplier_end: int | None,
    ) -> list[ProcurementSupplier]:
        suppliers = await self.list_suppliers()
        active = [
            item
            for item in suppliers
            if item.is_active and item.status.lower() not in {"disabled", "inactive", "停用"}
        ]
        if category:
            matched = [
                item
                for item in active
                if _category_matches(item.category, category)
            ]
            active = matched

        start_index = max((supplier_start or 1) - 1, 0)
        end_index = supplier_end if supplier_end and supplier_end > 0 else None
        return active[start_index:end_index]


async def _get_order_by_request_key(
    session: AsyncSession,
    request_key: str,
) -> ProcurementPurchaseOrder | None:
    result = await session.execute(
        select(ProcurementPurchaseOrder).where(
            ProcurementPurchaseOrder.request_key == request_key
        )
    )
    return result.scalar_one_or_none()


async def _ensure_supplier_from_external(
    session: AsyncSession,
    payload: dict[str, Any],
    *,
    fallback_index: int,
) -> ProcurementSupplier:
    code = _str_or_none(
        payload.get("supplierCode")
        or payload.get("code")
        or payload.get("supplier_code")
    )
    external_supplier_id = _int_or_none(
        payload.get("externalSupplierId")
        or payload.get("supplierId")
        or payload.get("partnerId")
        or payload.get("partner_id")
        or payload.get("id")
    )
    auth_user_id = _uuid_or_none(payload.get("authUserId") or payload.get("supplierAuthUserId"))
    supplier: ProcurementSupplier | None = None
    if code:
        result = await session.execute(
            select(ProcurementSupplier).where(ProcurementSupplier.supplier_code == code)
        )
        supplier = result.scalar_one_or_none()
    if supplier is None and external_supplier_id is not None:
        result = await session.execute(
            select(ProcurementSupplier).where(
                ProcurementSupplier.external_supplier_id == external_supplier_id
            )
        )
        supplier = result.scalar_one_or_none()
    if supplier is None and auth_user_id is not None:
        result = await session.execute(
            select(ProcurementSupplier).where(ProcurementSupplier.auth_user_id == auth_user_id)
        )
        supplier = result.scalar_one_or_none()

    supplier_name = str(
        payload.get("supplierName")
        or payload.get("name")
        or payload.get("supplier_name")
        or code
        or f"ERP供应商{fallback_index}"
    ).strip()
    if supplier is None:
        supplier = ProcurementSupplier(
            external_supplier_id=external_supplier_id,
            supplier_code=code or f"ERP-{external_supplier_id or fallback_index}",
            supplier_name=supplier_name,
            category=_str_or_none(payload.get("category")),
            region=_str_or_none(payload.get("region")),
            contact_name=_str_or_none(payload.get("contactName")),
            contact_phone=_str_or_none(payload.get("contactPhone")),
            supplier_rank=_positive_int(
                payload.get("priorityIndex") or payload.get("rank"),
                fallback_index,
            ),
            auth_user_id=auth_user_id,
            metadata_={"source": "erp_push", "raw": payload},
        )
        session.add(supplier)
        await session.flush()
        return supplier

    supplier.external_supplier_id = external_supplier_id or supplier.external_supplier_id
    supplier.supplier_name = supplier_name or supplier.supplier_name
    supplier.category = _str_or_none(payload.get("category")) or supplier.category
    supplier.region = _str_or_none(payload.get("region")) or supplier.region
    supplier.contact_name = _str_or_none(payload.get("contactName")) or supplier.contact_name
    supplier.contact_phone = _str_or_none(payload.get("contactPhone")) or supplier.contact_phone
    supplier.supplier_rank = (
        _int_or_none(payload.get("priorityIndex") or payload.get("rank"))
        or supplier.supplier_rank
    )
    previous_auth_user_id = supplier.auth_user_id
    supplier.auth_user_id = auth_user_id or supplier.auth_user_id
    supplier.metadata_ = {**_dict(supplier.metadata_), "lastErpPayload": payload}
    if supplier.auth_user_id and supplier.auth_user_id != previous_auth_user_id:
        await _sync_supplier_assignment_auth(session, supplier)
    await session.flush()
    return supplier


async def _sync_supplier_assignment_auth(
    session: AsyncSession,
    supplier: ProcurementSupplier,
) -> None:
    if supplier.auth_user_id is None:
        return
    result = await session.execute(
        select(ProcurementOrderSupplier).where(
            ProcurementOrderSupplier.supplier_id == supplier.id
        )
    )
    for assignment in result.scalars().all():
        assignment.supplier_auth_user_id = supplier.auth_user_id
        assignment.payload = {
            **_dict(assignment.payload),
            "supplierAuthUserId": str(supplier.auth_user_id),
        }
    await session.flush()


def _external_assignment_payload(
    *,
    order: ProcurementPurchaseOrder,
    supplier: ProcurementSupplier,
    raw_supplier: dict[str, Any] | None = None,
    details: list[dict[str, Any]],
    candidate_suppliers: list[dict[str, Any]],
    requires_price: bool,
    deadline_at: datetime | None,
    priority_index: int,
    delivery_date: str | None = None,
) -> dict[str, Any]:
    raw_supplier = raw_supplier or {}
    dispatch_id = _first_present(
        raw_supplier,
        "dispatchId",
        "dispatch_id",
        "erpDispatchId",
        "erp_dispatch_id",
        "orderSupplierId",
        "order_supplier_id",
    )
    return {
        "purchaseOrderId": str(order.id),
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "erpDispatchId": dispatch_id,
        "dispatchId": dispatch_id,
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "orderType": order.order_type,
        "priceStatus": order.price_status,
        "deliveryDate": delivery_date,
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "businessStage": "quote" if requires_price else "purchase",
        "supplierPriorityIndex": priority_index,
        "deadlineAt": deadline_at.isoformat() if deadline_at else None,
        "candidateSuppliers": candidate_suppliers,
        "supplier": {
            "supplierId": str(supplier.id),
            "externalSupplierId": supplier.external_supplier_id,
            "partnerId": supplier.external_supplier_id,
            "supplierCode": supplier.supplier_code,
            "supplierName": supplier.supplier_name,
        },
        "details": details,
        "question": (
            "请补充报价，交期按订单要求执行。"
            if requires_price
            else "你已被 ERP 选中，请核对订单交期后确认是否正式接单。"
        ),
    }


def _external_candidate_suppliers_payload(
    *,
    suppliers: list[ProcurementSupplier],
    raw_suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    candidates = []
    for index, supplier in enumerate(suppliers, start=1):
        raw = raw_suppliers[index - 1] if index - 1 < len(raw_suppliers) else {}
        priority_index = _positive_int(
            raw.get("priorityIndex")
            or raw.get("rank")
            or raw.get("rankNo")
            or raw.get("rank_no")
            or raw.get("supplierPriorityNo")
            or raw.get("supplier_priority_no"),
            index,
        )
        candidates.append(
            {
                "supplierId": str(supplier.id),
                "externalSupplierId": supplier.external_supplier_id,
                "partnerId": supplier.external_supplier_id,
                "supplierCode": supplier.supplier_code,
                "supplierName": supplier.supplier_name,
                "priorityIndex": priority_index,
                "rank": priority_index,
                "source": "erp_candidate",
                "raw": raw,
            }
        )
    return candidates


async def _submit_quote_results_to_erp(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    now: datetime,
    auto_submitted: bool,
    queue_callback: bool = True,
    erp_action_result: dict[str, Any] | None = None,
    award_action_result: dict[str, Any] | None = None,
    quote_results_override: list[dict[str, Any]] | None = None,
) -> bool:
    if order.status == "quote_submitted_to_erp":
        return False

    settings = get_settings()
    payload = _dict(order.payload)
    quote_results = quote_results_override or _list_dicts(payload.get("quoteResults"))
    if not quote_results:
        raise ValueError("当前订单还没有可提交给 ERP 的供应商报价。")
    if quote_results_override is not None:
        payload["quoteResults"] = quote_results
        payload["detailsWithQuotes"] = _details_with_quotes(payload.get("details"), quote_results)

    callback_payload = {
        "eventType": "quote_results_submitted",
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "quoteResults": quote_results,
        "detailsWithQuotes": _list_dicts(payload.get("detailsWithQuotes")),
        "submittedAt": now.isoformat(),
        "autoSubmitted": auto_submitted,
    }
    if queue_callback:
        await _queue_callback(
            session,
            event_type="quote_results_submitted",
            aggregate_type="procurement_purchase_order",
            aggregate_id=str(order.id),
            callback_path=settings.procurement_callback_quote_path,
            payload=callback_payload,
            now=now,
        )

    payload["quoteSubmittedToErp"] = callback_payload
    if erp_action_result is not None:
        payload["quoteSubmitActionResult"] = erp_action_result
    if award_action_result is not None:
        payload["awardActionResult"] = award_action_result
    payload["backendReturn"] = {
        "type": "quote_results_auto_submitted" if auto_submitted else "quote_results_submitted",
        "status": "submitted_to_erp",
        "message": (
            "询价窗口已到期，系统已自动提交已收集报价给 ERP 排序比价。"
            if auto_submitted
            else "已将已收集报价提交给 ERP 比价。"
        ),
        "autoSubmitted": auto_submitted,
        "updatedAt": now.isoformat(),
    }
    payload["backendDecision"] = {
        "type": "quote_results_submitted",
        "status": "waiting_erp_award",
        "decisionLogic": "erp_sorting",
        "message": "报价结果已交给 ERP 排序比价，等待 ERP 返回正式下单供应商。",
        "autoSubmitted": auto_submitted,
        "updatedAt": now.isoformat(),
    }
    order.payload = payload
    order.status = "quote_submitted_to_erp"
    order.submitted_at = now

    assignments = await _assignments_for_order(session, order.id)
    for assignment in assignments:
        if not _assignment_requires_price(assignment):
            continue
        assignment.status = "submitted_to_erp"
        assignment.submitted_at = now
        assignment.closed_at = now
        assignment.closed_reason = "quote_submitted_to_erp"
        assignment.payload = {
            **_dict(assignment.payload),
            "closedReason": "quote_submitted_to_erp",
            "closedAt": now.isoformat(),
            "autoSubmittedToErp": auto_submitted,
        }
    await session.flush()
    return True


def _ensure_assignment_can_reply(
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
) -> None:
    now = datetime.now(UTC)
    requires_price = _assignment_requires_price(assignment)
    if assignment.status in {"submitted_to_erp", "expired", "closed"}:
        raise ValueError("当前表单已关闭，不能继续提交。")
    if requires_price:
        if order.status == "quote_submitted_to_erp":
            raise ValueError("报价已提交 ERP，比价表单已关闭。")
        deadline = assignment.deadline_at or order.quote_expires_at
        if deadline is not None and deadline <= now:
            raise ValueError("询价窗口已过期，不能继续提交。")
        if assignment.status not in {"published", "quoted", "rejected"}:
            raise ValueError("当前询价状态不允许提交。")
        return
    if assignment.status != "published":
        raise ValueError("当前订单状态不允许回复。")


async def _queue_callback(
    session: AsyncSession,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    callback_path: str | None,
    payload: dict[str, Any],
    now: datetime,
) -> ExternalCallbackOutbox:
    row = ExternalCallbackOutbox(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        callback_path=callback_path,
        payload=payload,
        next_attempt_at=now,
    )
    session.add(row)
    await session.flush()
    return row


async def _post_callback(settings: Settings, row: ExternalCallbackOutbox) -> None:
    base_url = settings.procurement_base_url.strip().rstrip("/")
    callback_path = (row.callback_path or "").strip()
    url = f"{base_url}/{callback_path.lstrip('/')}"
    headers: dict[str, str] = {"content-type": "application/json"}
    correlation_id = f"agent-callback-{row.id or row.aggregate_id or row.event_type}"
    headers["x-correlation-id"] = correlation_id
    headers["x-trace-id"] = correlation_id
    if settings.procurement_token.strip():
        headers["Authorization"] = f"Bearer {settings.procurement_token.strip()}"
    async with httpx.AsyncClient(timeout=settings.procurement_callback_timeout_seconds, trust_env=False) as client:
        response = await client.post(url, headers=headers, json=row.payload)
        response.raise_for_status()


async def _enriched_quote_results(
    session: AsyncSession,
    *,
    quote_results: list[dict[str, Any]],
    assignments: list[ProcurementOrderSupplier],
) -> list[dict[str, Any]]:
    assignments_by_id = {str(item.id): item for item in assignments}
    enriched: list[dict[str, Any]] = []
    for quote in quote_results:
        item = dict(quote)
        assignment = assignments_by_id.get(str(item.get("orderSupplierId") or ""))
        supplier: ProcurementSupplier | None = None
        if assignment is not None:
            supplier = await session.get(ProcurementSupplier, assignment.supplier_id)
            item.setdefault("supplierCode", assignment.supplier_code)
            item.setdefault("supplierName", assignment.supplier_name)
        if supplier is not None and supplier.external_supplier_id is not None:
            item["externalSupplierId"] = supplier.external_supplier_id
            item["partnerId"] = supplier.external_supplier_id
            item["supplierId"] = supplier.external_supplier_id
        total_price = _quote_total_price(item)
        if total_price is not None:
            item["totalPrice"] = total_price
        enriched.append(item)
    return enriched


def _erp_quote_results_action_payload(
    order: ProcurementPurchaseOrder,
    quote_results: list[dict[str, Any]],
    *,
    now: datetime,
) -> dict[str, Any]:
    group_id = _erp_group_id_from_order(order)
    if group_id is None:
        raise ValueError("当前询价订单缺少 ERP 拆单组 ID，不能截单比价。")
    return {
        "eventType": "quote_results_submitted",
        "eventId": _quote_action_idempotency_key(order, quote_results),
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": group_id,
        "splitGroupId": group_id,
        "groupNo": _erp_group_no_from_order(order),
        "quoteResults": quote_results,
        "detailsWithQuotes": _details_with_quotes(_dict(order.payload).get("details"), quote_results),
        "submittedAt": now.isoformat(),
        "autoSubmitted": False,
        "message": "采购员截单并提交报价结果。",
    }


def _erp_award_action_payload(
    order: ProcurementPurchaseOrder,
    selected_quote: dict[str, Any],
    *,
    now: datetime,
) -> dict[str, Any]:
    group_id = _erp_group_id_from_order(order)
    if group_id is None:
        raise ValueError("当前询价订单缺少 ERP 拆单组 ID，不能下单。")
    supplier_id = _int_or_none(
        selected_quote.get("partnerId")
        or selected_quote.get("supplierId")
        or selected_quote.get("externalSupplierId")
    )
    supplier_code = _str_or_none(selected_quote.get("supplierCode"))
    if supplier_id is None:
        raise ValueError("报价缺少 ERP 供应商 ID，不能下单。")
    delivery_date = _quote_delivery_date(selected_quote, now=now)
    if not delivery_date:
        raise ValueError("报价缺少交期，不能下单。")
    final_price = _quote_total_price(selected_quote)
    if final_price is None:
        raise ValueError("报价缺少有效价格，不能下单。")
    supplier_payload = _selected_supplier_payload(selected_quote)
    return {
        "requestKey": order.request_key,
        "externalOrderId": order.external_order_id,
        "orderId": str(order.id),
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": group_id,
        "splitGroupId": group_id,
        "groupNo": _erp_group_no_from_order(order),
        "supplierId": supplier_id,
        "partnerId": supplier_id,
        "supplierCode": supplier_code,
        "supplierName": selected_quote.get("supplierName"),
        "suppliers": [supplier_payload],
        "selectedSuppliers": [supplier_payload],
        "deliveryDate": delivery_date,
        "pricingMode": "supplier_quote",
        "finalConfirmedPrice": final_price,
        "totalPrice": final_price,
        "pricingRemark": "采购员截单后自动选择有效报价下单。",
        "createOrder": True,
        "message": "采购员截单比价并下单。",
    }


def _local_award_payload(
    order: ProcurementPurchaseOrder,
    selected_quote: dict[str, Any],
    *,
    erp_submit_result: dict[str, Any] | None,
    erp_award_result: dict[str, Any] | None,
    now: datetime,
) -> dict[str, Any]:
    final_price = _quote_total_price(selected_quote)
    delivery_date = _quote_delivery_date(selected_quote, now=now)
    supplier_payload = _selected_supplier_payload(selected_quote)
    erp_award_identity = _erp_award_identity_payload(erp_award_result)
    external_order_id = _str_or_none(erp_award_identity.get("erpOrderId")) or order.external_order_id
    return {
        "requestKey": order.request_key,
        "externalOrderId": external_order_id,
        "orderNo": order.order_no,
        "requestNo": order.request_no,
        "groupId": _erp_group_id_from_order(order),
        "groupNo": _erp_group_no_from_order(order),
        "supplierId": supplier_payload.get("supplierId"),
        "partnerId": supplier_payload.get("partnerId"),
        "supplierCode": supplier_payload.get("supplierCode"),
        "supplierName": supplier_payload.get("supplierName"),
        "deliveryDate": delivery_date,
        "finalConfirmedPrice": final_price,
        "totalPrice": final_price,
        "replyTimeoutMinutes": _positive_int(
            _dict(order.payload).get("replyTimeoutMinutes"),
            PRICED_REPLY_TIMEOUT_MINUTES,
        ),
        "details": _list_dicts(_dict(order.payload).get("details")),
        "suppliers": [supplier_payload],
        "selectedQuote": selected_quote,
        **erp_award_identity,
        "erpQuoteSubmit": erp_submit_result,
        "erpAward": erp_award_result,
        "awardedAt": now.isoformat(),
    }


def _erp_award_identity_payload(erp_award_result: dict[str, Any] | None) -> dict[str, Any]:
    result = _dict(erp_award_result)
    if not result:
        return {}
    order_id = _erp_award_value(
        result,
        "orderId",
        "order_id",
        "purchaseOrderId",
        "purchase_order_id",
        "erpOrderId",
        "erp_order_id",
        "existingOrderId",
        "existing_order_id",
    )
    dispatch_id = _erp_award_value(
        result,
        "dispatchId",
        "dispatch_id",
        "orderSupplierId",
        "order_supplier_id",
        "erpDispatchId",
        "erp_dispatch_id",
    )
    payload: dict[str, Any] = {}
    if order_id is not None:
        payload["erpOrderId"] = order_id
        payload["purchaseOrderErpId"] = order_id
    if dispatch_id is not None:
        payload["erpDispatchId"] = dispatch_id
        payload["dispatchId"] = dispatch_id
        payload["orderSupplierId"] = dispatch_id
    return payload


def _erp_award_value(source: dict[str, Any], *keys: str) -> int | None:
    candidates = [source]
    for nested_key in ("erpAward", "awardActionResult", "erpAwardResult", "order", "result", "data", "payload"):
        nested = _dict(source.get(nested_key))
        if nested:
            candidates.append(nested)
    order_payload = _dict(source.get("order"))
    for item in _list_dicts(order_payload.get("orders")):
        candidates.append(item)
    for candidate in candidates:
        value = _int_or_none(_first_present(candidate, *keys))
        if value is not None:
            return value
    return None


def _call_erp_procurement_action(
    settings: Settings,
    *,
    erp_token: str | None,
    path: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> dict[str, Any]:
    base_url = settings.procurement_base_url.strip()
    if not base_url:
        raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能截单下单。")
    try:
        return ProcurementApiClient(
            base_url,
            token=erp_token,
            timeout=settings.procurement_callback_timeout_seconds,
        ).call_agent_procurement_endpoint(
            path,
            {**payload, "idempotencyKey": idempotency_key},
            idempotency_key=idempotency_key,
        )
    except ProcurementApiError as exc:
        raise ValueError(f"ERP 截单下单失败：{exc.message}") from exc
    except (ValueError, httpx.HTTPError) as exc:
        raise ValueError(f"ERP 截单下单失败：{exc}") from exc


def _best_quote_result(quote_results: list[dict[str, Any]]) -> dict[str, Any]:
    priced = [item for item in quote_results if _quote_total_price(item) is not None]
    if not priced:
        raise ValueError("当前订单还没有有效报价，不能截单下单。")
    return sorted(
        priced,
        key=lambda item: (
            _quote_total_price(item) or float("inf"),
            _str_or_none(item.get("quotedAt")) or "",
        ),
    )[0]


def _quote_total_price(quote: dict[str, Any]) -> float | None:
    explicit = _float_or_none(
        quote.get("finalConfirmedPrice")
        or quote.get("final_confirmed_price")
        or quote.get("totalPrice")
        or quote.get("total_price")
        or quote.get("quoteAmount")
        or quote.get("amount")
    )
    if explicit is not None and explicit > 0:
        return explicit
    total = 0.0
    has_line_price = False
    for line in _list_dicts(quote.get("linePrices")):
        price = _float_or_none(line.get("quotedPrice") or line.get("unitPrice") or line.get("price"))
        if price is None:
            continue
        total += price
        has_line_price = True
    return total if has_line_price and total > 0 else None


def _quote_delivery_date(quote: dict[str, Any], *, now: datetime) -> str | None:
    del now
    delivery_text = _str_or_none(quote.get("deliveryDate") or quote.get("expectedDate"))
    if delivery_text:
        parsed = _date_or_none(delivery_text)
        return parsed.isoformat() if parsed is not None else None
    return None


def _selected_supplier_payload(quote: dict[str, Any]) -> dict[str, Any]:
    supplier_id = _int_or_none(quote.get("partnerId") or quote.get("supplierId") or quote.get("externalSupplierId"))
    return {
        "supplierId": supplier_id,
        "partnerId": supplier_id,
        "externalSupplierId": supplier_id,
        "supplierCode": quote.get("supplierCode"),
        "supplierName": quote.get("supplierName"),
        "priorityIndex": 1,
        "source": "quote_award",
    }


def _erp_group_id_from_order(order: ProcurementPurchaseOrder) -> int | None:
    payload = _dict(order.payload)
    erp_payload = _dict(payload.get("erpPayload"))
    sources = [
        payload,
        _dict(payload.get("payload")),
        erp_payload,
        _dict(erp_payload.get("payload")),
        _dict(erp_payload.get("group")),
    ]
    for source in sources:
        value = _int_or_none(
            source.get("erpSplitGroupId")
            or source.get("erpGroupId")
            or source.get("groupId")
            or source.get("splitGroupId")
        )
        if value is not None:
            return value
    return _int_or_none(order.external_order_id)


def _erp_group_no_from_order(order: ProcurementPurchaseOrder) -> str | None:
    payload = _dict(order.payload)
    erp_payload = _dict(payload.get("erpPayload"))
    sources = [
        payload,
        _dict(payload.get("payload")),
        erp_payload,
        _dict(erp_payload.get("payload")),
        _dict(erp_payload.get("group")),
    ]
    for source in sources:
        value = _str_or_none(
            source.get("erpSplitGroupNo")
            or source.get("groupNo")
            or source.get("splitGroupNo")
        )
        if value:
            return value
    return None


def _quote_action_idempotency_key(
    order: ProcurementPurchaseOrder,
    quote_results: list[dict[str, Any]],
) -> str:
    fingerprint = hashlib.sha256(
        json.dumps(quote_results, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()[:16]
    return f"submit_quote_results|{order.id}|{fingerprint}"


def _award_action_idempotency_key(payload: dict[str, Any]) -> str:
    parts = [
        "award_supplier_acceptance",
        _str_or_none(payload.get("groupId")),
        _str_or_none(payload.get("supplierId") or payload.get("supplierCode")),
    ]
    return "|".join(item for item in parts if item)


async def _followup_task_for_assignment(
    session: AsyncSession,
    assignment_id: UUID,
) -> ProcurementFollowupTask | None:
    result = await session.execute(
        select(ProcurementFollowupTask).where(
            ProcurementFollowupTask.order_supplier_id == assignment_id,
            ProcurementFollowupTask.status.in_({"pending", "exception_pending_erp"}),
        )
    )
    return result.scalar_one_or_none()


def _followup_task_from_acceptance(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    now: datetime,
) -> ProcurementFollowupTask | None:
    reply = _dict(assignment.reply)
    delivery_text = _acceptance_delivery_text(order=order, assignment=assignment) or _str_or_none(
        reply.get("deliveryDate")
    )
    delivery_date = _date_or_none(delivery_text)
    if delivery_date is None:
        return None
    cadence = _followup_cadence_hours(delivery_date, now.date())
    due_at = now + timedelta(hours=cadence)
    return ProcurementFollowupTask(
        purchase_order_id=order.id,
        order_supplier_id=assignment.id,
        supplier_auth_user_id=assignment.supplier_auth_user_id,
        external_order_id=order.external_order_id,
        delivery_date=delivery_text,
        cadence_hours=cadence,
        due_at=due_at,
        next_poll_at=due_at,
        payload={
            "orderNo": order.order_no,
            "requestKey": order.request_key,
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "acceptedReply": reply,
        },
    )


def _followup_cadence_hours(delivery_date: date, today: date) -> int:
    days = (delivery_date - today).days
    if days <= 3:
        return 12
    if days <= 7:
        return 24
    return 48


def _close_assignment(
    assignment: ProcurementOrderSupplier,
    *,
    now: datetime,
    reason: str,
) -> None:
    assignment.status = "closed"
    assignment.closed_at = now
    assignment.closed_reason = reason
    assignment.payload = {
        **_dict(assignment.payload),
        "closedReason": reason,
        "closedAt": now.isoformat(),
    }


async def _close_related_decision_quote_orders(
    session: AsyncSession,
    *,
    payload: dict[str, Any],
    purchase_order: ProcurementPurchaseOrder,
    now: datetime,
) -> None:
    erp_payload = _dict(payload.get("payload"))
    group_id = _str_or_none(
        payload.get("groupId")
        or payload.get("decisionGroupId")
        or erp_payload.get("groupId")
        or erp_payload.get("decisionGroupId")
    )
    group_no = _str_or_none(
        payload.get("groupNo")
        or payload.get("decisionGroupNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("groupNo")
        or erp_payload.get("decisionGroupNo")
    )
    request_keys = {
        f"erp-decision-group:{value}:quote"
        for value in (group_id, group_no)
        if value
    }

    conditions = []
    if request_keys:
        conditions.append(ProcurementPurchaseOrder.request_key.in_(sorted(request_keys)))
    if group_id:
        conditions.append(ProcurementPurchaseOrder.external_order_id == group_id)
    if group_no:
        conditions.append(ProcurementPurchaseOrder.order_no == group_no)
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
        stale_order.status = "closed"
        stale_order.closed_at = now
        stale_order.closed_reason = "superseded_by_purchase_order"
        stale_order.quote_expires_at = None
        stale_order.payload = {
            **_dict(stale_order.payload),
            "closedReason": "superseded_by_purchase_order",
            "closedAt": now.isoformat(),
            "supersededBy": {
                "purchaseOrderId": str(purchase_order.id),
                "orderNo": purchase_order.order_no,
                "requestKey": purchase_order.request_key,
            },
        }
        for assignment in await _assignments_for_order(session, stale_order.id):
            _close_assignment(assignment, now=now, reason="superseded_by_purchase_order")


def _category_matches(supplier_category: str | None, requested_category: str) -> bool:
    requested_tokens = _category_tokens(requested_category)
    supplier_tokens = _category_tokens(supplier_category)
    if not requested_tokens or not supplier_tokens:
        return False
    return bool(requested_tokens & supplier_tokens)


def _category_tokens(value: str | None) -> set[str]:
    normalized = str(value or "").strip().lower()
    if not normalized:
        return set()
    raw_tokens = [
        token.strip()
        for token in re.split(r"[/／,，;；、\s]+", normalized)
        if token.strip()
    ]
    tokens = set(raw_tokens)
    if "钢料" in normalized or "钢材" in normalized:
        tokens.add("钢料")
    if "五金" in normalized:
        tokens.add("五金")
    return tokens


def _assignment_requires_price(assignment: ProcurementOrderSupplier) -> bool:
    payload = _dict(assignment.payload)
    return payload.get("requiresPrice") is not False


DELIVERY_FIELD_KEYS = (
    "deliveryDate",
    "delivery_date",
    "deliveryDueAt",
    "delivery_due_at",
    "expectedDate",
    "expected_date",
    "requiredDeliveryDate",
    "required_delivery_date",
    "deliveryDeadline",
    "delivery_deadline",
)


def _delivery_text_from_mapping(source: Any) -> str | None:
    payload = _dict(source)
    for key in DELIVERY_FIELD_KEYS:
        value = _str_or_none(payload.get(key))
        if value:
            return value
    return None


def _acceptance_delivery_text(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
) -> str | None:
    assignment_payload = _dict(assignment.payload)
    order_payload = _dict(order.payload)
    return (
        _delivery_text_from_mapping(assignment_payload)
        or _delivery_text_from_mapping(assignment_payload.get("awardPayload"))
        or _delivery_text_from_mapping(order_payload)
        or _delivery_text_from_mapping(order_payload.get("awardPayload"))
        or _delivery_text_from_mapping(order_payload.get("erpPayload"))
        or _delivery_text_from_mapping(order_payload.get("payload"))
        or _delivery_text_from_mapping(order_payload.get("acceptedSupplier"))
    )


def _supplier_reply_with_order_delivery(
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
) -> dict[str, Any]:
    normalized = dict(reply)
    normalized.pop("deliveryDays", None)
    delivery_date = _acceptance_delivery_text(order=order, assignment=assignment)
    if delivery_date:
        normalized["deliveryDate"] = delivery_date
    else:
        normalized.pop("deliveryDate", None)
    return normalized


def _reply_has_price(reply: dict[str, Any]) -> bool:
    if _float_or_none(reply.get("finalConfirmedPrice")) is not None:
        return True
    return any(
        _float_or_none(item.get("quotedPrice")) is not None
        for item in _list_dicts(reply.get("linePrices"))
    )

def _external_payload_has_price(payload: dict[str, Any]) -> bool:
    price_status = str(payload.get("priceStatus") or payload.get("price_status") or "").strip().lower()
    if price_status in {"priced", "has_price", "with_price", "fixed_price", "confirmed"}:
        return True
    if _float_or_none(payload.get("totalPrice") or payload.get("total_price")) is not None:
        return True
    for detail in _list_dicts(payload.get("details")):
        for key in (
            "price",
            "unitPrice",
            "unit_price",
            "quotedPrice",
            "quoted_price",
            "finalConfirmedPrice",
            "final_confirmed_price",
            "totalPrice",
            "total_price",
            "amount",
        ):
            price = _float_or_none(detail.get(key))
            if price is not None and price > 0:
                return True
    return False


def _purchase_stage_selected_suppliers(
    payload: dict[str, Any],
    suppliers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """采购单接单阶段必须以 ERP 实际下单供应商为准，不能继续使用候选轮转。"""

    actual_supplier_id = _int_or_none(
        _first_present(
            payload,
            "partnerId",
            "partner_id",
            "supplierId",
            "supplier_id",
            "externalSupplierId",
            "external_supplier_id",
            "selectedSupplierId",
            "selected_supplier_id",
            "recommendedSupplierId",
            "recommended_supplier_id",
        )
    )
    actual_supplier_code = _str_or_none(
        _first_present(payload, "supplierCode", "supplier_code", "partnerCode", "partner_code")
    )
    matched = [
        supplier
        for supplier in suppliers
        if _supplier_payload_matches_actual(
            supplier,
            supplier_id=actual_supplier_id,
            supplier_code=actual_supplier_code,
        )
    ]
    if matched:
        return matched[:1]
    if actual_supplier_id is not None or actual_supplier_code:
        supplier_name = _str_or_none(
            _first_present(
                payload,
                "partnerName",
                "partner_name",
                "supplierName",
                "supplier_name",
                "selectedSupplierName",
                "recommendedSupplierName",
            )
        )
        return [
            {
                "externalSupplierId": actual_supplier_id,
                "partnerId": actual_supplier_id,
                "supplierId": actual_supplier_id,
                "supplierCode": actual_supplier_code,
                "supplierName": supplier_name or actual_supplier_code or f"ERP供应商{actual_supplier_id}",
                "priorityIndex": 1,
            }
        ]
    if len(suppliers) == 1:
        return suppliers
    raise ValueError("采购订单接单派发缺少 ERP 实际供应商，不能使用候选供应商轮转。")


def _supplier_payload_matches_actual(
    supplier: dict[str, Any],
    *,
    supplier_id: int | None,
    supplier_code: str | None,
) -> bool:
    if supplier_id is not None:
        for key in ("partnerId", "partner_id", "externalSupplierId", "external_supplier_id", "supplierId", "supplier_id", "id"):
            if _int_or_none(supplier.get(key)) == supplier_id:
                return True
    if supplier_code:
        normalized_code = supplier_code.strip()
        for key in ("supplierCode", "supplier_code", "partnerCode", "partner_code", "code"):
            if _str_or_none(supplier.get(key)) == normalized_code:
                return True
    return False


def _assignment_payload_with_quote(
    payload: dict[str, Any] | None,
    *,
    reply: dict[str, Any],
    quoted_at: datetime,
) -> dict[str, Any]:
    next_payload = _dict(payload)
    next_payload["finalConfirmedPrice"] = reply.get("finalConfirmedPrice")
    next_payload["linePrices"] = _list_dicts(reply.get("linePrices"))
    next_payload["quotedAt"] = quoted_at.isoformat()
    next_payload["quote"] = {
        "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
        "linePrices": _list_dicts(reply.get("linePrices")),
        "deliveryDate": reply.get("deliveryDate"),
        "remark": reply.get("remark"),
        "quotedAt": quoted_at.isoformat(),
    }
    return next_payload


async def _apply_quote_reply_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
) -> None:
    payload = _dict(order.payload)
    quote_result = _quote_result_payload(assignment, reply, now)
    quote_results = _upsert_by_key(
        _list_dicts(payload.get("quoteResults")),
        key="orderSupplierId",
        value=str(assignment.id),
        item=quote_result,
    )
    payload["quoteResults"] = quote_results
    payload["detailsWithQuotes"] = _details_with_quotes(payload.get("details"), quote_results)
    payload["backendReturn"] = {
        "type": "quote_collected",
        "status": "pending_order_confirmation",
        "message": "供应商报价已回填，等待后端确认是否正式下单。",
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "updatedAt": now.isoformat(),
    }
    payload["backendDecision"] = {
        "type": "quote_collected",
        "status": "pending_order_confirmation",
        "decisionLogic": "blank",
        "updatedAt": now.isoformat(),
    }
    order.payload = payload
    order.status = "awaiting_backend_order"
    await session.flush()


async def _apply_acceptance_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
) -> None:
    settings = get_settings()
    payload = _dict(order.payload)
    payload["acceptedSupplier"] = {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "deliveryDate": reply.get("deliveryDate"),
        "acceptedAt": now.isoformat(),
    }
    payload["backendReturn"] = {
        "type": "supplier_order_accepted",
        "status": "accepted",
        "message": "供应商已确认接单。",
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "updatedAt": now.isoformat(),
    }
    order.payload = payload
    order.status = "accepted"

    siblings = await _assignments_for_order(session, order.id)
    for sibling in siblings:
        if sibling.id == assignment.id:
            continue
        if sibling.status in {"queued", "published"}:
            sibling.status = "closed"
            sibling.closed_at = now
            sibling.closed_reason = "accepted_by_other_supplier"
            sibling.payload = {
                **_dict(sibling.payload),
                "closedReason": "accepted_by_other_supplier",
                "closedAt": now.isoformat(),
            }
    await _queue_callback(
        session,
        event_type="supplier_order_accepted",
        aggregate_type="procurement_order_supplier",
        aggregate_id=str(assignment.id),
        callback_path=settings.procurement_callback_acceptance_path,
        payload={
            "eventType": "supplier_order_accepted",
            "requestKey": order.request_key,
            "externalOrderId": order.external_order_id,
            "erpOrderId": _erp_order_id_from_order(order),
            "dispatchId": _dispatch_id_from_assignment(assignment),
            "erpDispatchId": _dispatch_id_from_assignment(assignment),
            "purchaseOrderId": str(order.id),
            "orderSupplierId": str(assignment.id),
            "orderNo": order.order_no,
            "requestNo": order.request_no,
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "reply": reply,
            "acceptedAt": now.isoformat(),
        },
        now=now,
    )
    task = _followup_task_from_acceptance(order=order, assignment=assignment, now=now)
    if task is not None:
        session.add(task)
    await session.flush()


def _erp_order_id_from_order(order: ProcurementPurchaseOrder) -> int | None:
    payload = _dict(order.payload)
    for value in (
        payload.get("erpOrderId"),
        payload.get("purchaseOrderErpId"),
        order.external_order_id,
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


def _dispatch_id_from_assignment(assignment: ProcurementOrderSupplier) -> int | None:
    payload = _dict(assignment.payload)
    for value in (
        payload.get("dispatchId"),
        payload.get("erpDispatchId"),
        payload.get("orderSupplierId"),
    ):
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    return None


async def _apply_rejection_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    requires_price: bool,
    now: datetime,
) -> ProcurementOrderSupplier | None:
    if requires_price:
        await _apply_quote_rejection_to_order(
            session,
            order=order,
            assignment=assignment,
            now=now,
        )
        return None
    return await _apply_backend_decision_request_to_order(
        session,
        order=order,
        assignment=assignment,
        event_type="supplier_rejected",
        order_status="supplier_rejected_pending_backend_decision",
        message="供应商已拒单，等待后端判断继续询问当前供应商还是切到下一家。",
        now=now,
    )


async def _apply_quote_rejection_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    now: datetime,
) -> None:
    payload = _dict(order.payload)
    rejected = _upsert_by_key(
        _list_dicts(payload.get("rejectedQuoteSuppliers")),
        key="orderSupplierId",
        value=str(assignment.id),
        item={
            "orderSupplierId": str(assignment.id),
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "rejectedAt": now.isoformat(),
        },
    )
    payload["rejectedQuoteSuppliers"] = rejected
    if _list_dicts(payload.get("quoteResults")):
        order.status = "awaiting_backend_order"
    else:
        await session.flush()
        assignments = await _assignments_for_order(session, order.id)
        if any(item.status == "published" for item in assignments):
            order.status = "quote_collecting"
        else:
            order.status = "quote_rejected_pending_backend_decision"
            payload["backendDecision"] = {
                "type": "quote_all_rejected",
                "status": "pending",
                "decisionLogic": "blank",
                "message": "批量询价暂无可用报价，等待后端决定是否继续询价。",
                "updatedAt": now.isoformat(),
            }
    payload["backendReturn"] = {
        "type": "quote_supplier_rejected",
        "status": order.status,
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "updatedAt": now.isoformat(),
    }
    order.payload = payload
    await session.flush()


async def _apply_timeout_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    timeout_minutes: int,
    now: datetime,
) -> ProcurementOrderSupplier | None:
    return await _apply_backend_decision_request_to_order(
        session,
        order=order,
        assignment=assignment,
        event_type="supplier_reply_timeout",
        order_status="supplier_timeout_pending_backend_decision",
        message=f"供应商超过 {timeout_minutes} 分钟未回复，等待后端判断继续等待还是切到下一家。",
        now=now,
        timeout_minutes=timeout_minutes,
    )


async def _apply_backend_decision_request_to_order(
    session: AsyncSession,
    *,
    order: ProcurementPurchaseOrder,
    assignment: ProcurementOrderSupplier,
    event_type: str,
    order_status: str,
    message: str,
    now: datetime,
    timeout_minutes: int | None = None,
) -> ProcurementOrderSupplier | None:
    next_supplier = await _next_queued_supplier(session, order.id)
    settings = get_settings()
    payload = _dict(order.payload)
    payload["backendDecision"] = {
        "type": event_type,
        "status": (
            "next_supplier_published"
            if next_supplier is not None
            else "no_supplier_available"
        ),
        "decisionLogic": "auto_round_robin",
        "message": message,
        "currentSupplier": _supplier_candidate_payload(assignment),
        "nextSupplier": _supplier_candidate_payload(next_supplier)
        if next_supplier is not None
        else None,
        "timeoutMinutes": timeout_minutes,
        "updatedAt": now.isoformat(),
    }
    payload["backendReturn"] = {
        "type": event_type,
        "status": (
            "next_supplier_published"
            if next_supplier is not None
            else "no_supplier_accepted"
        ),
        "message": message,
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "nextSupplier": _supplier_candidate_payload(next_supplier)
        if next_supplier is not None
        else None,
        "updatedAt": now.isoformat(),
    }
    if event_type == "supplier_reply_timeout":
        assignment.status = "supplier_timeout_pending_backend_decision"
    assignment.replied_at = now
    assignment.payload = {
        **_dict(assignment.payload),
        "closedReason": event_type,
        "backendDecision": dict(payload["backendDecision"]),
    }
    await _queue_callback(
        session,
        event_type=event_type,
        aggregate_type="procurement_order_supplier",
        aggregate_id=str(assignment.id),
        callback_path=settings.procurement_callback_exception_path,
        payload={
            "eventType": event_type,
            "requestKey": order.request_key,
            "externalOrderId": order.external_order_id,
            "purchaseOrderId": str(order.id),
            "orderSupplierId": str(assignment.id),
            "orderNo": order.order_no,
            "supplierCode": assignment.supplier_code,
            "supplierName": assignment.supplier_name,
            "nextSupplier": _supplier_candidate_payload(next_supplier),
            "timeoutMinutes": timeout_minutes,
            "message": message,
            "createdAt": now.isoformat(),
        },
        now=now,
    )
    if next_supplier is not None:
        next_supplier.status = "published"
        next_supplier.published_at = now
        next_supplier.deadline_at = None
        next_supplier.payload = {
            **_dict(next_supplier.payload),
            "requiresPrice": False,
            "inquiryMode": "acceptance_only",
            "businessStage": "purchase",
            "deadlineAt": None,
            "publishedAfter": event_type,
            "previousSupplier": _supplier_candidate_payload(assignment),
        }
        order.status = "awaiting_supplier_acceptance"
        next_assignment = next_supplier
    else:
        await _queue_callback(
            session,
            event_type="no_supplier_accepted",
            aggregate_type="procurement_purchase_order",
            aggregate_id=str(order.id),
            callback_path=settings.procurement_callback_exception_path,
            payload={
                "eventType": "no_supplier_accepted",
                "requestKey": order.request_key,
                "externalOrderId": order.external_order_id,
                "purchaseOrderId": str(order.id),
                "orderNo": order.order_no,
                "lastSupplier": _supplier_candidate_payload(assignment),
                "createdAt": now.isoformat(),
            },
            now=now,
        )
        order.status = "no_supplier_accepted"
        order.closed_at = now
        order.closed_reason = "no_supplier_accepted"
        next_assignment = None
    order.payload = payload
    await session.flush()
    return next_assignment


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


def _supplier_identity_conditions(
    *,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> list[Any]:
    conditions: list[Any] = []
    if supplier_external_id is not None:
        conditions.append(ProcurementSupplier.external_supplier_id == supplier_external_id)
    if supplier_code:
        conditions.append(ProcurementOrderSupplier.supplier_code == supplier_code)
    return conditions


async def _assignment_matches_supplier_identity(
    session: AsyncSession,
    assignment: ProcurementOrderSupplier,
    *,
    auth_user_id: str | UUID | None = None,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> bool:
    if auth_user_id is not None and assignment.supplier_auth_user_id == UUID(str(auth_user_id)):
        return True
    if supplier_code and assignment.supplier_code == supplier_code:
        return True
    if supplier_external_id is None:
        return False
    supplier = await session.get(ProcurementSupplier, assignment.supplier_id)
    return supplier is not None and supplier.external_supplier_id == supplier_external_id


async def _next_queued_supplier(
    session: AsyncSession,
    order_id: UUID,
) -> ProcurementOrderSupplier | None:
    result = await session.execute(
        select(ProcurementOrderSupplier).where(
            ProcurementOrderSupplier.purchase_order_id == order_id,
            ProcurementOrderSupplier.status == "queued",
        )
    )
    queued = list(result.scalars().all())
    if not queued:
        return None
    queued.sort(
        key=lambda item: (
            _int_or_none(_dict(item.payload).get("supplierPriorityIndex")) or 10_000,
            item.created_at or datetime.min.replace(tzinfo=UTC),
        )
    )
    return queued[0]


def _quote_result_payload(
    assignment: ProcurementOrderSupplier,
    reply: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    return {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "finalConfirmedPrice": reply.get("finalConfirmedPrice"),
        "linePrices": _list_dicts(reply.get("linePrices")),
        "deliveryDate": reply.get("deliveryDate"),
        "remark": reply.get("remark"),
        "quotedAt": now.isoformat(),
    }


def _details_with_quotes(
    details: Any,
    quote_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if not isinstance(details, list):
        return []
    quoted_details = []
    for index, detail in enumerate(details, start=1):
        item = _dict(detail)
        item["supplierQuotes"] = [
            {
                "supplierCode": quote.get("supplierCode"),
                "supplierName": quote.get("supplierName"),
                "quotedPrice": line.get("quotedPrice"),
            }
            for quote in quote_results
            for line in _list_dicts(quote.get("linePrices"))
            if _int_or_none(line.get("detailIndex")) == index
        ]
        quoted_details.append(item)
    return quoted_details


def _supplier_candidate_payload(
    assignment: ProcurementOrderSupplier | None,
) -> dict[str, Any] | None:
    if assignment is None:
        return None
    return {
        "orderSupplierId": str(assignment.id),
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        "supplierPriorityIndex": _dict(assignment.payload).get("supplierPriorityIndex"),
        "status": assignment.status,
    }


def _upsert_by_key(
    items: list[dict[str, Any]],
    *,
    key: str,
    value: str,
    item: dict[str, Any],
) -> list[dict[str, Any]]:
    next_items = []
    replaced = False
    for current in items:
        if str(current.get(key)) == value:
            next_items.append(item)
            replaced = True
        else:
            next_items.append(current)
    if not replaced:
        next_items.append(item)
    return next_items


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _first_present(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _supplier_exception_payload(
    payload: dict[str, Any],
    *,
    assignment: ProcurementOrderSupplier | None = None,
    order: ProcurementPurchaseOrder | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    source = _dict(payload)
    occurred_at = _str_or_none(
        _first_present(source, "occurredAt", "occurred_at", "reportedAt", "reported_at")
    ) or (now.isoformat() if now is not None else None)
    exception_type = (
        _str_or_none(_first_present(source, "exceptionType", "exception_type", "type"))
        or "delay"
    )
    reason = (
        _str_or_none(_first_present(source, "reason", "remark", "description", "message"))
        or exception_type
    )
    part_name = _str_or_none(
        _first_present(
            source,
            "partName",
            "part_name",
            "affectedMaterial",
            "affected_material",
            "materialName",
            "material_name",
            "partNo",
            "part_no",
        )
    )
    requested_delivery_date = _str_or_none(
        _first_present(
            source,
            "requestedDeliveryDate",
            "requested_delivery_date",
            "deliveryDate",
            "delivery_date",
            "expectedDeliveryDate",
            "expected_delivery_date",
        )
    )
    affected_material = _str_or_none(
        _first_present(
            source,
            "affectedMaterial",
            "affected_material",
            "materialName",
            "material_name",
            "partName",
            "part_name",
        )
    )
    supplier_name = _str_or_none(
        _first_present(source, "supplierName", "supplier_name")
    ) or (assignment.supplier_name if assignment is not None else None)
    order_no = _str_or_none(
        _first_present(
            source,
            "orderNo",
            "order_no",
            "purchaseOrderNo",
            "purchase_order_no",
            "relatedDocNo",
            "related_doc_no",
        )
    ) or (order.order_no if order is not None else None)
    normalized = {
        **source,
        "exceptionType": exception_type,
        "partName": part_name,
        "reason": reason,
        "requestedDeliveryDate": requested_delivery_date,
        "extraDays": _str_or_none(_first_present(source, "extraDays", "extra_days")),
        "severity": _str_or_none(
            _first_present(source, "severity", "level", "riskLevel", "risk_level")
        ),
        "level": _str_or_none(
            _first_present(source, "level", "severity", "riskLevel", "risk_level")
        ),
        "affectedMaterial": affected_material,
        "affectedMaterialNo": _str_or_none(
            _first_present(source, "affectedMaterialNo", "affected_material_no", "materialNo", "material_no")
        ),
        "affectedQty": _first_present(
            source, "affectedQty", "affected_qty", "quantity", "qty"
        ),
        "unit": _str_or_none(_first_present(source, "unit", "uom")),
        "orderNo": order_no,
        "requestKey": order.request_key if order is not None else _str_or_none(source.get("requestKey")),
        "requestNo": _str_or_none(_first_present(source, "requestNo", "request_no"))
        or (order.request_no if order is not None else None),
        "supplierCode": _str_or_none(_first_present(source, "supplierCode", "supplier_code"))
        or (assignment.supplier_code if assignment is not None else None),
        "supplierName": supplier_name,
        "deliveryDate": _str_or_none(
            _first_present(source, "deliveryDate", "delivery_date")
        )
        or requested_delivery_date,
        "occurredAt": occurred_at,
        "expectedRecoveryAt": _str_or_none(
            _first_present(source, "expectedRecoveryAt", "expected_recovery_at")
        ),
        "remark": _str_or_none(
            _first_present(source, "remark", "description", "message")
        ),
    }
    if "type" not in normalized:
        normalized["type"] = exception_type
    return {
        key: value
        for key, value in normalized.items()
        if value not in (None, "")
    }


def _supplier_exception_flat_fields(payload: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "exceptionId",
        "exceptionType",
        "type",
        "partName",
        "reason",
        "requestedDeliveryDate",
        "extraDays",
        "severity",
        "level",
        "affectedMaterial",
        "affectedMaterialNo",
        "affectedQty",
        "unit",
        "orderNo",
        "requestKey",
        "requestNo",
        "supplierCode",
        "supplierName",
        "deliveryDate",
        "occurredAt",
        "expectedRecoveryAt",
        "remark",
    )
    return {
        key: payload.get(key)
        for key in keys
        if payload.get(key) not in (None, "")
    }


def _supplier_exception_callback_payload(
    *,
    event_type: str,
    assignment: ProcurementOrderSupplier,
    order: ProcurementPurchaseOrder,
    exception: ProcurementOrderException,
    exception_payload: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    flat_fields = _supplier_exception_flat_fields(exception_payload)
    exception_object = {
        **exception_payload,
        "id": str(exception.id),
        "exceptionId": str(exception.id),
        "createdAt": now.isoformat(),
    }
    return {
        "eventType": event_type,
        "orderSupplierId": str(assignment.id),
        "purchaseOrderId": str(order.id),
        "externalOrderId": order.external_order_id,
        "requestKey": order.request_key,
        "requestNo": order.request_no,
        "orderNo": order.order_no,
        "supplierCode": assignment.supplier_code,
        "supplierName": assignment.supplier_name,
        **flat_fields,
        "exception": exception_object,
        "createdAt": now.isoformat(),
    }


async def _attach_erp_purchase_order_snapshots(
    orders: list[dict[str, Any]],
    *,
    erp_token: str | None,
    settings: Settings | None,
) -> None:
    runtime_settings = settings or get_settings()
    base_url = (runtime_settings.procurement_base_url or "").strip()
    token = (erp_token or "").strip()
    if not orders:
        return

    client = (
        ProcurementApiClient(
            base_url,
            token=token,
            timeout=runtime_settings.procurement_callback_timeout_seconds,
        )
        if base_url and token
        else None
    )
    for order_payload in orders:
        request = _erp_order_snapshot_request(order_payload) if client is not None else None
        if request is not None and client is not None:
            try:
                response = await asyncio.to_thread(client.query_procurement, request)
            except (ProcurementApiError, ValueError, httpx.HTTPError):
                response = {}
            erp_order = _first_erp_order(response)
            if erp_order:
                _merge_erp_purchase_order_snapshot(order_payload, erp_order)
            await _attach_erp_supplier_delivery_metrics(order_payload, client)
        await _attach_erp_supplier_delivery_metrics_from_database(order_payload, runtime_settings)


def _erp_order_snapshot_request(order_payload: dict[str, Any]) -> dict[str, Any] | None:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
    filters: dict[str, Any] = {}
    order_no = _str_or_none(
        order_payload.get("orderNo")
        or payload.get("orderNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("orderNo")
        or erp_payload.get("externalOrderNo")
    )
    if order_no:
        filters["orderNo"] = order_no
    else:
        external_order_id = _int_or_none(
            erp_payload.get("orderId")
            or erp_payload.get("id")
            or order_payload.get("externalOrderId")
            or payload.get("externalOrderId")
        )
        if external_order_id is not None:
            filters["orderId"] = external_order_id
        else:
            request_no = _str_or_none(
                order_payload.get("requestNo")
                or payload.get("requestNo")
                or erp_payload.get("requestNo")
            )
            if request_no:
                filters["keyword"] = request_no
    if not filters:
        return None
    display = filters.get("orderNo") or filters.get("orderId") or filters.get("keyword")
    return {
        "intent": "order_detail",
        "scope": "current_user",
        "question": f"同步采购订单真实发货和入库进度：{display}",
        "filters": filters,
        "pageNum": 1,
        "pageSize": 1,
        "readOnly": True,
    }


def _first_erp_order(response: dict[str, Any]) -> dict[str, Any] | None:
    sources = [response, _dict(response.get("data"))]
    for source in sources:
        direct = _dict(source.get("order") or source.get("purchaseOrder"))
        if direct:
            return direct
        orders = _list_dicts(source.get("orders") or source.get("rows") or source.get("items"))
        if orders:
            return orders[0]
    return None


def _merge_erp_purchase_order_snapshot(
    order_payload: dict[str, Any],
    erp_order: dict[str, Any],
) -> None:
    payload = _dict(order_payload.get("payload"))
    existing_erp_payload = _dict(payload.get("erpPayload"))
    snapshot = dict(erp_order)
    payload["erpPayload"] = {
        **existing_erp_payload,
        **snapshot,
        "progressSnapshot": snapshot,
    }
    payload["erpProgress"] = snapshot
    order_payload["payload"] = payload
    order_payload["erpProgress"] = snapshot


async def _attach_erp_supplier_delivery_metrics(
    order_payload: dict[str, Any],
    client: ProcurementApiClient,
) -> None:
    payload = _dict(order_payload.get("payload"))
    details = _list_dicts(payload.get("details"))
    if not details:
        return

    material_keys = {_delivery_metric_material_key(detail) for detail in details}
    material_keys.discard(None)
    if not material_keys:
        return

    partner_ids = _supplier_partner_ids_from_order_payload(order_payload)
    if not partner_ids:
        return

    delivery_details: list[dict[str, Any]] = []
    for partner_id in partner_ids:
        try:
            list_payload = await asyncio.to_thread(
                client.list_purchase_supplier_deliveries,
                partnerId=partner_id,
                pageNum=1,
                pageSize=50,
            )
        except (ProcurementApiError, ValueError, httpx.HTTPError):
            continue
        for row in _erp_page_rows(list_payload):
            delivery_id = _int_or_none(row.get("id"))
            if delivery_id is None:
                continue
            try:
                detail_payload = await asyncio.to_thread(client.get_purchase_supplier_delivery, delivery_id)
            except (ProcurementApiError, ValueError, httpx.HTTPError):
                continue
            delivery = _first_erp_data_object(detail_payload)
            candidate_details = _list_dicts(delivery.get("detailList") or delivery.get("detail_list"))
            if any(_delivery_metric_material_key(item) in material_keys for item in candidate_details):
                delivery_details.extend(candidate_details)

    if not delivery_details:
        return

    delivered_by_key: dict[str, float] = {}
    arrived_by_key: dict[str, float] = {}
    inbound_by_key: dict[str, float] = {}
    for item in delivery_details:
        key = _delivery_metric_material_key(item)
        if not key:
            continue
        returned = _float_or_none(item.get("returnQty") or item.get("return_qty")) or 0.0
        delivered = max((_float_or_none(item.get("deliveryQty") or item.get("delivery_qty")) or 0.0) - returned, 0.0)
        arrived = _float_or_none(item.get("arrivalConfirmedQty") or item.get("arrival_confirmed_qty")) or 0.0
        received = _float_or_none(item.get("receivedQty") or item.get("received_qty")) or 0.0
        delivered_by_key[key] = round(delivered_by_key.get(key, 0.0) + delivered, 3)
        arrived_by_key[key] = round(arrived_by_key.get(key, 0.0) + arrived, 3)
        inbound_by_key[key] = round(inbound_by_key.get(key, 0.0) + received, 3)

    payload["details"] = _merge_delivery_metrics_into_details(
        details,
        delivered_by_key=delivered_by_key,
        arrived_by_key=arrived_by_key,
        inbound_by_key=inbound_by_key,
    )
    order_payload["payload"] = payload


def _supplier_partner_ids_from_order_payload(order_payload: dict[str, Any]) -> list[int]:
    ids: list[int] = []
    assignments = _list_dicts(order_payload.get("assignments"))
    preferred_statuses = {
        "accepted",
        "published",
        "exception_reported",
        "delivery_created",
        "shipping",
        "delivering",
    }
    preferred_assignments = [
        assignment
        for assignment in assignments
        if (_str_or_none(assignment.get("status")) or "").strip().lower() in preferred_statuses
    ]
    for assignment in preferred_assignments or assignments:
        payload = _dict(assignment.get("payload"))
        supplier_payload = _dict(payload.get("supplier"))
        candidates = [
            assignment.get("partnerId"),
            assignment.get("externalSupplierId"),
            payload.get("partnerId"),
            payload.get("externalSupplierId"),
            payload.get("supplierId"),
            supplier_payload.get("partnerId"),
            supplier_payload.get("externalSupplierId"),
            supplier_payload.get("supplierId"),
        ]
        supplier_code = _str_or_none(assignment.get("supplierCode") or payload.get("supplierCode"))
        if supplier_code and supplier_code.upper().startswith("ERP-"):
            candidates.append(supplier_code[4:])
        for value in candidates:
            partner_id = _int_or_none(value)
            if partner_id is not None and partner_id not in ids:
                ids.append(partner_id)
    return ids


def _delivery_metric_material_key(row: dict[str, Any]) -> str | None:
    material_no = _str_or_none(
        row.get("materialNo")
        or row.get("material_no")
        or row.get("partNo")
        or row.get("part_no")
        or row.get("specification")
    )
    if not material_no:
        return None
    mold_no = _str_or_none(row.get("moldNo") or row.get("mold_no")) or ""
    return f"{material_no.strip()}|{mold_no.strip()}".lower()


def _erp_page_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _list_dicts(payload.get("rows") or payload.get("items"))
    data = _dict(payload.get("data"))
    if not rows:
        rows = _list_dicts(data.get("rows") or data.get("items"))
    return rows


def _first_erp_data_object(payload: dict[str, Any]) -> dict[str, Any]:
    data = _dict(payload.get("data"))
    return data or _dict(payload.get("delivery")) or payload


async def _attach_erp_supplier_delivery_metrics_from_database(
    order_payload: dict[str, Any],
    settings: Settings,
) -> None:
    payload = _dict(order_payload.get("payload"))
    erp_payload = _dict(payload.get("erpPayload"))
    details = _list_dicts(payload.get("details"))
    if not details or not settings.erp_db_host.strip():
        return

    partner_ids = _supplier_partner_ids_from_order_payload(order_payload)
    if not partner_ids:
        return
    material_keys = {_delivery_metric_material_key(detail) for detail in details}
    material_keys.discard(None)
    if not material_keys:
        return
    order_no = _str_or_none(
        order_payload.get("orderNo")
        or payload.get("orderNo")
        or payload.get("externalOrderNo")
        or erp_payload.get("orderNo")
        or erp_payload.get("externalOrderNo")
    )
    erp_order_id = _int_or_none(
        erp_payload.get("orderId")
        or erp_payload.get("id")
        or order_payload.get("externalOrderId")
        or payload.get("externalOrderId")
    )
    mold_nos = sorted(
        {
            mold_no
            for detail in details
            if (mold_no := _str_or_none(detail.get("moldNo") or detail.get("mold_no")))
        }
    )

    conn: asyncpg.Connection | None = None
    try:
        conn = await asyncpg.connect(
            host=settings.erp_db_host,
            port=settings.erp_db_port,
            user=settings.erp_db_username,
            password=settings.erp_db_password,
            database=settings.erp_db_database,
            timeout=5.0,
        )
        rows = await conn.fetch(
            """
            WITH candidate_orders AS (
                SELECT
                    po.id AS order_id,
                    MAX(CASE WHEN $4::text <> '' AND po.order_no = $4::text THEN 1 ELSE 0 END) AS order_no_matched,
                    MAX(CASE WHEN $5::bigint IS NOT NULL AND po.id = $5::bigint THEN 1 ELSE 0 END) AS order_id_matched,
                    COUNT(DISTINCT (
                        lower(trim(coalesce(pod.material_no, pod.specification, ''))) ||
                        '|' ||
                        lower(trim(coalesce(pod.mold_no, '')))
                    )) AS matched_count,
                    MAX(po.created_at) AS latest_created_at
                FROM purchase_order po
                JOIN purchase_order_detail pod ON pod.order_id = po.id
                WHERE po.partner_id = ANY($1::bigint[])
                  AND coalesce(po.is_deleted, 0) = 0
                  AND (
                    ($4::text <> '' AND po.order_no = $4::text)
                    OR ($5::bigint IS NOT NULL AND po.id = $5::bigint)
                    OR (
                      cardinality($2::text[]) = 0
                      OR po.mold_no = ANY($2::text[])
                      OR pod.mold_no = ANY($2::text[])
                    )
                  )
                  AND (
                    lower(trim(coalesce(pod.material_no, pod.specification, ''))) ||
                    '|' ||
                    lower(trim(coalesce(pod.mold_no, '')))
                  ) = ANY($3::text[])
                GROUP BY po.id
                ORDER BY order_no_matched DESC, order_id_matched DESC, matched_count DESC, latest_created_at DESC
                LIMIT 1
            )
            SELECT
                lower(trim(coalesce(psdd.material_no, pod.material_no, pod.specification, ''))) ||
                '|' ||
                lower(trim(coalesce(psdd.mold_no, pod.mold_no, ''))) AS material_key,
                SUM(GREATEST(coalesce(psdd.delivery_qty, 0) - coalesce(psdd.return_qty, 0), 0)) AS delivered,
                SUM(coalesce(psdd.arrival_confirmed_qty, 0)) AS arrived,
                SUM(coalesce(psdd.received_qty, 0)) AS received
            FROM candidate_orders co
            JOIN purchase_order_detail pod ON pod.order_id = co.order_id
            JOIN purchase_supplier_delivery_detail psdd ON psdd.purchase_order_detail_id = pod.id
            JOIN purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
            WHERE coalesce(psd.is_deleted, 0) = 0
              AND psd.partner_id = ANY($1::bigint[])
              AND (
                lower(trim(coalesce(psdd.material_no, pod.material_no, pod.specification, ''))) ||
                '|' ||
                lower(trim(coalesce(psdd.mold_no, pod.mold_no, '')))
              ) = ANY($3::text[])
            GROUP BY material_key
            """,
            partner_ids,
            mold_nos,
            sorted(material_keys),
            order_no or "",
            erp_order_id,
        )
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return
    finally:
        if conn is not None:
            await conn.close()

    if not rows:
        return
    delivered_by_key: dict[str, float] = {}
    arrived_by_key: dict[str, float] = {}
    inbound_by_key: dict[str, float] = {}
    for row in rows:
        key = _str_or_none(row["material_key"])
        if not key:
            continue
        delivered_by_key[key] = _float_or_none(row["delivered"]) or 0.0
        arrived_by_key[key] = _float_or_none(row["arrived"]) or 0.0
        inbound_by_key[key] = _float_or_none(row["received"]) or 0.0

    payload["details"] = _merge_delivery_metrics_into_details(
        details,
        delivered_by_key=delivered_by_key,
        arrived_by_key=arrived_by_key,
        inbound_by_key=inbound_by_key,
    )
    order_payload["payload"] = payload


def _merge_delivery_metrics_into_details(
    details: list[dict[str, Any]],
    *,
    delivered_by_key: dict[str, float],
    arrived_by_key: dict[str, float],
    inbound_by_key: dict[str, float],
) -> list[dict[str, Any]]:
    merged_details: list[dict[str, Any]] = []
    for detail in details:
        key = _delivery_metric_material_key(detail)
        if key and key in delivered_by_key:
            delivered_quantity = delivered_by_key.get(key, 0.0)
            arrived_quantity = arrived_by_key.get(key, 0.0)
            received_quantity = inbound_by_key.get(key, 0.0)
            total_quantity = _float_or_none(
                detail.get("quantity")
                or detail.get("qty")
                or detail.get("totalQuantity")
                or detail.get("total_quantity")
                or detail.get("orderQuantity")
                or detail.get("order_quantity")
            )
            delivery_status = "delivered"
            delivery_status_label = "已发货，待到货"
            if total_quantity is not None and delivered_quantity < total_quantity:
                delivery_status = "partial_delivery"
                delivery_status_label = f"部分发货 {delivered_quantity:g}/{total_quantity:g}，待到货"
            merged_details.append(
                {
                    **detail,
                    "supplierDeliveryQuantity": delivered_quantity,
                    "supplierDeliveredQuantity": delivered_quantity,
                    "deliveryQuantity": delivered_quantity,
                    "deliveryQty": delivered_quantity,
                    "deliveryStatus": delivery_status,
                    "deliveryStatusLabel": delivery_status_label,
                    "shipmentStatus": delivery_status,
                    "shipmentStatusLabel": delivery_status_label,
                    "arrivalConfirmedQuantity": arrived_quantity,
                    "receivedQuantity": received_quantity,
                }
            )
        else:
            merged_details.append(detail)
    return merged_details


def supplier_payload(row: ProcurementSupplier) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "externalSupplierId": row.external_supplier_id,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "category": row.category,
        "region": row.region,
        "contactName": row.contact_name,
        "contactPhone": row.contact_phone,
        "supplierRank": row.supplier_rank,
        "paymentTerms": row.payment_terms,
        "authUserId": str(row.auth_user_id) if row.auth_user_id else None,
        "isActive": row.is_active,
        "status": row.status,
        "remark": row.remark,
        "metadata": row.metadata_,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "updatedAt": row.updated_at.isoformat() if row.updated_at else None,
    }


def _json_object_payload(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return value if isinstance(value, dict) else {}


def purchase_order_payload(row: ProcurementPurchaseOrder | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "id": str(row.id),
        "sourceSessionId": str(row.source_session_id) if row.source_session_id else None,
        "buyerUserId": str(row.buyer_user_id),
        "requestKey": row.request_key,
        "externalOrderId": row.external_order_id,
        "orderNo": row.order_no,
        "requestNo": row.request_no,
        "orderType": row.order_type,
        "priceStatus": row.price_status,
        "businessStage": row.business_stage,
        "status": row.status,
        "sourceFileId": row.source_file_id,
        "sourceFilename": row.source_filename,
        "payload": _json_object_payload(row.payload),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "quoteExpiresAt": row.quote_expires_at.isoformat() if row.quote_expires_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def order_supplier_payload(
    row: ProcurementOrderSupplier,
    order: ProcurementPurchaseOrder | None,
) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "purchaseOrderId": str(row.purchase_order_id),
        "supplierId": str(row.supplier_id),
        "supplierAuthUserId": str(row.supplier_auth_user_id)
        if row.supplier_auth_user_id
        else None,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "priorityIndex": row.priority_index,
        "status": row.status,
        "payload": _json_object_payload(row.payload),
        "reply": _json_object_payload(row.reply) if row.reply is not None else None,
        "order": purchase_order_payload(order),
        "publishedAt": row.published_at.isoformat() if row.published_at else None,
        "deadlineAt": row.deadline_at.isoformat() if row.deadline_at else None,
        "submittedAt": row.submitted_at.isoformat() if row.submitted_at else None,
        "repliedAt": row.replied_at.isoformat() if row.replied_at else None,
        "closedAt": row.closed_at.isoformat() if row.closed_at else None,
        "closedReason": row.closed_reason,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def order_exception_payload(row: ProcurementOrderException) -> dict[str, Any]:
    payload = _json_object_payload(row.payload)
    flat_fields = _supplier_exception_flat_fields(payload)
    return {
        "id": str(row.id),
        "orderSupplierId": str(row.order_supplier_id),
        "supplierAuthUserId": str(row.supplier_auth_user_id)
        if row.supplier_auth_user_id
        else None,
        "exceptionType": row.exception_type,
        "partName": row.part_name,
        "reason": row.reason,
        "requestedDeliveryDate": row.requested_delivery_date,
        "extraDays": row.extra_days,
        **flat_fields,
        "status": row.status,
        "payload": payload,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


def parse_purchase_order_file(file_path: Path) -> ParsedPurchaseOrder:
    rows = _sheet_rows(file_path)
    title = _joined_row_text(rows[:3])
    header_index = _find_header_index(rows, {"名称", "规格", "数量"})
    if header_index is None:
        raise ValueError("采购单文件未找到明细表头。")

    headers = [_normalize_header(cell) for cell in rows[header_index]]
    details = []
    price_values: list[float] = []
    for row in rows[header_index + 1 :]:
        item = _purchase_detail_from_row(headers, row)
        if not item:
            continue
        price = _float_or_none(item.get("price"))
        if price is not None and price > 0:
            price_values.append(price)
        details.append(item)

    if not details:
        raise ValueError("采购单文件没有可发布的明细行。")

    has_price = bool(price_values)
    total_price = round(sum(price_values), 4) if price_values else None
    order_no = _title_value(title, "拆单组号") or file_path.stem
    return ParsedPurchaseOrder(
        order_no=order_no,
        request_no=_title_value(title, "来源申请"),
        order_type=_title_value(title, "单据类型"),
        price_status=_title_value(title, "价格状态"),
        has_price=has_price,
        total_price=total_price,
        details=details,
        title=title,
    )


def parse_supplier_rows(file_path: Path) -> list[dict[str, Any]]:
    rows = _sheet_rows(file_path)
    header_index = _find_header_index(rows, {"供应商编码", "供应商名称"})
    if header_index is None:
        raise ValueError("供应商文件未找到供应商编码/供应商名称表头。")
    headers = [_normalize_header(cell) for cell in rows[header_index]]
    suppliers = []
    for row in rows[header_index + 1 :]:
        raw = _row_dict(headers, row)
        code = _first(raw, "供应商编码", "编码", "suppliercode")
        name = _first(raw, "供应商名称", "名称", "suppliername")
        if not code or not name:
            continue
        status = str(_first(raw, "状态", "status") or "启用")
        suppliers.append(
            {
                "external_supplier_id": _int_or_none(_first(raw, "id")),
                "supplier_code": str(code).strip(),
                "supplier_name": str(name).strip(),
                "category": _str_or_none(_first(raw, "品类", "category")),
                "region": _str_or_none(_first(raw, "区域", "region")),
                "contact_name": _str_or_none(_first(raw, "联系人", "contact")),
                "contact_phone": _str_or_none(_first(raw, "电话", "phone")),
                "supplier_rank": _int_or_none(_first(raw, "优先级", "rank")),
                "payment_terms": _str_or_none(_first(raw, "付款条件", "paymentterms")),
                "is_active": status not in {"停用", "禁用", "disabled", "inactive"},
                "status": "active" if status in {"启用", "active", "enabled"} else status,
                "remark": _str_or_none(_first(raw, "备注", "remark")),
                "metadata_": {"source": file_path.name},
            }
        )
    return suppliers


def _assignment_payload(
    parsed: ParsedPurchaseOrder,
    supplier: ProcurementSupplier,
    order_id: UUID,
) -> dict[str, Any]:
    requires_price = not parsed.has_price
    question = (
        "采购单已包含价格，请核对订单交期后确认是否接单。"
        if not requires_price
        else "采购单未包含价格，请补充报价并确认是否接单，交期按订单要求执行。"
    )
    return {
        "purchaseOrderId": str(order_id),
        "orderNo": parsed.order_no,
        "requestNo": parsed.request_no,
        "orderType": parsed.order_type,
        "priceStatus": parsed.price_status,
        "requiresPrice": requires_price,
        "inquiryMode": "quote_required" if requires_price else "acceptance_only",
        "totalPrice": parsed.total_price,
        "supplier": {
            "supplierId": str(supplier.id),
            "supplierCode": supplier.supplier_code,
            "supplierName": supplier.supplier_name,
        },
        "details": parsed.details,
        "question": question,
    }


def _supplier_fields(payload: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    mapping = {
        "externalSupplierId": "external_supplier_id",
        "supplierCode": "supplier_code",
        "supplierName": "supplier_name",
        "category": "category",
        "region": "region",
        "contactName": "contact_name",
        "contactPhone": "contact_phone",
        "supplierRank": "supplier_rank",
        "paymentTerms": "payment_terms",
        "authUserId": "auth_user_id",
        "isActive": "is_active",
        "status": "status",
        "remark": "remark",
    }
    fields: dict[str, Any] = {}
    for source_key, target_key in mapping.items():
        if source_key not in payload:
            continue
        value = payload[source_key]
        if value in ("", None) and target_key not in {"auth_user_id", "remark"}:
            if partial:
                continue
            value = None
        if target_key == "auth_user_id":
            fields[target_key] = UUID(str(value)) if value not in (None, "") else None
        elif target_key in {"external_supplier_id", "supplier_rank"}:
            fields[target_key] = _int_or_none(value)
        elif target_key == "is_active":
            fields[target_key] = bool(value)
        else:
            fields[target_key] = _str_or_none(value)
    if not partial:
        if not fields.get("supplier_code") or not fields.get("supplier_name"):
            raise ValueError("供应商编码和供应商名称不能为空。")
        fields.setdefault("status", "active")
        fields.setdefault("is_active", True)
        fields.setdefault("metadata_", {})
    return fields


def _sheet_rows(file_path: Path) -> list[list[Any]]:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            return [list(row) for row in csv.reader(file)]
    if suffix in {".xlsx", ".xlsm"}:
        return _xlsx_rows(file_path)
    raise ValueError(f"不支持的采购文件格式：{suffix}")


def _xlsx_rows(file_path: Path) -> list[list[Any]]:
    with zipfile.ZipFile(file_path) as archive:
        shared_strings = _shared_strings(archive)
        sheet_path = _first_sheet_path(archive)
        root = ET.fromstring(archive.read(sheet_path))
    rows: list[list[Any]] = []
    for row_element in root.findall(".//a:sheetData/a:row", XLSX_NS):
        values: list[Any] = []
        for cell in row_element.findall("a:c", XLSX_NS):
            index = _cell_column_index(cell.attrib.get("r", ""))
            while len(values) <= index:
                values.append(None)
            values[index] = _cell_value(cell, shared_strings)
        while values and values[-1] is None:
            values.pop()
        rows.append(values)
    return rows


def _shared_strings(archive: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values = []
    for item in root.findall("a:si", XLSX_NS):
        values.append("".join(text.text or "" for text in item.findall(".//a:t", XLSX_NS)))
    return values


def _first_sheet_path(archive: zipfile.ZipFile) -> str:
    if "xl/workbook.xml" not in archive.namelist():
        return "xl/worksheets/sheet1.xml"
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    first_sheet = workbook.find(".//a:sheets/a:sheet", XLSX_NS)
    relationship_id = (
        first_sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        if first_sheet is not None
        else None
    )
    if not relationship_id or "xl/_rels/workbook.xml.rels" not in archive.namelist():
        return "xl/worksheets/sheet1.xml"
    rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for rel in rels.findall("r:Relationship", RELS_NS):
        if rel.attrib.get("Id") == relationship_id:
            target = rel.attrib.get("Target") or "worksheets/sheet1.xml"
            target = target.lstrip("/")
            return target if target.startswith("xl/") else f"xl/{target}"
    return "xl/worksheets/sheet1.xml"


def _cell_column_index(reference: str) -> int:
    letters = "".join(char for char in reference if char.isalpha()).upper()
    if not letters:
        return 0
    value = 0
    for char in letters:
        value = value * 26 + (ord(char) - ord("A") + 1)
    return value - 1


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> Any:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(text.text or "" for text in cell.findall(".//a:t", XLSX_NS))
    raw = cell.findtext("a:v", default="", namespaces=XLSX_NS)
    if raw == "":
        return None
    if cell_type == "s":
        index = _int_or_none(raw)
        return shared_strings[index] if index is not None and index < len(shared_strings) else raw
    if cell_type == "str":
        return raw
    return _coerce_number(raw)


def _coerce_number(value: str) -> Any:
    try:
        parsed = float(value)
    except ValueError:
        return value
    return int(parsed) if parsed.is_integer() else parsed


def _find_header_index(rows: list[list[Any]], required: set[str]) -> int | None:
    for index, row in enumerate(rows[:20]):
        normalized = {_normalize_header(item) for item in row if item not in (None, "")}
        if all(any(required_item in header for header in normalized) for required_item in required):
            return index
    return None


def _purchase_detail_from_row(headers: list[str], row: list[Any]) -> dict[str, Any] | None:
    raw = _row_dict(headers, row)
    name = _first(raw, "名称", "物料名称", "partname", "materialname")
    specification = _first(raw, "规格型号", "规格/型号", "规格", "型号", "specification")
    quantity = _first(raw, "分组数量", "数量", "qty", "quantity")
    if name in (None, "") and specification in (None, "") and quantity in (None, ""):
        return None
    return {
        "materialName": _str_or_none(name),
        "specification": _str_or_none(specification),
        "partName": _str_or_none(_first(raw, "零件", "part")),
        "material": _str_or_none(_first(raw, "材质", "material")),
        "groupWeight": _float_or_none(_first(raw, "分组总重", "总重", "weight")),
        "quantity": _float_or_none(quantity) or quantity,
        "unitPrice": _float_or_none(_first(raw, "单价", "unitprice")),
        "basePrice": _float_or_none(_first(raw, "基础价", "baseprice")),
        "surcharge": _str_or_none(_first(raw, "长条费", "surcharge")),
        "price": _float_or_none(_first(raw, "价格", "price")),
        "raw": raw,
    }


def _row_dict(headers: list[str], row: list[Any]) -> dict[str, Any]:
    result = {}
    for index, header in enumerate(headers):
        if not header:
            continue
        result[header] = row[index] if index < len(row) else None
    return result


def _normalize_header(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip().lower()


def _joined_row_text(rows: list[list[Any]]) -> str:
    return " ".join(str(cell) for row in rows for cell in row if cell not in (None, ""))


def _title_value(title: str, label: str) -> str | None:
    match = re.search(rf"{re.escape(label)}[：:]\s*([^\s]+)", title)
    return match.group(1).strip() if match else None


def _first(source: dict[str, Any], *keys: str) -> Any:
    normalized = {_normalize_header(key): value for key, value in source.items()}
    for key in keys:
        value = normalized.get(_normalize_header(key))
        if value not in (None, ""):
            return value
    return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _supplier_task_projection_event(assignment: dict[str, Any]) -> Any:
    status = str(assignment.get("status") or "").strip().lower()
    if status == "published":
        return procurement_order_published_event(assignment, source="service.procurement_orders")
    if status in {"quoted", "submitted_to_erp"}:
        return supplier_quote_submitted_event(assignment, source="service.procurement_orders")
    if status == "accepted":
        return supplier_order_accepted_event(assignment, source="service.procurement_orders")
    if status == "rejected":
        return supplier_order_rejected_event(assignment, source="service.procurement_orders")
    if status in {"supplier_timeout_pending_backend_decision", "timeout_pending_backend_decision"}:
        return supplier_reply_timed_out_event(assignment, source="service.procurement_orders")
    if status == "exception_reported":
        return supplier_exception_reported_event(assignment, source="service.procurement_orders")
    if status == "delivery_created":
        return supplier_order_shipment_recorded_event(
            assignment,
            shipment_payload=_dict(assignment.get("payload")).get("lastShipment"),
            source="service.procurement_orders",
        )
    return procurement_order_published_event(assignment, source="service.procurement_orders")


def _uuid_or_none(value: Any) -> UUID | None:
    if value in (None, ""):
        return None
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None


def _uuid_or_nil(value: Any) -> UUID:
    return _uuid_or_none(value) or NIL_UUID


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def _positive_int(value: Any, default: int) -> int:
    parsed = _int_or_none(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _date_or_none(value: Any) -> date | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not raw:
        return None
    normalized = re.sub(r"[./]", "-", raw)
    normalized = (
        normalized.replace("年", "-")
        .replace("月", "-")
        .replace("日", "")
    )
    for candidate in (raw[:10], raw, normalized[:10], normalized):
        try:
            return date.fromisoformat(candidate)
        except ValueError:
            continue
    return None
