from __future__ import annotations

import sys
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_split_group_do import (
    PurchaseRequestSplitGroup,
    PurchaseRequestSplitGroupDetail,
)
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.vo.purchase_supplier_ai_conversation_vo import (
    PurchaseSupplierAiConversationModel,
    PurchaseSupplierAiConversationResolveModel,
)
from module_admin.service.purchase_decision_service import PurchaseDecisionService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_ai.service.procurement_ai_adapter import ProcurementAiAdapter


class PurchaseSupplierAiConversationResolveService:
    """采购供应商 AI 会话解析与上下文构建。"""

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
    def normalize_stage(cls, stage: str | None, *, conversation_service=None) -> str:
        service = cls._conversation_service(conversation_service)
        normalized = (stage or 'order').strip()
        if normalized not in service.VALID_STAGES:
            raise ServiceException(message='采购会话阶段不正确')
        return normalized

    @classmethod
    async def assert_group_supplier(
        cls,
        db: AsyncSession,
        group_id: int,
        supplier_id: int,
        *,
        conversation_service=None,
    ) -> None:
        service = cls._conversation_service(conversation_service)
        candidate_model = cls._facade_module_attr(
            service,
            'PurchaseRequestGroupSupplierCandidate',
            PurchaseRequestGroupSupplierCandidate,
        )
        decision_service = cls._facade_module_attr(service, 'PurchaseDecisionService', PurchaseDecisionService)
        candidate = await db.execute(
            select(candidate_model.id).where(
                candidate_model.split_group_id == int(group_id),
                candidate_model.partner_id == int(supplier_id),
            )
        )
        if candidate.scalar_one_or_none() is None:
            group = await service._get_group(db, group_id)
            if int(group.supplier_id or 0) == int(supplier_id):
                return
            candidates = await decision_service._get_or_rebuild_group_candidates(db, int(group_id), group)
            for item in candidates:
                partner_id = getattr(item, 'partner_id', None)
                if partner_id is not None and int(partner_id) == int(supplier_id):
                    return
            if int(group.supplier_id or 0) != int(supplier_id):
                raise ServiceException(message='该供应商不属于当前采购决策分组')

    @classmethod
    async def resolve_services(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        *,
        operator_id: int | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel:
        service = cls._conversation_service(conversation_service)
        procurement_ai_adapter = cls._facade_module_attr(service, 'ProcurementAiAdapter', ProcurementAiAdapter)

        stage = service._normalize_stage(payload.biz_stage)
        if stage in {'decision', 'direct_order'}:
            locked_conversation = await service._resolve_locked_group_conversation(db, payload, operator_id=operator_id)
            if locked_conversation is not None:
                return locked_conversation
        context = await service._build_context(db, payload, stage)
        partner = context.get('partner')
        if partner is None:
            supplier_id = int(context.get('supplier_id') or 0)
            if not supplier_id:
                raise ServiceException(message='采购会话缺少供应商信息')
            partner = await service._get_partner(db, supplier_id)
            context['partner'] = partner
        await service._ensure_supplier_user(db, partner, operator_id=operator_id)
        if stage in {'decision', 'direct_order'}:
            external_order = await procurement_ai_adapter.resolve_supplier_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
            )
        else:
            external_order = await procurement_ai_adapter.resolve_order_session(
                supplier_code=context['supplier_code'],
                supplier_name=context['supplier_name'],
                request_key=context['request_key'],
                external_inquiry_id=context['external_inquiry_id'],
                category=context['category'],
                contact_phone=context.get('contact_phone'),
                delivery_due_at=context.get('delivery_due_at'),
                items=context['items'],
            )
        model = service._map_external_order(external_order, context)
        return await service._upsert_conversation_index(db, model)

    @classmethod
    async def resolve_locked_group_conversation(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        *,
        operator_id: int | None,
        conversation_service=None,
    ) -> PurchaseSupplierAiConversationModel | None:
        service = cls._conversation_service(conversation_service)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        resolve_model = cls._facade_module_attr(
            service,
            'PurchaseSupplierAiConversationResolveModel',
            PurchaseSupplierAiConversationResolveModel,
        )

        if not payload.group_id or not payload.supplier_id:
            return None
        group = await service._get_group(db, int(payload.group_id))
        group_status = (getattr(group, 'group_status', None) or '').strip()
        if group_status not in {
            status_registry.GROUP_STATUS_DECISION_CONFIRMED,
            status_registry.GROUP_STATUS_ORDERED,
        }:
            return None

        supplier_id = int(payload.supplier_id)
        selected_supplier_id = int(getattr(group, 'supplier_id', None) or 0)
        if selected_supplier_id and supplier_id == selected_supplier_id:
            if group_status == status_registry.GROUP_STATUS_ORDERED and getattr(group, 'order_id', None):
                return await service.resolve_services(
                    db,
                    resolve_model(
                        biz_stage='order',
                        order_id=int(group.order_id),
                        supplier_id=supplier_id,
                    ),
                    operator_id=operator_id,
                )
            existing_selected = await service._get_index_by_group_supplier(db, int(group.id), supplier_id)
            if existing_selected is not None:
                return await service._refresh_external_model(db, service._index_to_model(existing_selected))
            return None

        existing = await service._get_index_by_group_supplier(db, int(group.id), supplier_id)
        if existing is not None:
            return await service._refresh_external_model(db, service._index_to_model(existing))
        raise ServiceException(message='该采购分组已确认或已生成订单，不再向其他供应商发起询价')

    @classmethod
    async def build_context(
        cls,
        db: AsyncSession,
        payload: PurchaseSupplierAiConversationResolveModel,
        stage: str,
        *,
        conversation_service=None,
    ) -> dict[str, Any]:
        service = cls._conversation_service(conversation_service)
        if stage == 'order':
            if not payload.order_id:
                raise ServiceException(message='订单会话缺少采购订单ID')
            order = await service._get_order(db, payload.order_id)
            supplier_id = int(payload.supplier_id or order.partner_id or 0)
            if not supplier_id:
                raise ServiceException(message='采购订单未绑定供应商')
            if int(order.partner_id or 0) != supplier_id:
                raise ServiceException(message='供应商与采购订单不匹配')
            partner = await service._get_partner(db, supplier_id)
            source_group = await service._get_group_by_order_id(db, int(order.id))
            if source_group and int(source_group.supplier_id or 0) == supplier_id:
                group_items = await service._build_group_items(db, int(source_group.id))
                return {
                    'biz_stage': 'order',
                    'group_id': int(source_group.id),
                    'group_no': source_group.group_no,
                    'order_id': int(order.id),
                    'order_no': order.order_no,
                    'supplier_id': int(partner.id),
                    'supplier_code': partner.partner_code,
                    'supplier_name': order.partner_name or partner.partner_name,
                    'partner': partner,
                    'external_inquiry_id': source_group.group_no,
                    'request_key': f'{source_group.group_no}-{partner.partner_code}',
                    'category': source_group.category_name or partner.category_name or 'hardware',
                    'contact_phone': partner.contact_phone,
                    'delivery_due_at': source_group.delivery_date or order.expected_date,
                    'items': group_items or await service._build_order_items(db, int(order.id)),
                }
            return {
                'biz_stage': 'order',
                'order_id': int(order.id),
                'order_no': order.order_no,
                'supplier_id': int(partner.id),
                'supplier_code': partner.partner_code,
                'supplier_name': order.partner_name or partner.partner_name,
                'partner': partner,
                'external_inquiry_id': order.order_no,
                'request_key': f'{order.order_no}-{partner.partner_code}',
                'category': partner.category_name or 'hardware',
                'contact_phone': partner.contact_phone,
                'delivery_due_at': order.expected_date,
                'items': await service._build_order_items(db, int(order.id)),
            }

        if not payload.group_id:
            raise ServiceException(message='决策会话缺少拆单组ID')
        if not payload.supplier_id:
            raise ServiceException(message='决策会话缺少供应商ID')
        group = await service._get_group(db, payload.group_id)
        supplier_id = int(payload.supplier_id)
        await service._assert_group_supplier(db, int(group.id), supplier_id)
        partner = await service._get_partner(db, supplier_id)
        items = (
            await service._build_group_priced_items(db, group, supplier_id)
            if stage == 'direct_order'
            else await service._build_group_items(db, int(group.id))
        )
        return {
            'biz_stage': stage if stage == 'direct_order' else 'decision',
            'group_id': int(group.id),
            'group_no': group.group_no,
            'order_id': int(group.order_id) if group.order_id else None,
            'order_no': group.order_no,
            'supplier_id': int(partner.id),
            'supplier_code': partner.partner_code,
            'supplier_name': partner.partner_name,
            'partner': partner,
            'external_inquiry_id': group.group_no,
            'request_key': f'{group.group_no}-{partner.partner_code}-direct'
            if stage == 'direct_order'
            else f'{group.group_no}-{partner.partner_code}',
            'category': group.category_name or partner.category_name or 'hardware',
            'contact_phone': partner.contact_phone,
            'delivery_due_at': group.delivery_date,
            'items': items,
        }

    @classmethod
    async def build_order_items(
        cls,
        db: AsyncSession,
        order_id: int,
        *,
        conversation_service=None,
    ) -> list[dict[str, Any]]:
        service = cls._conversation_service(conversation_service)
        order_detail_model = cls._facade_module_attr(service, 'PurchaseOrderDetail', PurchaseOrderDetail)
        result = await db.execute(select(order_detail_model).where(order_detail_model.order_id == int(order_id)))
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': service._number(detail.quantity, default=1),
                'unit': detail.unit or '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def build_group_items(
        cls,
        db: AsyncSession,
        group_id: int,
        *,
        conversation_service=None,
    ) -> list[dict[str, Any]]:
        service = cls._conversation_service(conversation_service)
        group_detail_model = cls._facade_module_attr(
            service,
            'PurchaseRequestSplitGroupDetail',
            PurchaseRequestSplitGroupDetail,
        )
        result = await db.execute(
            select(group_detail_model).where(group_detail_model.group_id == int(group_id))
        )
        details = result.scalars().all()
        return [
            {
                'lineNo': str(index + 1),
                'partName': detail.material_name or detail.part_name or detail.material_no or f'物料{index + 1}',
                'spec': detail.specification or detail.material_mark or '',
                'quantity': service._number(detail.group_quantity, default=1),
                'unit': '件',
            }
            for index, detail in enumerate(details)
        ] or [{'lineNo': '1', 'partName': '采购物料', 'spec': '', 'quantity': 1, 'unit': '件'}]

    @classmethod
    async def build_group_priced_items(
        cls,
        db: AsyncSession,
        group: PurchaseRequestSplitGroup,
        supplier_id: int,
        *,
        conversation_service=None,
    ) -> list[dict[str, Any]]:
        service = cls._conversation_service(conversation_service)
        decision_service = cls._facade_module_attr(service, 'PurchaseDecisionService', PurchaseDecisionService)
        group_detail_model = cls._facade_module_attr(
            service,
            'PurchaseRequestSplitGroupDetail',
            PurchaseRequestSplitGroupDetail,
        )
        result = await db.execute(
            select(group_detail_model).where(group_detail_model.group_id == int(group.id))
        )
        details = result.scalars().all()
        pricing_payload = await decision_service._resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=int(supplier_id),
        )
        priced_rows = pricing_payload.get('detail_rows', [])
        if not priced_rows or any(item.get('unit_price') is None for item in priced_rows):
            raise ServiceException(message='该供应商当前没有完整价格，请先走询价流程')
        return [
            {
                'lineNo': str(index + 1),
                'partName': item.get('material_name') or item.get('part_name') or item.get('material_no') or f'物料{index + 1}',
                'spec': item.get('specification') or item.get('material_mark') or '',
                'quantity': service._number(item.get('group_quantity'), default=1),
                'unit': '件',
                'unitPrice': service._number(item.get('unit_price'), default=0),
                'totalAmount': service._number(item.get('total_price'), default=0),
                'weight': service._number(item.get('split_weight'), default=0),
                'steelBaseAmount': item.get('steel_base_amount'),
                'steelLongFeeAmount': item.get('steel_long_fee_amount'),
            }
            for index, item in enumerate(priced_rows)
        ]
