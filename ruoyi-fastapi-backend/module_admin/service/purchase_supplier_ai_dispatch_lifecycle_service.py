from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)


class PurchaseSupplierAiDispatchLifecycleService:
    CLOSED_STATUSES = {'closed', 'cancelled'}

    @classmethod
    async def close_dispatches_for_purchase_request(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        request_no: str | None = None,
        closed_reason: str,
        operator_id: int | None = None,
    ) -> int:
        group_rows = (
            await db.execute(
                select(PurchaseRequestSplitGroup.id, PurchaseRequestSplitGroup.group_no).where(
                    PurchaseRequestSplitGroup.request_id == int(request_id)
                )
            )
        ).all()
        order_rows = (
            await db.execute(
                select(PurchaseOrder.id, PurchaseOrder.order_no).where(PurchaseOrder.request_id == int(request_id))
            )
        ).all()

        conditions = [
            (
                (PurchaseSupplierAiDispatch.source_type == 'purchase_request')
                & (PurchaseSupplierAiDispatch.source_id == int(request_id))
            )
        ]

        source_nos = {str(request_no).strip()} if request_no else set()
        group_ids = [int(cls._value(row, 0, 'id')) for row in group_rows if cls._value(row, 0, 'id') is not None]
        group_nos = [cls._text(cls._value(row, 1, 'group_no')) for row in group_rows]
        order_ids = [int(cls._value(row, 0, 'id')) for row in order_rows if cls._value(row, 0, 'id') is not None]
        order_nos = [cls._text(cls._value(row, 1, 'order_no')) for row in order_rows]

        if group_ids:
            conditions.append(
                (PurchaseSupplierAiDispatch.source_type == 'split_group')
                & (PurchaseSupplierAiDispatch.source_id.in_(group_ids))
            )
        if order_ids:
            conditions.append(
                (PurchaseSupplierAiDispatch.source_type == 'purchase_order')
                & (PurchaseSupplierAiDispatch.source_id.in_(order_ids))
            )

        source_nos.update(no for no in group_nos + order_nos if no)
        if source_nos:
            conditions.append(PurchaseSupplierAiDispatch.source_no.in_(sorted(source_nos)))

        dispatches = (
            await db.execute(
                select(PurchaseSupplierAiDispatch).where(
                    or_(*conditions),
                    func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                    PurchaseSupplierAiDispatch.status.notin_(cls.CLOSED_STATUSES),
                )
            )
        ).scalars().all()

        now = datetime.now()
        for dispatch in dispatches:
            previous_status = dispatch.status
            dispatch.status = 'closed'
            dispatch.closed_at = now
            dispatch.closed_reason = closed_reason
            dispatch.updated_by = operator_id
            dispatch.updated_at = now
            await cls._add_status_change_message(
                db,
                dispatch,
                previous_status=previous_status,
                closed_reason=closed_reason,
                operator_id=operator_id,
                occurred_at=now,
            )
        return len(dispatches)

    @classmethod
    async def close_non_selected_dispatches_for_source(
        cls,
        db: AsyncSession,
        *,
        source_type: str,
        source_id: int,
        selected_supplier_id: int,
        source_no: str | None = None,
        closed_reason: str,
        operator_id: int | None = None,
    ) -> int:
        conditions = [
            (
                (PurchaseSupplierAiDispatch.source_type == source_type)
                & (PurchaseSupplierAiDispatch.source_id == int(source_id))
            )
        ]
        if source_no:
            conditions.append(
                (PurchaseSupplierAiDispatch.source_type == source_type)
                & (PurchaseSupplierAiDispatch.source_no == source_no)
            )

        dispatches = (
            await db.execute(
                select(PurchaseSupplierAiDispatch).where(
                    or_(*conditions),
                    PurchaseSupplierAiDispatch.supplier_id != int(selected_supplier_id),
                    func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                    PurchaseSupplierAiDispatch.status.notin_(cls.CLOSED_STATUSES),
                )
            )
        ).scalars().all()

        now = datetime.now()
        for dispatch in dispatches:
            previous_status = dispatch.status
            dispatch.status = 'closed'
            dispatch.closed_at = now
            dispatch.closed_reason = closed_reason
            dispatch.updated_by = operator_id
            dispatch.updated_at = now
            await cls._add_status_change_message(
                db,
                dispatch,
                previous_status=previous_status,
                closed_reason=closed_reason,
                operator_id=operator_id,
                occurred_at=now,
            )
        return len(dispatches)

    @classmethod
    async def _add_status_change_message(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        *,
        previous_status: str | None,
        closed_reason: str,
        operator_id: int | None,
        occurred_at: datetime,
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
                external_message_id=f'erp-close-dispatch-{int(dispatch.id)}',
                event_type='status_change',
                role='system',
                content=closed_reason,
                payload={
                    'fromStatus': previous_status,
                    'toStatus': 'closed',
                    'closedReason': closed_reason,
                    'operatorId': operator_id,
                },
                sender_user_id=operator_id,
                sender_name='ERP',
                sequence_no=int(max_sequence or 0) + 1,
                occurred_at=occurred_at,
                created_at=occurred_at,
            )
        )

    @staticmethod
    def _value(row: Any, index: int, field_name: str) -> Any:
        if hasattr(row, field_name):
            return getattr(row, field_name)
        if isinstance(row, dict):
            return row.get(field_name)
        return row[index] if row is not None and len(row) > index else None

    @staticmethod
    def _text(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None
