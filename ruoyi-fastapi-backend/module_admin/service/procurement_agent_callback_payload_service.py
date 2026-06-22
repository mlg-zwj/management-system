from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from module_admin.entity.do.partner_do import Partner


class ProcurementAgentCallbackPayloadService:
    """Pure payload parsing and event naming helpers for Agent callbacks."""

    QUOTE_EVENTS = {'quote_results_submitted', 'quote_result', 'quote_submitted'}
    ACCEPT_EVENTS = {'supplier_order_accepted', 'order_accepted', 'accepted'}
    REJECT_EVENTS = {'supplier_rejected', 'supplier_order_rejected', 'rejected'}
    TIMEOUT_EVENTS = {'supplier_reply_timeout', 'no_supplier_accepted', 'timeout'}
    FOLLOWUP_EXCEPTION_EVENTS = {'followup_exception', 'supplier_followup_exception'}

    @classmethod
    def quote_list(cls, payload: dict[str, Any]) -> list[dict[str, Any]]:
        value = cls.value(payload, 'quoteResults', 'quote_results', 'quotes', 'supplierQuotes')
        if value is None and isinstance(payload.get('data'), list):
            value = payload.get('data')
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            return [value]
        return [payload] if any(cls.value(payload, key) is not None for key in ('supplierCode', 'price', 'totalPrice')) else []

    @classmethod
    def source_no_candidates(cls, payload: dict[str, Any]) -> list[str]:
        values = [
            cls.text(cls.value(payload, 'orderNo', 'order_no', 'purchaseOrderNo')),
            cls.text(cls.value(payload, 'groupNo', 'group_no', 'splitGroupNo')),
            cls.text(cls.value(payload, 'requestNo', 'request_no')),
            cls.text(cls.value(payload, 'externalInquiryId', 'external_inquiry_id')),
        ]
        request_key = cls.text(cls.value(payload, 'requestKey', 'request_key'))
        supplier_code = cls.text(cls.value(payload, 'supplierCode', 'supplier_code', 'partnerCode'))
        if request_key:
            values.append(request_key)
            normalized = request_key[:-7] if request_key.endswith('-direct') else request_key
            values.append(normalized)
            if supplier_code and normalized.endswith(f'-{supplier_code}'):
                values.append(normalized[: -(len(supplier_code) + 1)])
        return [item for item in dict.fromkeys(values) if item]

    @classmethod
    def build_idempotency_key(cls, event_type: str, payload: dict[str, Any]) -> str:
        explicit = cls.text(
            cls.value(
                payload,
                'eventId',
                'event_id',
                'messageId',
                'externalMessageId',
                'exceptionId',
                'exception_id',
            )
        )
        if not explicit and isinstance(payload.get('exception'), dict):
            explicit = cls.text(cls.value(payload['exception'], 'id', 'exceptionId', 'exception_id'))
        if explicit:
            return f'{event_type}|{explicit}'
        parts = [
            event_type,
            cls.text(cls.value(payload, 'requestKey', 'request_key')),
            cls.text(cls.value(payload, 'externalOrderId', 'external_order_id', 'purchaseAiOrderId')),
            cls.text(cls.value(payload, 'orderSupplierId', 'order_supplier_id')),
            cls.text(cls.value(payload, 'taskId', 'task_id')),
            cls.text(cls.value(payload, 'orderId', 'purchaseOrderId', 'groupId', 'splitGroupId')),
        ]
        compact = [part for part in parts if part]
        if len(compact) > 1:
            return '|'.join(compact)
        fingerprint = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
        ).hexdigest()[:24]
        return f'{event_type}|{fingerprint}'

    @classmethod
    def stage_for_event(cls, event_type: str) -> str:
        if event_type in cls.QUOTE_EVENTS:
            return 'quote'
        if event_type in cls.ACCEPT_EVENTS or event_type in cls.REJECT_EVENTS or event_type in cls.TIMEOUT_EVENTS:
            return 'accept'
        return 'followup'

    @classmethod
    def status_for_event(cls, event_type: str) -> str:
        if event_type in cls.QUOTE_EVENTS:
            return 'quote_replied'
        if event_type in cls.ACCEPT_EVENTS:
            return 'accepted'
        if event_type in cls.REJECT_EVENTS:
            return 'rejected'
        if event_type in cls.TIMEOUT_EVENTS:
            return 'timeout'
        if event_type in cls.FOLLOWUP_EXCEPTION_EVENTS:
            return 'followup_exception'
        return 'callback_received'

    @classmethod
    def summary(cls, payload: dict[str, Any], event_type: str) -> str:
        summary = cls.text(cls.value(payload, 'summary', 'message', 'remark', 'reason'))
        return summary or f'采购 AI 回调：{event_type}'

    @classmethod
    def supplier_code(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return cls.text(cls.value(payload, 'supplierCode', 'supplier_code', 'partnerCode')) or (
            partner.partner_code if partner is not None else None
        )

    @classmethod
    def supplier_name(cls, payload: dict[str, Any], partner: Partner | None) -> str | None:
        return cls.text(cls.value(payload, 'supplierName', 'supplier_name', 'partnerName')) or (
            partner.partner_name if partner is not None else None
        )

    @staticmethod
    def normalize_event_type(value: Any) -> str:
        return str(value or '').strip() or 'procurement_ai_callback'

    @staticmethod
    def value(payload: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in payload:
                return payload.get(key)
        return None

    @staticmethod
    def text(value: Any) -> str | None:
        if value is None:
            return None
        normalized = str(value).strip()
        return normalized or None

    @staticmethod
    def as_int(value: Any) -> int | None:
        try:
            return int(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def number(value: Any) -> float | None:
        try:
            return float(value) if value not in (None, '') else None
        except (TypeError, ValueError):
            return None

    @classmethod
    def normalize_exception_level(cls, value: Any) -> str:
        normalized = (cls.text(value) or 'normal').lower()
        return {
            '一般': 'normal',
            '普通': 'normal',
            '正常': 'normal',
            '重要': 'important',
            '较重': 'important',
            '紧急': 'urgent',
            '严重': 'urgent',
            '高': 'urgent',
        }.get(normalized, normalized if normalized in {'urgent', 'important', 'normal'} else 'normal')

    @staticmethod
    def json_dumps(value: Any) -> str | None:
        if value in (None, ''):
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False, default=str)

    @staticmethod
    def parse_datetime(value: Any) -> datetime | None:
        def normalize_datetime(parsed: datetime) -> datetime:
            if parsed.tzinfo is not None:
                return parsed.astimezone().replace(tzinfo=None)
            return parsed

        if isinstance(value, datetime):
            return normalize_datetime(value)
        if not value:
            return None
        try:
            return normalize_datetime(datetime.fromisoformat(str(value).replace('Z', '+00:00')))
        except ValueError:
            return None
