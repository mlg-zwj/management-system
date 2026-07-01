from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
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
        reply = {
            'unitPrice': payload.unit_price,
            'totalPrice': payload.total_price,
            'linePrices': payload.line_prices,
            'deliveryDate': payload.delivery_date.isoformat(),
            'remark': payload.remark,
            'attachments': payload.attachments,
            'submittedAt': now.isoformat(),
            'submittedBy': user_name,
        }
        reply = await cls.normalize_split_group_quote_reply(db, dispatch, reply)
        if reply.get('totalPrice') is None:
            reply['totalPrice'] = cls._line_prices_total(reply.get('linePrices') or [])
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
        details = cls._quote_details_from_payload(payload)
        first_detail = details[0] if len(details) == 1 else {}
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
            'materialNo': cls._first_text(payload, 'materialNo', 'material_no')
            or cls._first_text(first_detail, 'materialNo', 'material_no'),
            'materialName': cls._first_text(payload, 'materialName', 'material_name')
            or cls._first_text(first_detail, 'materialName', 'material_name'),
            'specification': cls._first_text(payload, 'specification', 'spec')
            or cls._first_text(first_detail, 'specification', 'spec'),
            'quantity': cls._first_value(payload, 'quantity', 'qty') or cls._details_quantity_total(details),
            'requiredDeliveryDate': cls._first_value(payload, 'requiredDeliveryDate', 'expectedDate', 'deliveryDate'),
            'deadlineAt': dispatch.deadline_at,
            'publishedAt': dispatch.published_at,
            'repliedAt': dispatch.replied_at,
            'details': details,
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
                cls._first_value(line, 'quantity', 'qty', 'orderQuantity', 'order_quantity', 'groupQuantity', 'group_quantity')
            )
            total += price * (1.0 if quantity is None else quantity)
            has_price = True
        return round(total, 2) if has_price and total > 0 else None

    @classmethod
    async def normalize_split_group_quote_reply(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
        reply: dict[str, Any],
    ) -> dict[str, Any]:
        if getattr(dispatch, 'source_type', None) != 'split_group':
            return reply
        details = await cls._authoritative_quote_details(db, dispatch)
        if not details:
            return reply

        normalized = cls._normalize_quote_reply_dict(reply, details)
        nested_reply = reply.get('reply')
        if isinstance(nested_reply, dict):
            normalized['reply'] = cls._normalize_quote_reply_dict(nested_reply, details)
        return normalized

    @classmethod
    async def _authoritative_quote_details(
        cls,
        db: AsyncSession,
        dispatch: PurchaseSupplierAiDispatch,
    ) -> list[dict[str, Any]]:
        group_id = cls._number(getattr(dispatch, 'source_id', None))
        if group_id is not None and hasattr(db, 'execute'):
            rows = await PurchaseRequestSplitGroupDao.list_group_details(db, int(group_id))
            details = [cls._quote_detail_from_group_row(row) for row in rows]
            if details:
                return details
        payload = getattr(dispatch, 'payload', None)
        return cls._quote_details_from_payload(payload if isinstance(payload, dict) else {})

    @classmethod
    def _quote_detail_from_group_row(cls, row: Any) -> dict[str, Any]:
        request_detail_id = cls._row_value(row, 'request_detail_id')
        quantity = cls._number(cls._row_value(row, 'group_quantity'))
        return {
            'requestDetailId': int(request_detail_id) if request_detail_id is not None else None,
            'materialNo': cls._row_value(row, 'material_no'),
            'materialName': cls._row_value(row, 'material_name'),
            'specification': cls._row_value(row, 'specification'),
            'quantity': quantity,
            'groupQuantity': quantity,
        }

    @classmethod
    def _quote_details_from_payload(cls, payload: dict[str, Any]) -> list[dict[str, Any]]:
        details = payload.get('details') if isinstance(payload.get('details'), list) else []
        quote_scope = payload.get('quoteScope') if isinstance(payload.get('quoteScope'), list) else []
        scope_by_detail_id = {
            detail_id: item
            for item in quote_scope
            if isinstance(item, dict)
            for detail_id in [cls._int_or_none(cls._first_value(item, 'requestDetailId', 'request_detail_id'))]
            if detail_id is not None
        }
        result: list[dict[str, Any]] = []
        for index, item in enumerate(details):
            if not isinstance(item, dict):
                continue
            request_detail_id = cls._int_or_none(cls._first_value(item, 'requestDetailId', 'request_detail_id'))
            scope = (
                scope_by_detail_id.get(request_detail_id)
                if request_detail_id is not None
                else quote_scope[index] if index < len(quote_scope) and isinstance(quote_scope[index], dict) else {}
            ) or {}
            quantity = cls._number(
                cls._first_value(item, 'quantity', 'qty', 'groupQuantity', 'group_quantity')
                or cls._first_value(scope, 'qty', 'quantity', 'groupQuantity', 'group_quantity')
            )
            result.append(
                {
                    'requestDetailId': request_detail_id,
                    'materialNo': cls._first_value(item, 'materialNo', 'material_no')
                    or cls._first_value(scope, 'part_no', 'materialNo', 'material_no'),
                    'materialName': cls._first_value(item, 'materialName', 'material_name')
                    or cls._first_value(scope, 'part_name', 'materialName', 'material_name'),
                    'specification': cls._first_value(item, 'specification', 'spec')
                    or cls._first_value(scope, 'spec', 'specification'),
                    'quantity': quantity,
                    'groupQuantity': quantity,
                    'detailIndex': index + 1,
                }
            )
        if result:
            return result
        for index, item in enumerate(quote_scope):
            if not isinstance(item, dict):
                continue
            quantity = cls._number(cls._first_value(item, 'qty', 'quantity', 'groupQuantity', 'group_quantity'))
            result.append(
                {
                    'requestDetailId': cls._int_or_none(cls._first_value(item, 'requestDetailId', 'request_detail_id')),
                    'materialNo': cls._first_value(item, 'part_no', 'materialNo', 'material_no'),
                    'materialName': cls._first_value(item, 'part_name', 'materialName', 'material_name'),
                    'specification': cls._first_value(item, 'spec', 'specification'),
                    'quantity': quantity,
                    'groupQuantity': quantity,
                    'detailIndex': index + 1,
                }
            )
        return result

    @classmethod
    def _normalize_quote_reply_dict(cls, reply: dict[str, Any], details: list[dict[str, Any]]) -> dict[str, Any]:
        normalized = dict(reply)
        line_prices = [item for item in (reply.get('linePrices') or reply.get('line_prices') or []) if isinstance(item, dict)]
        normalized_lines: list[dict[str, Any]] = []
        total = 0.0
        has_price = False
        for index, detail in enumerate(details):
            line = cls._quote_line_for_detail(line_prices, detail=detail, index=index)
            unit_price = cls._number(
                cls._first_value(line or {}, 'quotedPrice', 'unitPrice', 'price', 'quoted_price', 'unit_price')
            )
            if unit_price is None:
                unit_price = cls._number(
                    cls._first_value(reply, 'unitPrice', 'unit_price', 'quotedPrice', 'quoted_price', 'price')
                )
            quantity = cls._number(cls._first_value(detail, 'quantity', 'groupQuantity')) or 0.0
            line_total = round(unit_price * quantity, 2) if unit_price is not None else None
            if line_total is not None:
                total += line_total
                has_price = True
            normalized_line = {
                **(line or {}),
                'requestDetailId': detail.get('requestDetailId'),
                'detailIndex': index + 1,
                'materialNo': detail.get('materialNo'),
                'materialName': detail.get('materialName'),
                'specification': detail.get('specification'),
                'quantity': quantity,
                'groupQuantity': quantity,
            }
            if unit_price is not None:
                normalized_line['quotedPrice'] = unit_price
            if line_total is not None:
                normalized_line['totalPrice'] = line_total
            normalized_lines.append(normalized_line)
        if normalized_lines:
            normalized['linePrices'] = normalized_lines
        if has_price:
            total_price = round(total, 2)
            normalized['totalPrice'] = total_price
            normalized['finalConfirmedPrice'] = total_price
        elif len(details) == 1 and cls._number(cls._first_value(reply, 'totalPrice', 'total_price', 'finalConfirmedPrice')) is not None:
            quantity = cls._number(cls._first_value(details[0], 'quantity', 'groupQuantity')) or 1.0
            total_price = cls._number(cls._first_value(reply, 'totalPrice', 'total_price', 'finalConfirmedPrice'))
            unit_price = round(total_price / quantity, 6) if quantity else total_price
            normalized['linePrices'] = [
                {
                    **normalized_lines[0],
                    'quotedPrice': unit_price,
                    'totalPrice': total_price,
                }
            ] if normalized_lines else normalized.get('linePrices', [])
            normalized['totalPrice'] = total_price
            normalized['finalConfirmedPrice'] = total_price
        return normalized

    @classmethod
    def _quote_line_for_detail(
        cls,
        line_prices: list[dict[str, Any]],
        *,
        detail: dict[str, Any],
        index: int,
    ) -> dict[str, Any] | None:
        request_detail_id = cls._int_or_none(detail.get('requestDetailId'))
        material_no = cls._clean_text(detail.get('materialNo'))
        material_name = cls._clean_text(detail.get('materialName'))
        specification = cls._clean_text(detail.get('specification'))
        for line in line_prices:
            line_detail_id = cls._int_or_none(
                cls._first_value(line, 'requestDetailId', 'request_detail_id', 'detailId', 'detail_id')
            )
            if request_detail_id is not None and line_detail_id == request_detail_id:
                return line
            line_index = cls._int_or_none(cls._first_value(line, 'detailIndex', 'detail_index'))
            if line_index is not None and line_index in {index, index + 1}:
                return line
            line_material_no = cls._clean_text(cls._first_value(line, 'materialNo', 'material_no'))
            if material_no and line_material_no == material_no:
                return line
            line_material_name = cls._clean_text(cls._first_value(line, 'materialName', 'material_name'))
            line_specification = cls._clean_text(cls._first_value(line, 'specification', 'spec'))
            if material_name and specification and line_material_name == material_name and line_specification == specification:
                return line
        return line_prices[index] if index < len(line_prices) else None

    @staticmethod
    def _row_value(row: Any, key: str, default: Any = None) -> Any:
        if isinstance(row, dict):
            return row.get(key, default)
        return getattr(row, key, default)

    @classmethod
    def _details_quantity_total(cls, details: list[dict[str, Any]]) -> float | None:
        total = sum(cls._number(cls._first_value(item, 'quantity', 'groupQuantity')) or 0 for item in details)
        return round(total, 3) if total > 0 else None

    @staticmethod
    def _int_or_none(value: Any) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _clean_text(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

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
