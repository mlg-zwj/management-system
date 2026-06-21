from __future__ import annotations

import sys
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    ProcurementAiActiveOrderSyncResultModel,
    PurchaseSupplierAiConversationResolveModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseSupplierAiConversationActiveSyncService:
    """同步供应商当前活跃采购订单对应的 AI 会话。"""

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
    async def sync_active_supplier_order_conversations_services(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int,
        operator_id: int | None = None,
        operator_name: str | None = None,
        conversation_service=None,
    ) -> ProcurementAiActiveOrderSyncResultModel:
        service = cls._conversation_service(conversation_service)
        result_model = cls._facade_module_attr(
            service,
            'ProcurementAiActiveOrderSyncResultModel',
            ProcurementAiActiveOrderSyncResultModel,
        )
        resolve_model = cls._facade_module_attr(
            service,
            'PurchaseSupplierAiConversationResolveModel',
            PurchaseSupplierAiConversationResolveModel,
        )
        order_query_model = cls._facade_module_attr(service, 'PurchaseOrderPageQueryModel', PurchaseOrderPageQueryModel)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)

        partner = await service._get_partner(db, int(supplier_id))
        from module_admin.service.purchase_order_service import PurchaseOrderService

        accepted_order_ids: list[int] = []
        rejected_order_ids: list[int] = []
        refreshed_conversation_ids: list[str] = []
        tracker = {
            'accepted_order_ids': accepted_order_ids,
            'rejected_order_ids': rejected_order_ids,
        }

        existing_rows = await service._list_supplier_index_rows(db, int(partner.id))
        for row in existing_rows:
            model = service._index_to_model(
                row,
                context={
                    'supplier_id': int(partner.id),
                    'supplier_code': partner.partner_code,
                    'supplier_name': partner.partner_name,
                },
            )
            if model.status in service.HARD_TERMINAL_STATUSES:
                continue
            try:
                refreshed = await service._refresh_external_model(
                    db,
                    model,
                    operator_id=operator_id,
                    operator_name=operator_name,
                    sync_tracker=tracker,
                )
            except Exception:
                continue
            if refreshed.id:
                refreshed_conversation_ids.append(str(refreshed.id))

        query = order_query_model(
            page_num=1,
            page_size=500,
            partner_id=int(partner.id),
            supplier_confirm_status=status_registry.SUPPLIER_CONFIRM_STATUS_ACCEPTED,
        )
        orders = await PurchaseOrderService.get_purchase_order_list_services(db, query, is_page=False)
        active_order_ids: list[int] = []
        closed_order_ids: list[int] = []
        synced_conversation_ids: list[str] = []

        for order in orders:
            order_id = int(service._value(order, 'id') or 0)
            if not order_id:
                continue
            order_status = int(service._value(order, 'status') or 0)
            current_stage_code = str(service._value(order, 'currentStageCode', 'current_stage_code') or '')
            if order_status == status_registry.ORDER_STATUS_CANCELLED:
                closed_order_ids.append(order_id)
                await service._mark_order_conversation_terminal(db, order_id, int(partner.id), 'order_cancelled')
                continue
            if order_status == status_registry.ORDER_STATUS_FINISHED or current_stage_code == 'finish_inbound':
                closed_order_ids.append(order_id)
                await service._mark_order_conversation_terminal(db, order_id, int(partner.id), 'order_finished')
                continue

            active_order_ids.append(order_id)
            try:
                conversation = await service.resolve_services(
                    db,
                    resolve_model(
                        biz_stage='order',
                        order_id=order_id,
                        supplier_id=int(partner.id),
                    ),
                    operator_id=operator_id,
                )
            except Exception:
                continue
            if conversation.id:
                synced_conversation_ids.append(str(conversation.id))

        return result_model(
            active_order_ids=active_order_ids,
            synced_conversation_ids=synced_conversation_ids,
            closed_order_ids=closed_order_ids,
            accepted_order_ids=accepted_order_ids,
            rejected_order_ids=rejected_order_ids,
            refreshed_conversation_ids=refreshed_conversation_ids,
            last_synced_at=datetime.now(),
            has_active_orders=bool(active_order_ids),
        )
