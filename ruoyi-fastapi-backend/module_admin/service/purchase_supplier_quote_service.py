from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import (
    PurchaseSupplierAiDispatch,
    PurchaseSupplierAiMessage,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    SupplierQuoteSubmitModel,
    SupplierQuoteTaskQueryModel,
)


class PurchaseSupplierQuoteService:
    """Supplier quote tasks backed by ERP supplier AI dispatch records."""

    QUOTE_STATUSES = {'quote_pending', 'quote_replied', 'closed', 'cancelled'}

    @classmethod
    async def get_supplier_quote_task_list_services(
        cls,
        db: AsyncSession,
        query_object: SupplierQuoteTaskQueryModel,
        partner_id: int,
    ) -> PageModel[dict[str, Any]]:
        query = select(PurchaseSupplierAiDispatch).where(
            PurchaseSupplierAiDispatch.supplier_id == int(partner_id),
            PurchaseSupplierAiDispatch.stage == 'quote',
            func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
        )
        if query_object.status:
            query = query.where(PurchaseSupplierAiDispatch.status == query_object.status)
        rows = (await db.execute(query.order_by(PurchaseSupplierAiDispatch.id.desc()))).scalars().all()
        begin_time = cls._parse_datetime(query_object.begin_time)
        end_time = cls._parse_datetime(query_object.end_time)
        filtered = [
            cls._task_row(row)
            for row in rows
            if cls._match_task(row, mold_no=query_object.mold_no, begin_time=begin_time, end_time=end_time)
        ]
        page_num = max(int(query_object.page_num or 1), 1)
        page_size = max(int(query_object.page_size or 10), 1)
        start = (page_num - 1) * page_size
        page_rows = filtered[start : start + page_size]
        total = len(filtered)
        return PageModel(
            rows=page_rows,
            page_num=page_num,
            page_size=page_size,
            total=total,
            has_next=start + page_size < total,
        )

    @classmethod
    async def submit_supplier_quote_services(
        cls,
        db: AsyncSession,
        task_id: int,
        partner_id: int,
        payload: SupplierQuoteSubmitModel,
        user_id: int | None,
        user_name: str | None,
    ) -> dict[str, Any]:
        dispatch = await cls._get_quote_task_for_partner(db, task_id, partner_id)
        if dispatch.status in {'closed', 'cancelled'}:
            raise ValueError('报价任务已关闭，不能提交报价')
        now = datetime.now()
        if dispatch.deadline_at and dispatch.deadline_at < now:
            raise ValueError('报价截止时间已过，不能提交普通报价')
        if payload.unit_price is None and payload.total_price is None and not payload.line_prices:
            raise ValueError('报价必须填写单价、总价或明细报价')
        total_price = payload.total_price
        if total_price is None:
            total_price = cls._line_prices_total(payload.line_prices)
        reply = {
            'unitPrice': payload.unit_price,
            'totalPrice': total_price,
            'linePrices': payload.line_prices,
            'deliveryDate': payload.delivery_date.isoformat(),
            'remark': payload.remark,
            'attachments': payload.attachments,
            'submittedAt': now.isoformat(),
            'submittedBy': user_name,
        }
        dispatch.status = 'quote_replied'
        dispatch.reply = reply
        dispatch.replied_at = now
        dispatch.submitted_to_erp_at = now
        dispatch.updated_by = user_id
        dispatch.updated_at = now
        await cls._add_quote_message(
            db,
            dispatch,
            reply=reply,
            user_id=user_id,
            user_name=user_name,
            occurred_at=now,
        )
        await db.commit()
        return cls._task_row(dispatch)

    @classmethod
    async def _get_quote_task_for_partner(
        cls,
        db: AsyncSession,
        task_id: int,
        partner_id: int,
    ) -> PurchaseSupplierAiDispatch:
        dispatch = (
            await db.execute(
                select(PurchaseSupplierAiDispatch).where(
                    PurchaseSupplierAiDispatch.id == int(task_id),
                    PurchaseSupplierAiDispatch.supplier_id == int(partner_id),
                    PurchaseSupplierAiDispatch.stage == 'quote',
                    func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                )
            )
        ).scalars().first()
        if dispatch is None:
            raise ValueError('报价任务不存在或无权访问')
        return dispatch

    @classmethod
    async def _add_quote_message(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        *,
        reply: dict[str, Any],
        user_id: int | None,
        user_name: str | None,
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
                external_message_id=f'erp-supplier-quote-{int(dispatch.id)}-{int(occurred_at.timestamp())}',
                event_type='supplier_quote_submitted',
                role='supplier',
                content=reply.get('remark') or '供应商提交报价',
                payload=reply,
                sender_user_id=user_id,
                sender_name=user_name,
                sequence_no=int(max_sequence or 0) + 1,
                occurred_at=occurred_at,
                created_at=occurred_at,
            )
        )

    @classmethod
    def _task_row(cls, dispatch: PurchaseSupplierAiDispatch) -> dict[str, Any]:
        payload = dispatch.payload if isinstance(dispatch.payload, dict) else {}
        reply = dispatch.reply if isinstance(dispatch.reply, dict) else {}
        return {
            'id': int(dispatch.id),
            'sourceType': dispatch.source_type,
            'sourceId': int(dispatch.source_id),
            'sourceNo': dispatch.source_no,
            'supplierId': int(dispatch.supplier_id),
            'supplierName': dispatch.supplier_name,
            'status': dispatch.status,
            'statusLabel': cls._status_label(dispatch.status),
            'moldNo': cls._first_text(payload, 'moldNo', 'mold_no'),
            'materialNo': cls._first_text(payload, 'materialNo', 'material_no'),
            'materialName': cls._first_text(payload, 'materialName', 'material_name'),
            'specification': cls._first_text(payload, 'specification', 'spec'),
            'quantity': cls._first_value(payload, 'quantity', 'qty'),
            'requiredDeliveryDate': cls._first_value(payload, 'requiredDeliveryDate', 'expectedDate', 'deliveryDate'),
            'deadlineAt': dispatch.deadline_at,
            'publishedAt': dispatch.published_at,
            'repliedAt': dispatch.replied_at,
            'payload': payload,
            'reply': reply,
        }

    @classmethod
    def _match_task(
        cls,
        dispatch: PurchaseSupplierAiDispatch,
        *,
        mold_no: str | None,
        begin_time: datetime | None,
        end_time: datetime | None,
    ) -> bool:
        payload = dispatch.payload if isinstance(dispatch.payload, dict) else {}
        if mold_no:
            current_mold_no = cls._first_text(payload, 'moldNo', 'mold_no') or ''
            if mold_no.strip().lower() not in current_mold_no.lower():
                return False
        if begin_time and (dispatch.deadline_at is None or dispatch.deadline_at < begin_time):
            return False
        if end_time and (dispatch.deadline_at is None or dispatch.deadline_at > end_time):
            return False
        return True

    @staticmethod
    def _status_label(status: str | None) -> str:
        return {
            'quote_pending': '待报价',
            'quote_replied': '已报价',
            'closed': '已关闭',
            'cancelled': '已取消',
        }.get(status or '', status or '未知')

    @staticmethod
    def _first_value(source: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            value = source.get(key)
            if value not in (None, ''):
                return value
        return None

    @classmethod
    def _line_prices_total(cls, lines: list[dict]) -> float | None:
        total = 0.0
        has_price = False
        for line in lines:
            if not isinstance(line, dict):
                continue
            price = cls._number(
                cls._first_value(line, 'quotedPrice', 'unitPrice', 'price', 'quoted_price', 'unit_price')
            )
            if price is None:
                continue
            quantity = cls._number(
                cls._first_value(line, 'quantity', 'qty', 'orderQuantity', 'order_quantity')
            )
            total += price * (1.0 if quantity is None else quantity)
            has_price = True
        return round(total, 2) if has_price and total > 0 else None

    @classmethod
    def _first_text(cls, source: dict[str, Any], *keys: str) -> str | None:
        value = cls._first_value(source, *keys)
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _number(value: Any) -> float | None:
        if value in (None, ''):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        text = str(value).strip()
        if not text:
            return None
        try:
            return datetime.fromisoformat(text.replace('Z', '+00:00')).replace(tzinfo=None)
        except ValueError:
            try:
                return datetime.strptime(text[:10], '%Y-%m-%d')
            except ValueError:
                return None
