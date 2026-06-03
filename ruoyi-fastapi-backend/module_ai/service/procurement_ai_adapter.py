from __future__ import annotations

import os
from datetime import datetime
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
        headers = {'x-admin-token': cls._admin_token()} if admin else None
        url = f'{base_url}{path}'
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.request(method, url, params=params, json=json, headers=headers)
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
            'callbackUrl': 'demo://management-system-procurement-callback',
            'demoOptions': {
                'autoAwardAfterQuote': False,
                'procurementGroupKey': external_inquiry_id,
            },
            'items': items,
            'attachments': [],
        }
        result = await cls._request('POST', '/api/procurement/inquiries', json=payload)
        return cls._unwrap_list(result, 'orders', 'data', 'rows')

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
        sender: dict[str, Any],
        content: str,
        attachments: list[dict],
    ) -> ProcurementAiConversationMessageModel:
        del attachments
        payload = await cls._request(
            'POST',
            f'/api/admin/supplier-sessions/{external_session_id}/messages',
            json={'content': content},
            admin=True,
        )
        data = payload if isinstance(payload, dict) else {}
        return ProcurementAiConversationMessageModel(
            id=str(data.get('message_id') or data.get('id') or f'{external_session_id}-{int(datetime.now().timestamp() * 1000)}'),
            role=sender.get('role') or 'supplier',
            sender_name=sender.get('userName') or sender.get('user_name'),
            content=data.get('message') or content,
            attachments=[],
            created_at=datetime.now(),
        )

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
            created_at=created_at,
        )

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
