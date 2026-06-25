from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from fastapi.encoders import jsonable_encoder

from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel


def json_payload(payload: dict[str, Any]) -> dict[str, Any]:
    encoded = jsonable_encoder(payload)
    return encoded if isinstance(encoded, dict) else {}


def decision_confirm_payload(payload: dict[str, Any]) -> PurchaseDecisionConfirmModel | None:
    supplier_id = as_int(value(payload, 'supplierId', 'supplier_id', 'partnerId', 'partner_id'))
    delivery_date = parse_datetime(
        first_path(
            payload,
            'deliveryDate',
            'delivery_date',
            'promisedDeliveryDate',
            'promised_delivery_date',
            'supplierDeliveryDate',
            'supplier_delivery_date',
            'quoteDeliveryDate',
            'quote_delivery_date',
            'expectedDeliveryDate',
            'expected_delivery_date',
            'expectedDate',
            'expected_date',
            'selectedQuote.deliveryDate',
            'selectedQuote.delivery_date',
            'quote.deliveryDate',
            'reply.deliveryDate',
        )
    )
    final_price = number(value(payload, 'finalConfirmedPrice', 'final_confirmed_price', 'totalPrice', 'total_price'))
    if supplier_id is None or delivery_date is None or final_price is None:
        return None
    return PurchaseDecisionConfirmModel(
        supplierId=supplier_id,
        deliveryDate=delivery_date,
        pricingMode=clean_text(value(payload, 'pricingMode', 'pricing_mode')) or 'supplier_quote',
        suggestedPrice=number(value(payload, 'suggestedPrice', 'suggested_price')),
        finalConfirmedPrice=final_price,
        pricingRemark=text(value(payload, 'pricingRemark', 'pricing_remark', 'remark', 'message')),
    )


def payload_for_callback(
    payload: dict[str, Any],
    *,
    idempotency_key: str,
    operator_user_id: int | None,
    operator_name: str | None,
    event_type: str,
) -> dict[str, Any]:
    return {
        **payload,
        'eventId': payload.get('eventId') or payload.get('event_id') or idempotency_key,
        'eventType': event_type,
        'operatorUserId': operator_user_id,
        'operatorName': operator_name,
    }


def idempotency_key(action_name: str, payload: dict[str, Any]) -> str:
    explicit = text(value(payload, 'idempotencyKey', 'idempotency_key', 'eventId', 'event_id'))
    if explicit:
        return explicit
    parts = [action_name]
    for key in (
        'requestKey',
        'request_key',
        'dispatchId',
        'dispatch_id',
        'orderSupplierId',
        'order_supplier_id',
        'orderId',
        'order_id',
        'groupId',
        'group_id',
        'supplierId',
        'supplier_id',
        'taskId',
        'task_id',
        'deliveryNo',
        'delivery_no',
        'shipmentNo',
        'shipment_no',
        'logisticsNo',
        'logistics_no',
        'trackingNo',
        'tracking_no',
    ):
        item = text(value(payload, key))
        if item:
            parts.append(item)
    for path in (
        'delivery.deliveryNo',
        'delivery.delivery_no',
        'delivery.logisticsNo',
        'delivery.logistics_no',
        'shipment.deliveryNo',
        'shipment.logisticsNo',
        'reply.delivery.deliveryNo',
        'reply.delivery.logisticsNo',
        'reply.shipment.deliveryNo',
        'reply.shipment.logisticsNo',
    ):
        item = text(first_path(payload, path))
        if item:
            parts.append(item)
    if len(parts) > 1:
        return '|'.join(parts)
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
    ).hexdigest()[:24]
    return f'{action_name}|{fingerprint}'


def supplier_reply_type(payload: dict[str, Any]) -> str | None:
    explicit = first_path(
        payload,
        'replyType',
        'reply_type',
        'actionType',
        'action_type',
        'reply.replyType',
        'reply.reply_type',
        'reply.actionType',
        'reply.action_type',
    )
    mapped = map_supplier_reply_type(explicit)
    if mapped:
        return mapped
    accepted = first_path(payload, 'reply.accepted', 'accepted')
    if accepted is False:
        return 'reject_order'
    if has_any(
        payload,
        'finalConfirmedPrice',
        'totalPrice',
        'quoteAmount',
        'linePrices',
        'reply.finalConfirmedPrice',
        'reply.totalPrice',
        'reply.quoteAmount',
        'reply.linePrices',
    ):
        return 'quote_submit'
    if accepted is True:
        return 'accept_order'
    if first_path(payload, 'shipped', 'isShipped', 'reply.shipped', 'reply.isShipped') is True:
        return 'ship_order'
    if has_any(
        payload,
        'deliveryNo',
        'delivery_no',
        'logisticsNo',
        'logistics_no',
        'deliveryDetails',
        'delivery_details',
        'detailList',
        'detail_list',
        'shipment.detailList',
        'shipment.details',
        'reply.delivery.detailList',
        'reply.delivery.details',
    ):
        return 'ship_order'
    return None


def map_supplier_reply_type(value: Any) -> str | None:
    normalized = str(value or '').strip().lower().replace('.', '_').replace('-', '_')
    return {
        'quote': 'quote_submit',
        'quote_submit': 'quote_submit',
        'supplier_quote': 'quote_submit',
        'supplier_quote_submit': 'quote_submit',
        'accept': 'accept_order',
        'accepted': 'accept_order',
        'accept_order': 'accept_order',
        'order_accept': 'accept_order',
        'reject': 'reject_order',
        'rejected': 'reject_order',
        'reject_order': 'reject_order',
        'order_reject': 'reject_order',
        'ship': 'ship_order',
        'shipped': 'ship_order',
        'shipping': 'ship_order',
        'shipment': 'ship_order',
        'delivery': 'ship_order',
        'delivery_submit': 'ship_order',
        'supplier_delivery': 'ship_order',
        'ship_order': 'ship_order',
        'order_ship': 'ship_order',
    }.get(normalized)


def value(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in payload:
            return payload.get(key)
    return None


def first_path(payload: dict[str, Any], *paths: str) -> Any:
    for path in paths:
        current: Any = payload
        for part in path.split('.'):
            if not isinstance(current, dict) or part not in current:
                current = None
                break
            current = current.get(part)
        if present(current):
            return current
    return None


def has_any(payload: dict[str, Any], *paths: str) -> bool:
    return any(first_path(payload, path) is not None for path in paths)


def first_dict(payload: dict[str, Any], *paths: str) -> dict[str, Any] | None:
    for path in paths:
        item = first_path(payload, path)
        if isinstance(item, dict):
            return item
    return None


def first_list(payload: dict[str, Any], *paths: str) -> list[Any] | None:
    for path in paths:
        item = first_path(payload, path)
        if isinstance(item, list):
            return item
    return None


def present(value: Any) -> bool:
    if value in (None, ''):
        return False
    if isinstance(value, (dict, list)) and not value:
        return False
    return True


def text(value: Any) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None


def clean_text(value: Any) -> str:
    return text(value) or ''


def as_int(value: Any) -> int | None:
    try:
        return int(value) if value not in (None, '') else None
    except (TypeError, ValueError):
        return None


def number(value: Any) -> float | None:
    try:
        return float(value) if value not in (None, '') else None
    except (TypeError, ValueError):
        return None


def parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None


def summary(payload: dict[str, Any], event_type: str) -> str:
    item = payload.get('summary') or payload.get('message') or payload.get('remark') or payload.get('reason')
    return str(item).strip() if item else f'采购 AI 当前用户动作: {event_type}'
