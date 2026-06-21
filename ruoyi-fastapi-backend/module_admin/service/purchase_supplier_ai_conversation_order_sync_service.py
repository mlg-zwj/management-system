from __future__ import annotations

import sys
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroupDetail
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import PurchaseSupplierAiConversationModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import SupplierOrderConfirmModel
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter


class PurchaseSupplierAiConversationOrderSyncService:
    """AI 会话到 ERP 本地订单确认与报价明细同步。"""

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
    async def latest_quote_artifact(
        cls,
        conversation_id: str,
        external_order_id: str | None,
        *,
        conversation_service=None,
    ) -> dict[str, Any] | None:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)
        messages = await procurement_ai_adapter.list_messages(conversation_id)
        for message in reversed(messages):
            artifact = message.ui_artifact if isinstance(message.ui_artifact, dict) else None
            if not artifact:
                continue
            if artifact.get('type') != 'quote_table':
                continue
            if external_order_id and str(artifact.get('orderId') or '') != str(external_order_id):
                continue
            return artifact
        return None

    @classmethod
    async def sync_quote_artifact_to_group_details(
        cls,
        db: AsyncSession,
        group_id: int,
        quote_artifact: dict[str, Any] | None,
        *,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        group_detail_model = cls._facade_module_attr(
            service,
            'PurchaseRequestSplitGroupDetail',
            PurchaseRequestSplitGroupDetail,
        )
        items = quote_artifact.get('items') if isinstance(quote_artifact, dict) else None
        if not isinstance(items, list):
            return
        result = await db.execute(
            select(group_detail_model)
            .where(group_detail_model.group_id == int(group_id))
            .order_by(group_detail_model.sorted_no.asc(), group_detail_model.id.asc())
        )
        details = list(result.scalars().all())
        detail_by_line = {str(index + 1): detail for index, detail in enumerate(details)}
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            detail = detail_by_line.get(str(item.get('lineNo') or index + 1))
            if detail is None:
                continue
            unit_price = item.get('unitPrice')
            total_amount = item.get('totalAmount')
            if unit_price is not None:
                detail.unit_price = service._number(unit_price, default=0)
            if total_amount is not None:
                detail.total_price = service._number(total_amount, default=0)
        await db.flush()

    @classmethod
    async def sync_local_order_confirm_from_conversation(
        cls,
        db: AsyncSession,
        conversation: PurchaseSupplierAiConversationModel,
        *,
        operator_id: int | None = None,
        operator_name: str | None = None,
        sync_tracker: dict[str, list[int]] | None = None,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        supplier_delivery_service = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryService',
            PurchaseSupplierDeliveryService,
        )
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        supplier_order_confirm_model = cls._facade_module_attr(
            service,
            'SupplierOrderConfirmModel',
            SupplierOrderConfirmModel,
        )
        if conversation.status not in {'order_accepted', 'order_rejected'}:
            return
        if not conversation.order_id or not conversation.supplier_id:
            return

        try:
            order = await service._get_order(db, int(conversation.order_id))
        except ServiceException:
            return
        if int(order.partner_id or 0) != int(conversation.supplier_id):
            return

        confirm_user_name = operator_name or 'AI会话同步'
        current_status = int(order.supplier_confirm_status or 0)
        if conversation.status == 'order_accepted':
            if current_status == status_registry.SUPPLIER_CONFIRM_STATUS_ACCEPTED:
                return
            try:
                await supplier_delivery_service._accept_supplier_order_no_commit(
                    db,
                    int(order.id),
                    int(conversation.supplier_id),
                    supplier_order_confirm_model(remark='AI会话确认接单'),
                    operator_id,
                    confirm_user_name,
                )
            except ValueError as exc:
                raise ServiceException(message=str(exc)) from exc
            cls.append_unique(sync_tracker, 'accepted_order_ids', int(order.id))
            return

        if current_status == status_registry.SUPPLIER_CONFIRM_STATUS_REJECTED:
            return
        try:
            await supplier_delivery_service._reject_supplier_order_no_commit(
                db,
                int(order.id),
                int(conversation.supplier_id),
                supplier_order_confirm_model(remark='供应商通过AI会话拒绝接单'),
                operator_id,
                confirm_user_name,
            )
        except ValueError as exc:
            raise ServiceException(message=str(exc)) from exc
        cls.append_unique(sync_tracker, 'rejected_order_ids', int(order.id))

    @staticmethod
    def append_unique(tracker: dict[str, list[int]] | None, key: str, value: int) -> None:
        if tracker is None:
            return
        bucket = tracker.setdefault(key, [])
        if value not in bucket:
            bucket.append(value)
