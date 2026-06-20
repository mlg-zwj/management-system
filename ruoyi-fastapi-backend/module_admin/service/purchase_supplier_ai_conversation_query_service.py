from __future__ import annotations

import sys
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationPageQueryModel,
)
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter
from utils.log_util import logger


class PurchaseSupplierAiConversationQueryService:
    """采购供应商 AI 会话列表、详情和外部投影刷新。"""

    @staticmethod
    def _conversation_service(conversation_service=None):
        if conversation_service is not None:
            return conversation_service
        from module_admin.service.purchase_supplier_ai_conversation_service import PurchaseSupplierAiConversationService

        return PurchaseSupplierAiConversationService

    @staticmethod
    def _facade_module_attr(conversation_service, name: str, fallback):
        if conversation_service is None:
            return fallback
        module_name = getattr(conversation_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierAiConversationPageQueryModel,
        *,
        supplier_id: int | None = None,
        is_page: bool = True,
        conversation_service=None,
    ) -> PageModel[PurchaseSupplierAiConversationModel] | list[PurchaseSupplierAiConversationModel]:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        supplier_code: str | None = None
        local_context: dict[str, Any] = {'biz_stage': query_object.biz_stage or 'order'}

        bound_supplier_id = supplier_id or query_object.supplier_id
        if bound_supplier_id:
            partner = await service._get_partner(db, int(bound_supplier_id))
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )

        external_inquiry_id: str | None = None
        if query_object.order_id:
            order = await service._get_order(db, int(query_object.order_id))
            source_group = await service._get_group_by_order_id(db, int(order.id))
            external_inquiry_id = source_group.group_no if source_group else order.order_no
            local_context.update(
                {
                    'biz_stage': 'order',
                    'order_id': int(order.id),
                    'order_no': order.order_no,
                    'group_id': int(source_group.id) if source_group else None,
                    'group_no': source_group.group_no if source_group else None,
                    'supplier_id': int(order.partner_id) if order.partner_id else local_context.get('supplier_id'),
                    'supplier_name': order.partner_name,
                }
            )
            if not supplier_code and order.partner_id:
                partner = await service._get_partner(db, int(order.partner_id))
                supplier_code = partner.partner_code
                local_context.update({'supplier_code': supplier_code})
        elif query_object.group_id:
            group = await service._get_group(db, int(query_object.group_id))
            external_inquiry_id = group.group_no
            local_context.update(
                {
                    'biz_stage': 'decision',
                    'group_id': int(group.id),
                    'group_no': group.group_no,
                    'order_id': int(group.order_id) if group.order_id else None,
                    'order_no': group.order_no,
                    'supplier_name': group.supplier_name,
                }
            )

        indexed_models = await service._list_index_models(
            db,
            query_object,
            supplier_id=bound_supplier_id,
            context=local_context,
        )
        if indexed_models:
            refreshed_models: list[PurchaseSupplierAiConversationModel] = []
            for item in indexed_models:
                try:
                    refreshed_models.append(await service._refresh_external_model(db, item))
                except ServiceException:
                    refreshed_models.append(item)
            indexed_models = refreshed_models
            indexed_models = service._filter_models(indexed_models, query_object)
            return service._page_models(indexed_models, query_object, is_page=is_page)

        rows = await procurement_ai_adapter.list_orders(
            supplier_code=supplier_code,
            external_inquiry_id=external_inquiry_id,
        )
        models = [service._map_external_order(row, local_context) for row in rows]
        models = service._filter_models(models, query_object)
        return service._page_models(models, query_object, is_page=is_page)

    @classmethod
    async def detail_services(
        cls,
        db: AsyncSession,
        conversation_id: str,
        *,
        supplier_id: int | None = None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        supplier_code = None
        local_context: dict[str, Any] = {}
        if supplier_id is not None:
            partner = await service._get_partner(db, supplier_id)
            supplier_code = partner.partner_code
            local_context.update(
                {
                    'supplier_id': int(partner.id),
                    'supplier_code': supplier_code,
                    'supplier_name': partner.partner_name,
                }
            )
        indexed = await service._get_index_by_session(db, conversation_id, supplier_id=supplier_id)
        if indexed is not None:
            return await service._refresh_external_model(db, service._index_to_model(indexed, context=local_context))
        rows = await procurement_ai_adapter.list_orders(supplier_code=supplier_code)
        for row in rows:
            session_id = service._value(row, 'session_id', 'sessionId')
            if str(session_id or '') == str(conversation_id):
                model = service._map_external_order(row, local_context)
                return await service._upsert_conversation_index(db, model)
        raise ServiceException(message='采购 AI 会话不存在或无权访问')

    @classmethod
    def map_external_order(
        cls,
        external_order: dict[str, Any],
        context: dict[str, Any] | None = None,
        *,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        context = context or {}
        session_id = service._value(external_order, 'session_id', 'sessionId')
        supplier_code = service._value(external_order, 'supplier_code', 'supplierCode') or context.get('supplier_code')
        external_inquiry_id = service._value(external_order, 'external_inquiry_id', 'externalInquiryId') or context.get(
            'external_inquiry_id'
        )
        return PurchaseSupplierAiConversationModel(
            id=str(session_id) if session_id else None,
            biz_stage=context.get('biz_stage') or 'order',
            group_id=context.get('group_id'),
            group_no=context.get('group_no') if context.get('biz_stage') in {'decision', 'direct_order'} else None,
            order_id=context.get('order_id'),
            order_no=context.get('order_no') or external_inquiry_id,
            supplier_id=context.get('supplier_id'),
            supplier_code=supplier_code,
            supplier_name=service._value(external_order, 'supplier_name', 'supplierName') or context.get('supplier_name'),
            external_provider=procurement_ai_adapter.PROVIDER,
            external_session_id=str(session_id) if session_id else None,
            external_order_id=str(service._value(external_order, 'id')) if service._value(external_order, 'id') else None,
            external_inquiry_id=external_inquiry_id,
            request_key=service._value(external_order, 'request_key', 'requestKey'),
            status=service._value(external_order, 'status') or 'unknown',
            created_at=service._parse_datetime(service._value(external_order, 'created_at', 'createdAt')),
            updated_at=service._parse_datetime(service._value(external_order, 'updated_at', 'updatedAt')),
        )

    @classmethod
    async def refresh_external_model(
        cls,
        db: AsyncSession,
        model: PurchaseSupplierAiConversationModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        sync_tracker: dict[str, list[int]] | None = None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        log = cls._facade_module_attr(service, 'logger', logger)
        if model.status in service.HARD_TERMINAL_STATUSES:
            return model
        if not model.external_session_id:
            return model
        rows = await procurement_ai_adapter.list_orders(
            supplier_code=model.supplier_code,
            external_inquiry_id=model.external_inquiry_id,
        )
        for row in rows:
            session_id = str(service._value(row, 'session_id', 'sessionId') or '')
            order_id = str(service._value(row, 'id') or '')
            if session_id == str(model.external_session_id) or (
                model.external_order_id and order_id == str(model.external_order_id)
            ):
                refreshed = service._map_external_order(row, service._model_context(model))
                updated = await service._upsert_conversation_index(db, refreshed)
                try:
                    await service._sync_decision_order_from_external_payload(
                        db,
                        row,
                        fallback_model=updated,
                        operator_id=operator_id,
                        operator_name=operator_name,
                    )
                    refreshed_index = await service._get_index_by_session(db, updated.external_session_id or '')
                    if refreshed_index is not None:
                        updated = service._index_to_model(refreshed_index, fallback=updated)
                except Exception as exc:
                    log.warning(
                        '采购 AI 决策接单状态同步失败: session={} order={} error={}',
                        updated.external_session_id,
                        updated.external_order_id,
                        exc,
                    )
                await service._sync_local_order_confirm_from_conversation(
                    db,
                    updated,
                    operator_id=operator_id,
                    operator_name=operator_name,
                    sync_tracker=sync_tracker,
                )
                return updated
        return model

    @classmethod
    def value(cls, payload: Any, *keys: str) -> Any:
        for key in keys:
            if isinstance(payload, dict) and key in payload:
                return payload.get(key)
            if hasattr(payload, key):
                return getattr(payload, key)
        return None

    @classmethod
    def number(cls, value: Any, *, default: float) -> float:
        if value is None:
            return default
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def parse_datetime(cls, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not value:
            return None
        try:
            return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError:
            return None
