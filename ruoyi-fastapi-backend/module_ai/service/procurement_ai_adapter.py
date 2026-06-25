from __future__ import annotations

import os
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import httpx

from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import ProcurementAiConversationMessageModel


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
    def _callback_base_url(cls) -> str:
        return os.getenv('PROCUREMENT_AI_CALLBACK_BASE_URL', 'http://127.0.0.1:9099').strip().rstrip('/')

    @classmethod
    def _callback_url(cls, path: str = 'events') -> str:
        return f"{cls._callback_base_url()}/api/agent/procurement/{path.strip('/')}"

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
        json_payload = cls._json_safe_payload(json) if json is not None else None
        try:
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                response = await client.request(method, url, params=params, json=json_payload, headers=headers or None)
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
    def _unwrap_list(cls, payload: Any, *keys: str) -> list[dict[str, Any]]:
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        if isinstance(payload, dict):
            for key in keys:
                value = payload.get(key)
                if isinstance(value, list):
                    return [item for item in value if isinstance(item, dict)]
        return []

    @classmethod
    async def _request_raw(cls, method: str, path: str, *, admin: bool = False) -> httpx.Response:
        base_url = cls._base_url()
        if not base_url:
            raise ServiceException(message='Procurement AI service base url is not configured')
        headers = {'x-admin-token': cls._admin_token()} if admin else None
        url = f'{base_url}{path}'
        try:
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                response = await client.request(method, url, headers=headers)
        except httpx.RequestError as exc:
            raise ServiceException(message=f'Procurement AI service unavailable: {exc}') from exc
        if response.status_code >= 400:
            raise ServiceException(message=f'Procurement AI call failed: HTTP {response.status_code} {response.text[:200]}')
        return response

    @classmethod
    async def list_orders(
        cls,
        *,
        supplier_code: str | None = None,
        external_inquiry_id: str | None = None,
    ) -> list[dict[str, Any]]:
        params = {
            'supplierCode': supplier_code or None,
            'externalInquiryId': external_inquiry_id or None,
        }
        payload = await cls._request('GET', '/api/external/procurement-orders', params=params)
        return cls._unwrap_list(payload, 'data', 'orders', 'rows')

    @classmethod
    async def get_order(
        cls,
        *,
        order_id: str,
        supplier_code: str | None = None,
        external_inquiry_id: str | None = None,
    ) -> dict[str, Any]:
        rows = await cls.list_orders(supplier_code=supplier_code, external_inquiry_id=external_inquiry_id)
        for row in rows:
            if str(row.get('id') or '') == str(order_id):
                return row
        raise ServiceException(message='Procurement AI order not found')

    @classmethod
    async def list_suppliers(cls) -> list[dict[str, Any]]:
        payload = await cls._request('GET', '/api/procurement/suppliers')
        return cls._unwrap_list(payload, 'data', 'suppliers', 'rows')

    @classmethod
    async def create_inquiry(
        cls,
        *,
        supplier_code: str,
        request_key: str,
        external_inquiry_id: str,
        category: str,
        delivery_due_at: datetime | None,
        items: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        payload = {
            'requestKey': request_key,
            'externalInquiryId': external_inquiry_id,
            'supplierCodes': [supplier_code],
            'category': category or 'hardware',
            'deliveryDueAt': delivery_due_at.isoformat() if delivery_due_at else None,
            'callbackUrl': cls._callback_url(),
            'demoOptions': {
                'autoAwardAfterQuote': False,
                'procurementGroupKey': external_inquiry_id,
                'flowType': 'inquiry',
            },
            'items': items,
            'attachments': [],
        }
        result = await cls._request('POST', '/api/procurement/inquiries', json=payload)
        return cls._unwrap_list(result, 'orders', 'data', 'rows')

    @classmethod
    async def create_order(
        cls,
        *,
        supplier_code: str,
        supplier_name: str,
        request_key: str,
        external_inquiry_id: str,
        category: str,
        delivery_due_at: datetime | None,
        items: list[dict[str, Any]],
        demo_options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = {
            'requestKey': request_key,
            'externalInquiryId': external_inquiry_id,
            'supplierCode': supplier_code,
            'supplierName': supplier_name,
            'category': category or 'hardware',
            'deliveryDueAt': delivery_due_at.isoformat() if delivery_due_at else datetime.now().isoformat(),
            'callbackUrl': cls._callback_url(),
            'demoOptions': demo_options or {},
            'items': [
                {
                    'lineNo': str(item.get('lineNo') or index + 1),
                    'partName': item.get('partName') or '采购物料',
                    'spec': item.get('spec') or '',
                    'quantity': item.get('quantity') or 1,
                    'unit': item.get('unit') or '件',
                }
                for index, item in enumerate(items)
            ],
            'attachments': [],
        }
        for payload_item, source_item in zip(payload['items'], items):
            if source_item.get('unitPrice') is not None:
                payload_item['unitPrice'] = source_item.get('unitPrice')
            for key in ('totalAmount', 'weight', 'steelBaseAmount', 'steelLongFeeAmount'):
                if source_item.get(key) is not None:
                    payload_item[key] = source_item.get(key)
        result = await cls._request('POST', '/api/external/procurement-orders', json=payload)
        return result if isinstance(result, dict) else {}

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
        supplier_payloads: dict[int, dict[str, Any]] | None = None,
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
            'suppliers': cls._decision_group_suppliers(
                detail,
                order_type=order_type,
                supplier_payloads=supplier_payloads,
            ),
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
    async def submit_quote(
        cls,
        *,
        order_id: str,
        items: list[dict[str, Any]],
        remark: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            'deliveryDays': 1,
            'remark': remark or '管理系统已有价格，等待采购方确认下单。',
            'items': items,
        }
        result = await cls._request('POST', f'/api/procurement-orders/{order_id}/quote', json=payload)
        return result if isinstance(result, dict) else {}

    @classmethod
    async def award_order(cls, order_id: str) -> dict[str, Any]:
        result = await cls._request('POST', f'/api/procurement-orders/{order_id}/award', json={})
        return result if isinstance(result, dict) else {}

    @classmethod
    async def confirm_quote_draft(cls, *, order_id: str, confirmed: bool) -> dict[str, Any]:
        result = await cls._request(
            'POST',
            f'/api/procurement-orders/{order_id}/quote-draft/confirm',
            json={'confirmed': bool(confirmed)},
        )
        return result if isinstance(result, dict) else {}

    @classmethod
    async def confirm_supplier_order(
        cls,
        *,
        order_id: str,
        accepted: bool,
        reason: str | None = None,
    ) -> dict[str, Any]:
        result = await cls._request(
            'POST',
            f'/api/procurement-orders/{order_id}/confirm',
            json={'accepted': bool(accepted), 'reason': reason},
        )
        return result if isinstance(result, dict) else {}

    @classmethod
    async def upload_session_file(
        cls,
        *,
        external_session_id: str,
        filename: str,
        content: bytes,
        content_type: str | None,
        purpose: str = 'source',
    ) -> dict[str, Any]:
        base_url = cls._base_url()
        if not base_url:
            raise ServiceException(message='Procurement AI service base url is not configured')
        url = f'{base_url}/api/sessions/{external_session_id}/files'
        files = {'file': (filename, content, content_type or 'application/octet-stream')}
        data = {'purpose': purpose or 'source'}
        try:
            async with httpx.AsyncClient(timeout=120.0, trust_env=False) as client:
                response = await client.post(url, data=data, files=files)
        except httpx.RequestError as exc:
            raise ServiceException(message=f'Procurement AI file upload failed: {exc}') from exc
        if response.status_code >= 400:
            raise ServiceException(message=f'Procurement AI file upload failed: HTTP {response.status_code} {response.text[:200]}')
        try:
            payload = response.json()
        except ValueError as exc:
            raise ServiceException(message='Procurement AI upload response is not JSON') from exc
        return payload if isinstance(payload, dict) else {}

    @classmethod
    async def download_supplier_document(cls, document_id: str) -> tuple[bytes, str, str]:
        response = await cls._request_raw('GET', f'/api/supplier-documents/{document_id}/download')
        content_type = response.headers.get('content-type') or 'application/octet-stream'
        filename = cls._filename_from_content_disposition(response.headers.get('content-disposition')) or f'{document_id}.xlsx'
        return response.content, content_type, filename

    @classmethod
    async def sync_supplier(
        cls,
        *,
        supplier_code: str,
        supplier_name: str,
        category: str,
        contact_phone: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            'supplierCode': supplier_code,
            'supplierName': supplier_name,
            'requestKey': request_key,
            'externalInquiryId': external_inquiry_id,
            'category': category or 'hardware',
            'contactPhone': contact_phone,
            'isDemo': True,
            'isActive': True,
        }
        try:
            result = await cls._request(
                'POST',
                '/api/admin/procurement/suppliers/sync',
                json=payload,
                admin=True,
            )
        except ServiceException as exc:
            if 'HTTP 404' in str(exc) or 'HTTP 405' in str(exc):
                return {}
            raise
        return result if isinstance(result, dict) else {}

    @classmethod
    async def resolve_supplier_session(
        cls,
        *,
        supplier_code: str,
        supplier_name: str,
        request_key: str,
        external_inquiry_id: str,
        category: str,
        contact_phone: str | None,
    ) -> dict[str, Any]:
        payload = {
            'supplierCode': supplier_code,
            'supplierName': supplier_name,
            'category': category or 'hardware',
            'contactPhone': contact_phone,
            'isDemo': True,
            'isActive': True,
        }
        result = await cls._request(
            'POST',
            '/api/admin/procurement/supplier-session',
            json=payload,
            admin=True,
        )
        data = result if isinstance(result, dict) else {}
        state = data.get('state') if isinstance(data.get('state'), dict) else {}
        procurement = state.get('procurement') if isinstance(state.get('procurement'), dict) else {}
        return {
            'session_id': data.get('session_id') or data.get('sessionId'),
            'supplier_code': procurement.get('supplier_code') or supplier_code,
            'supplier_name': procurement.get('supplier_name') or supplier_name,
            'external_inquiry_id': external_inquiry_id,
            'request_key': request_key,
            'status': 'pending_launch',
        }

    @classmethod
    async def resolve_order_session(
        cls,
        *,
        supplier_code: str,
        supplier_name: str,
        request_key: str,
        external_inquiry_id: str,
        category: str,
        contact_phone: str | None,
        delivery_due_at: datetime | None,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        await cls.sync_supplier(
            supplier_code=supplier_code,
            supplier_name=supplier_name,
            category=category,
            contact_phone=contact_phone,
        )
        existing = await cls.list_orders(supplier_code=supplier_code, external_inquiry_id=external_inquiry_id)
        for order in existing:
            if (order.get('supplier_code') or order.get('supplierCode')) == supplier_code:
                return order
        created = await cls.create_inquiry(
            supplier_code=supplier_code,
            request_key=request_key,
            external_inquiry_id=external_inquiry_id,
            category=category,
            delivery_due_at=delivery_due_at,
            items=items,
        )
        for order in created:
            if (order.get('supplier_code') or order.get('supplierCode')) == supplier_code:
                return order
        raise ServiceException(message='采购 AI 服务未返回供应商会话')

    @classmethod
    async def resolve_direct_order_session(
        cls,
        *,
        supplier_code: str,
        supplier_name: str,
        request_key: str,
        external_inquiry_id: str,
        category: str,
        contact_phone: str | None,
        delivery_due_at: datetime | None,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        await cls.sync_supplier(
            supplier_code=supplier_code,
            supplier_name=supplier_name,
            category=category,
            contact_phone=contact_phone,
        )
        existing = await cls.list_orders(supplier_code=supplier_code, external_inquiry_id=external_inquiry_id)
        order = next(
            (
                row
                for row in existing
                if (row.get('supplier_code') or row.get('supplierCode')) == supplier_code
            ),
            None,
        )
        if order is None:
            order = await cls.create_order(
                supplier_code=supplier_code,
                supplier_name=supplier_name,
                request_key=request_key,
                external_inquiry_id=external_inquiry_id,
                category=category,
                delivery_due_at=delivery_due_at,
                items=items,
                demo_options={
                    'autoAwardAfterQuote': False,
                    'procurementGroupKey': external_inquiry_id,
                    'source': 'management-system-direct-order',
                    'flowType': 'priced_direct_order',
                },
            )

        status = cls._value(order, 'status')
        if status in {'awarded', 'order_accepted', 'order_rejected'}:
            return order

        order_id = cls._value(order, 'id')
        if not order_id:
            raise ServiceException(message='采购 AI 服务未返回外部订单ID，无法进入接单流程')
        return order

    @classmethod
    def _build_quote_items(cls, external_order: dict[str, Any], priced_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        external_items = cls._value(external_order, 'items') or []
        if not isinstance(external_items, list):
            return []
        price_by_line = {
            str(item.get('lineNo') or item.get('line_no') or index + 1): item.get('unitPrice')
            for index, item in enumerate(priced_items)
        }
        quote_items: list[dict[str, Any]] = []
        for external_item in external_items:
            if not isinstance(external_item, dict):
                continue
            item_id = cls._value(external_item, 'id')
            line_no = str(cls._value(external_item, 'lineNo', 'line_no') or '')
            unit_price = price_by_line.get(line_no)
            if not item_id or unit_price is None:
                continue
            quote_items.append(
                {
                    'itemId': str(item_id),
                    'canMake': 'yes',
                    'unitPrice': unit_price,
                    'remark': '管理系统已有价格',
                }
            )
        return quote_items

    @classmethod
    async def list_messages(cls, external_session_id: str) -> list[ProcurementAiConversationMessageModel]:
        payload = await cls._request(
            'GET',
            f'/api/admin/supplier-sessions/{external_session_id}/events/snapshot',
            admin=True,
        )
        events = cls._unwrap_list(payload, 'data', 'events', 'rows')
        messages: list[ProcurementAiConversationMessageModel] = []
        for index, event in enumerate(events):
            message = cls._event_to_message(event, index)
            if message:
                messages.append(message)
        return messages

    @classmethod
    async def send_message(
        cls,
        *,
        external_session_id: str,
        external_order_id: str | None = None,
        sender: dict[str, Any],
        content: str,
        attachments: list[dict],
    ) -> ProcurementAiConversationMessageModel:
        del attachments
        payload = await cls._request(
            'POST',
            f'/api/admin/supplier-sessions/{external_session_id}/messages',
            json={
                'content': content,
                'orderId': external_order_id,
                'actorRole': cls._actor_role(sender),
            },
            admin=True,
        )
        data = payload if isinstance(payload, dict) else {}
        return ProcurementAiConversationMessageModel(
            id=str(data.get('message_id') or data.get('id') or f'{external_session_id}-{int(datetime.now().timestamp() * 1000)}'),
            role=sender.get('role') or 'supplier',
            sender_name=sender.get('userName') or sender.get('user_name'),
            content=data.get('message') or content,
            attachments=[],
            ui_artifact=None,
            created_at=datetime.now(),
        )

    @classmethod
    def _actor_role(cls, sender: dict[str, Any]) -> str:
        role = str(sender.get('role') or '').strip().lower()
        if role in {'buyer', 'purchase', 'purchaser'}:
            return 'buyer'
        if role in {'supplier', 'vendor'}:
            return 'supplier'
        if role in {'ai_admin', 'admin'}:
            return 'admin'
        return 'supplier'

    @classmethod
    def _event_to_message(cls, event: dict[str, Any], index: int) -> ProcurementAiConversationMessageModel | None:
        event_type = str(event.get('type') or event.get('event') or '')
        if isinstance(event.get('data'), dict):
            data = event.get('data') or {}
        elif isinstance(event.get('payload'), dict):
            data = event.get('payload') or {}
        else:
            data = {}
        content = (
            event.get('content')
            or event.get('message')
            or data.get('content')
            or data.get('message')
            or data.get('text')
        )
        if not content or 'delta' in event_type:
            return None
        role = event.get('role') or data.get('role')
        if not role:
            if 'assistant' in event_type:
                role = 'assistant'
            elif 'user' in event_type:
                role = 'supplier'
            else:
                role = 'system'
        created_at = cls._parse_datetime(
            event.get('created_at')
            or event.get('createdAt')
            or event.get('timestamp')
            or data.get('created_at')
            or data.get('createdAt')
        )
        return ProcurementAiConversationMessageModel(
            id=str(event.get('id') or event.get('event_id') or event.get('seq') or f'event-{index}'),
            role=str(role),
            sender_name=event.get('sender_name') or event.get('senderName') or data.get('sender_name') or data.get('senderName'),
            content=str(content),
            attachments=data.get('attachments') if isinstance(data.get('attachments'), list) else [],
            ui_artifact=cls._ui_artifact(event, data),
            created_at=created_at,
        )

    @classmethod
    def _ui_artifact(cls, event: dict[str, Any], data: dict[str, Any]) -> dict[str, Any] | None:
        artifact = (
            event.get('ui_artifact')
            or event.get('uiArtifact')
            or data.get('ui_artifact')
            or data.get('uiArtifact')
        )
        return artifact if isinstance(artifact, dict) else None

    @classmethod
    def _filename_from_content_disposition(cls, value: str | None) -> str | None:
        if not value:
            return None
        match = re.search(r"filename\*=UTF-8''([^;]+)", value, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip('"')
        match = re.search(r'filename="?([^";]+)"?', value, flags=re.IGNORECASE)
        return match.group(1) if match else None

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
    def _decision_group_suppliers(
        cls,
        detail: Any,
        *,
        order_type: str,
        supplier_payloads: dict[int, dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        candidates = cls._attr(detail, 'candidates') or []
        rows = [cls._model_dict(item) for item in candidates if item is not None]
        supplier_payloads = supplier_payloads or {}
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
            supplier_id = cls._as_int(partner_id)
            supplier_extra = supplier_payloads.get(supplier_id or -1, {}) if supplier_payloads else {}
            suppliers.append(
                cls._drop_empty(
                    {
                        'externalSupplierId': supplier_id,
                        'supplierId': supplier_id,
                        'partnerId': supplier_id,
                        'supplierCode': f'ERP-PARTNER-{partner_id}' if partner_id is not None else None,
                        'supplierName': partner_name or f'ERP供应商{index}',
                        'priorityIndex': index if str(order_type).lower() in {'purchase', 'order', 'acceptance'} else priority,
                        'rank': priority,
                        'price': cls._value(item, 'price'),
                        'matchScore': cls._value(item, 'matchScore', 'match_score'),
                        'totalScore': cls._value(item, 'totalScore', 'total_score'),
                        'rankingReason': cls._value(item, 'rankingReason', 'ranking_reason'),
                        **supplier_extra,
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

    @classmethod
    def _json_safe_payload(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: cls._json_safe_payload(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [cls._json_safe_payload(item) for item in value]
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if hasattr(value, 'model_dump'):
            return cls._json_safe_payload(value.model_dump(mode='json', by_alias=True))
        if hasattr(value, 'dict'):
            return cls._json_safe_payload(value.dict())
        return value

    @classmethod
    def _parse_datetime(cls, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if value is None:
            return None
        text = str(value).replace('Z', '+00:00')
        try:
            return datetime.fromisoformat(text)
        except ValueError:
            return None
