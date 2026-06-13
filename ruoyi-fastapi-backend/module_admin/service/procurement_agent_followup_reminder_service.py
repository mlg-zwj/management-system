from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery


class ProcurementAgentFollowupReminderService:
    """ERP-authoritative follow-up reminder scan for procurement AI chat."""

    PRE_DELIVERY_EVENT = 'pre_delivery_exception_check'
    DUE_SHIPMENT_EVENT = 'shipment_due_check'
    PRE_DELIVERY_STATUS = 'pre_delivery_exception_pending'
    DUE_SHIPMENT_STATUS = 'shipment_due_pending'

    @classmethod
    async def scan_pre_delivery_exception_followups(
        cls,
        db: AsyncSession,
        *,
        days_before: int = 1,
        limit: int = 200,
        operator_id: int | None = None,
    ) -> dict[str, int | str]:
        now = datetime.now()
        return await cls._scan_order_followups(
            db,
            event_type=cls.PRE_DELIVERY_EVENT,
            dispatch_status=cls.PRE_DELIVERY_STATUS,
            message='交期将近，请确认是否存在延期、缺料、物流或质量异常。',
            window_start=now,
            window_end=now + timedelta(days=max(int(days_before or 0), 0)),
            limit=limit,
            operator_id=operator_id,
        )

    @classmethod
    async def scan_due_shipment_followups(
        cls,
        db: AsyncSession,
        *,
        limit: int = 200,
        operator_id: int | None = None,
    ) -> dict[str, int | str]:
        return await cls._scan_order_followups(
            db,
            event_type=cls.DUE_SHIPMENT_EVENT,
            dispatch_status=cls.DUE_SHIPMENT_STATUS,
            message='订单已到交期，请确认是否已发货；如已发货请填写物流和发货明细。',
            window_start=None,
            window_end=datetime.now(),
            limit=limit,
            operator_id=operator_id,
        )

    @classmethod
    async def _scan_order_followups(
        cls,
        db: AsyncSession,
        *,
        event_type: str,
        dispatch_status: str,
        message: str,
        window_start: datetime | None,
        window_end: datetime,
        limit: int,
        operator_id: int | None,
    ) -> dict[str, int | str]:
        rows = await cls._fetch_order_candidates(
            db,
            window_start=window_start,
            window_end=window_end,
            limit=limit,
        )
        created = 0
        refreshed = 0
        now = datetime.now()
        for row in rows:
            result = await cls._upsert_followup_dispatch(
                db,
                row=row,
                event_type=event_type,
                dispatch_status=dispatch_status,
                message=message,
                now=now,
                operator_id=operator_id,
            )
            if result == 'created':
                created += 1
            elif result == 'updated':
                refreshed += 1
        if created or refreshed:
            await db.commit()
        return {
            'eventType': event_type,
            'scanned': len(rows),
            'created': created,
            'updated': refreshed,
        }

    @classmethod
    async def _fetch_order_candidates(
        cls,
        db: AsyncSession,
        *,
        window_start: datetime | None,
        window_end: datetime,
        limit: int,
    ) -> list[Any]:
        order_summary = (
            select(
                PurchaseOrderDetail.order_id.label('order_id'),
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_qty'),
                func.max(PurchaseOrderDetail.latest_expected_date).label('latest_expected_date'),
            )
            .group_by(PurchaseOrderDetail.order_id)
            .subquery()
        )
        delivery_summary = (
            select(
                PurchaseSupplierDelivery.purchase_order_id.label('order_id'),
                func.coalesce(func.sum(PurchaseSupplierDelivery.delivery_qty), 0).label('delivery_qty'),
            )
            .where(
                func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                or_(PurchaseSupplierDelivery.status.is_(None), PurchaseSupplierDelivery.status != 'cancelled'),
            )
            .group_by(PurchaseSupplierDelivery.purchase_order_id)
            .subquery()
        )
        due_at = func.coalesce(order_summary.c.latest_expected_date, PurchaseOrder.expected_date)
        conditions = [
            PurchaseOrder.partner_id.is_not(None),
            PurchaseOrder.supplier_confirm_status == 1,
            func.coalesce(PurchaseOrder.is_deleted, 0) != 1,
            or_(PurchaseOrder.status.is_(None), PurchaseOrder.status.notin_([3, 4])),
            due_at.is_not(None),
            due_at <= window_end,
            func.coalesce(order_summary.c.ordered_qty, 0) > func.coalesce(delivery_summary.c.delivery_qty, 0),
        ]
        if window_start is not None:
            conditions.append(due_at >= window_start)

        result = await db.execute(
            select(
                PurchaseOrder.id.label('order_id'),
                PurchaseOrder.order_no.label('order_no'),
                PurchaseOrder.partner_id.label('supplier_id'),
                PurchaseOrder.partner_name.label('supplier_name'),
                due_at.label('due_at'),
                func.coalesce(order_summary.c.ordered_qty, 0).label('ordered_qty'),
                func.coalesce(delivery_summary.c.delivery_qty, 0).label('delivery_qty'),
            )
            .select_from(PurchaseOrder)
            .outerjoin(order_summary, order_summary.c.order_id == PurchaseOrder.id)
            .outerjoin(delivery_summary, delivery_summary.c.order_id == PurchaseOrder.id)
            .where(*conditions)
            .order_by(due_at.asc(), PurchaseOrder.id.asc())
            .limit(max(int(limit or 0), 1))
        )
        return list(result.all())

    @classmethod
    async def _upsert_followup_dispatch(
        cls,
        db: AsyncSession,
        *,
        row: Any,
        event_type: str,
        dispatch_status: str,
        message: str,
        now: datetime,
        operator_id: int | None,
    ) -> str:
        order_id = int(cls._row_value(row, 'order_id') or 0)
        supplier_id = int(cls._row_value(row, 'supplier_id') or 0)
        if not order_id or not supplier_id:
            return 'skipped'
        existing = (
            await db.execute(
                select(PurchaseSupplierAiDispatch)
                .where(
                    PurchaseSupplierAiDispatch.source_type == 'purchase_order',
                    PurchaseSupplierAiDispatch.source_id == order_id,
                    PurchaseSupplierAiDispatch.supplier_id == supplier_id,
                    PurchaseSupplierAiDispatch.stage == 'followup',
                    PurchaseSupplierAiDispatch.status == dispatch_status,
                    func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                )
                .order_by(PurchaseSupplierAiDispatch.id.desc())
                .limit(1)
            )
        ).scalars().first()

        payload = cls._build_payload(row, event_type=event_type, message=message)
        due_at = cls._row_value(row, 'due_at')
        if existing is not None:
            existing.payload = payload
            existing.deadline_at = due_at
            existing.updated_by = operator_id
            existing.updated_at = now
            return 'updated'

        dispatch = PurchaseSupplierAiDispatch(
            source_type='purchase_order',
            source_id=order_id,
            source_no=cls._text(cls._row_value(row, 'order_no')),
            supplier_id=supplier_id,
            supplier_name=cls._text(cls._row_value(row, 'supplier_name')),
            stage='followup',
            status=dispatch_status,
            priority_index=0,
            payload=payload,
            published_at=now,
            deadline_at=due_at,
            external_order_id=cls._text(cls._row_value(row, 'order_no')),
            created_by=operator_id,
            updated_by=operator_id,
            created_at=now,
            updated_at=now,
            is_deleted=0,
        )
        db.add(dispatch)
        await db.flush()
        await cls._add_followup_message(
            db,
            dispatch,
            payload=payload,
            event_type=event_type,
            message=message,
            now=now,
            operator_id=operator_id,
        )
        return 'created'

    @classmethod
    async def _add_followup_message(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        *,
        payload: dict[str, Any],
        event_type: str,
        message: str,
        now: datetime,
        operator_id: int | None,
    ) -> None:
        max_sequence = (
            await db.execute(
                select(func.max(PurchaseSupplierAiMessage.sequence_no)).where(
                    PurchaseSupplierAiMessage.dispatch_id == int(dispatch.id)
                )
            )
        ).scalar_one_or_none()
        db.add(
            PurchaseSupplierAiMessage(
                dispatch_id=int(dispatch.id),
                external_session_id=dispatch.external_session_id,
                external_message_id=f'{event_type}|{int(dispatch.id)}',
                event_type=event_type,
                role='procurement',
                content=message,
                payload=payload,
                sender_user_id=operator_id,
                sender_name='ERP',
                sequence_no=int(max_sequence or 0) + 1,
                occurred_at=now,
                created_at=now,
            )
        )

    @classmethod
    def _build_payload(cls, row: Any, *, event_type: str, message: str) -> dict[str, Any]:
        ordered_qty = cls._number(cls._row_value(row, 'ordered_qty')) or 0
        delivery_qty = cls._number(cls._row_value(row, 'delivery_qty')) or 0
        return {
            'eventType': event_type,
            'orderId': cls._row_value(row, 'order_id'),
            'orderNo': cls._row_value(row, 'order_no'),
            'supplierId': cls._row_value(row, 'supplier_id'),
            'supplierName': cls._row_value(row, 'supplier_name'),
            'dueAt': cls._row_value(row, 'due_at'),
            'orderedQty': ordered_qty,
            'deliveryQty': delivery_qty,
            'pendingDeliveryQty': max(round(ordered_qty - delivery_qty, 3), 0),
            'message': message,
        }

    @staticmethod
    def _row_value(row: Any, key: str) -> Any:
        if isinstance(row, dict):
            return row.get(key)
        mapping = getattr(row, '_mapping', None)
        if mapping is not None and key in mapping:
            return mapping[key]
        return getattr(row, key, None)

    @staticmethod
    def _text(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None
