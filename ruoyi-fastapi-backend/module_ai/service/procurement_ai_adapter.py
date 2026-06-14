from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import httpx

from exceptions.exception import ServiceException


class ProcurementAiAdapter:
    """HTTP boundary for the external aiduihua procurement AI service."""

    PROVIDER = 'aiduihua'

    @classmethod
    def _base_url(cls) -> str:
        return os.getenv('PROCUREMENT_AI_BASE_URL', 'http://127.0.0.1:19080').strip().rstrip('/')

    @classmethod
    def _admin_token(cls) -> str:
        return os.getenv('PROCUREMENT_AI_ADMIN_TOKEN', 'change-me').strip()

    @classmethod
    async def _request(
        cls,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        admin: bool = False,
    ) -> Any:
        base_url = cls._base_url()
        if not base_url:
            raise ServiceException(message='采购 AI 服务地址未配置')
        headers = {}
        token = cls._admin_token()
        if token:
            headers['x-procurement-token'] = token
            if admin:
                headers['x-admin-token'] = token
        url = f'{base_url}{path}'
        try:
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                response = await client.request(method, url, params=params, json=json, headers=headers or None)
        except httpx.RequestError as exc:
            raise ServiceException(message=f'采购 AI 服务不可用：{exc}') from exc
        if response.status_code >= 400:
            raise ServiceException(message=f'采购 AI 服务调用失败：HTTP {response.status_code} {response.text[:200]}')
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise ServiceException(message='采购 AI 服务返回内容不是 JSON') from exc

    @classmethod
    async def health_check(cls) -> dict[str, Any]:
        payload = await cls._request('GET', '/health', admin=False)
        return payload if isinstance(payload, dict) else {'status': 'ok', 'data': payload}

    @classmethod
    async def push_decision_group_task(
        cls,
        *,
        detail: Any,
        order_type: str,
        request_key: str | None = None,
        external_order_id: str | int | None = None,
        order_no: str | None = None,
        price_status: str | None = None,
        extra_payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = {
            'requestKey': request_key or cls._decision_group_request_key(detail, order_type),
            'orderType': order_type,
            'externalOrderId': str(external_order_id or cls._attr(detail, 'group_id') or ''),
            'externalOrderNo': cls._text(cls._attr(detail, 'group_no')),
            'orderNo': order_no or cls._text(cls._attr(detail, 'order_no')) or cls._text(cls._attr(detail, 'group_no')),
            'requestNo': cls._text(cls._attr(detail, 'request_no')),
            'priceStatus': price_status or cls._decision_group_price_status(detail),
            'details': cls._decision_group_details(detail),
            'suppliers': cls._decision_group_suppliers(detail, order_type=order_type),
            'payload': {
                'source': 'erp_decision_group',
                'groupId': cls._attr(detail, 'group_id'),
                'groupNo': cls._attr(detail, 'group_no'),
                'bizType': cls._attr(detail, 'biz_type'),
                'moldNo': cls._attr(detail, 'mold_no'),
                'receiveMode': cls._attr(detail, 'receive_mode'),
                'receiveSiteId': cls._attr(detail, 'receive_site_id'),
                'receiveSiteName': cls._attr(detail, 'receive_site_name'),
                'deliveryDate': cls._iso(cls._attr(detail, 'delivery_date')),
                'pricingMode': cls._attr(detail, 'pricing_mode'),
                'finalConfirmedPrice': cls._attr(detail, 'final_confirmed_price'),
                **(extra_payload or {}),
            },
        }
        payload = cls._drop_empty(payload)
        if not payload.get('suppliers'):
            raise ServiceException(message='采购 AI 推送缺少候选供应商')
        result = await cls._request('POST', '/api/external/procurement-orders', json=payload)
        return result if isinstance(result, dict) else {}

    @classmethod
    def _value(cls, payload: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in payload:
                return payload.get(key)
        return None

    @classmethod
    def _decision_group_request_key(cls, detail: Any, order_type: str) -> str:
        group_id = cls._attr(detail, 'group_id') or cls._attr(detail, 'groupId')
        group_no = cls._attr(detail, 'group_no') or cls._attr(detail, 'groupNo')
        suffix = 'purchase' if str(order_type).lower() in {'purchase', 'order', 'acceptance'} else 'quote'
        return f'erp-decision-group:{group_id or group_no}:{suffix}'

    @classmethod
    def _decision_group_price_status(cls, detail: Any) -> str:
        return 'priced' if cls._attr(detail, 'final_confirmed_price') is not None else 'unpriced'

    @classmethod
    def _decision_group_details(cls, detail: Any) -> list[dict[str, Any]]:
        rows = cls._attr(detail, 'details') or []
        normalized = []
        for index, item in enumerate(rows if isinstance(rows, list) else [], start=1):
            row = cls._model_dict(item)
            normalized.append(
                cls._drop_empty(
                    {
                        'lineNo': index,
                        'requestDetailId': cls._value(row, 'requestDetailId', 'request_detail_id'),
                        'materialNo': cls._value(row, 'materialNo', 'material_no'),
                        'materialName': cls._value(row, 'materialName', 'material_name'),
                        'specification': cls._value(row, 'specification'),
                        'materialMark': cls._value(row, 'materialMark', 'material_mark'),
                        'partName': cls._value(row, 'partName', 'part_name'),
                        'quantity': cls._value(row, 'groupQuantity', 'group_quantity', 'quantity'),
                        'weight': cls._value(row, 'weight'),
                        'splitWeight': cls._value(row, 'splitWeight', 'split_weight'),
                        'unitPrice': cls._value(row, 'unitPrice', 'unit_price'),
                        'totalPrice': cls._value(row, 'totalPrice', 'total_price'),
                        'steelBaseUnitPrice': cls._value(row, 'steelBaseUnitPrice', 'steel_base_unit_price'),
                        'steelBaseAmount': cls._value(row, 'steelBaseAmount', 'steel_base_amount'),
                        'steelLongFeePrice': cls._value(row, 'steelLongFeePrice', 'steel_long_fee_price'),
                        'steelLongFeeAmount': cls._value(row, 'steelLongFeeAmount', 'steel_long_fee_amount'),
                    }
                )
            )
        return normalized

    @classmethod
    def _decision_group_suppliers(cls, detail: Any, *, order_type: str) -> list[dict[str, Any]]:
        candidates = cls._attr(detail, 'candidates') or []
        rows = [cls._model_dict(item) for item in candidates if item is not None]
        if str(order_type).lower() in {'purchase', 'order', 'acceptance'}:
            selected_supplier_id = cls._attr(detail, 'supplier_id')
            selected_first = [
                item
                for item in rows
                if selected_supplier_id is not None
                and cls._as_int(cls._value(item, 'partnerId', 'partner_id', 'supplierId', 'supplier_id')) == int(selected_supplier_id)
            ]
            others = [item for item in rows if item not in selected_first]
            rows = selected_first + others
            if not rows and selected_supplier_id is not None:
                rows = [{'partnerId': selected_supplier_id, 'partnerName': cls._attr(detail, 'supplier_name')}]
        suppliers = []
        for index, item in enumerate(rows, start=1):
            partner_id = cls._value(item, 'partnerId', 'partner_id', 'supplierId', 'supplier_id')
            partner_name = cls._value(item, 'partnerName', 'partner_name', 'supplierName', 'supplier_name')
            rank_no = cls._value(item, 'rankNo', 'rank_no', 'priorityIndex', 'priority_index')
            priority = cls._as_int(rank_no) or index
            suppliers.append(
                cls._drop_empty(
                    {
                        'externalSupplierId': cls._as_int(partner_id),
                        'supplierId': cls._as_int(partner_id),
                        'partnerId': cls._as_int(partner_id),
                        'supplierCode': f'ERP-PARTNER-{partner_id}' if partner_id is not None else None,
                        'supplierName': partner_name or f'ERP供应商{index}',
                        'priorityIndex': index if str(order_type).lower() in {'purchase', 'order', 'acceptance'} else priority,
                        'rank': priority,
                        'price': cls._value(item, 'price'),
                        'matchScore': cls._value(item, 'matchScore', 'match_score'),
                        'totalScore': cls._value(item, 'totalScore', 'total_score'),
                        'rankingReason': cls._value(item, 'rankingReason', 'ranking_reason'),
                    }
                )
            )
        return suppliers

    @classmethod
    def _model_dict(cls, value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value
        if hasattr(value, 'model_dump'):
            return value.model_dump(mode='json', by_alias=True)
        if hasattr(value, 'dict'):
            return value.dict()
        return {}

    @classmethod
    def _attr(cls, value: Any, name: str) -> Any:
        if isinstance(value, dict):
            if name in value:
                return value.get(name)
            camel = ''.join([name.split('_')[0], *[part.capitalize() for part in name.split('_')[1:]]])
            return value.get(camel)
        return getattr(value, name, None)

    @classmethod
    def _text(cls, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @classmethod
    def _as_int(cls, value: Any) -> int | None:
        if value is None or value == '':
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _iso(cls, value: Any) -> str | None:
        if isinstance(value, datetime):
            return value.isoformat()
        return cls._text(value)

    @classmethod
    def _drop_empty(cls, payload: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in payload.items() if value not in (None, '')}
