from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestGroupSupplierCandidate
from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
from module_admin.service.procurement_agent_callback_payload_service import ProcurementAgentCallbackPayloadService
from module_admin.service.procurement_agent_callback_resolution_service import ProcurementAgentCallbackResolutionService
from module_admin.service.production_exception_service import ProductionExceptionService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class ProcurementAgentCallbackEventService:
    """Apply ERP-side side effects for normalized Agent procurement callback events."""

    @classmethod
    async def apply_quote_results(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        updates: list[str] = []
        if group is None:
            return ['quote.recorded_without_group']

        quotes = ProcurementAgentCallbackPayloadService.quote_list(payload)
        for quote in quotes:
            partner = await ProcurementAgentCallbackResolutionService.resolve_partner(db, quote)
            supplier_id = ProcurementAgentCallbackPayloadService.as_int(
                ProcurementAgentCallbackPayloadService.value(quote, 'partnerId', 'supplierId', 'externalSupplierId')
            )
            supplier_name = (
                ProcurementAgentCallbackPayloadService.text(
                    ProcurementAgentCallbackPayloadService.value(quote, 'supplierName', 'partnerName')
                )
                or None
            )
            if partner is not None:
                supplier_id = int(partner.id)
                supplier_name = partner.partner_name
            if not supplier_id:
                continue

            price = ProcurementAgentCallbackPayloadService.number(
                ProcurementAgentCallbackPayloadService.value(quote, 'totalPrice', 'quoteAmount', 'price', 'amount')
            )
            result = await db.execute(
                select(PurchaseRequestGroupSupplierCandidate).where(
                    PurchaseRequestGroupSupplierCandidate.split_group_id == int(group.id),
                    PurchaseRequestGroupSupplierCandidate.partner_id == int(supplier_id),
                )
            )
            candidate = result.scalars().first()
            if candidate is None:
                candidate = PurchaseRequestGroupSupplierCandidate(
                    request_id=int(group.request_id),
                    split_group_id=int(group.id),
                    group_uid=group.group_uid,
                    biz_type=group.biz_type,
                    category_name=group.category_name,
                    partner_id=int(supplier_id),
                    partner_name=supplier_name,
                    rank_no=0,
                    price=price,
                    status='quoted',
                    source_type='procurement_ai',
                    metadata_json={'procurementAiQuote': quote},
                    created_at=now,
                    updated_at=now,
                )
                db.add(candidate)
            else:
                candidate.price = price if price is not None else candidate.price
                candidate.status = 'quoted'
                candidate.partner_name = supplier_name or candidate.partner_name
                candidate.metadata_json = {
                    **(candidate.metadata_json or {}),
                    'procurementAiQuote': quote,
                }
                candidate.updated_at = now
            updates.append(f'candidate.{supplier_id}.quoted')

        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
            has_order=bool(group.order_id),
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=bool(group.frozen_flag),
        )
        group.group_status = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
        group.current_stage_code = flow_fields['current_stage_code']
        group.stage_snapshot = flow_fields['stage_snapshot']
        group.abnormal_flag = flow_fields['abnormal_flag']
        group.abnormal_reason = flow_fields['abnormal_reason']
        group.abnormal_note = flow_fields['abnormal_note']
        group.pricing_mode = group.pricing_mode or 'supplier_quote'
        group.pricing_remark = (
            ProcurementAgentCallbackPayloadService.text(
                ProcurementAgentCallbackPayloadService.value(payload, 'remark', 'message')
            )
            or group.pricing_remark
        )
        group.updated_at = now
        updates.append('group.pending_pricing_confirm')
        return updates

    @classmethod
    async def apply_order_acceptance(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        if order is None and group is not None and group.order_id:
            order = await ProcurementAgentCallbackResolutionService.get_order_by_id(db, int(group.order_id))
        if order is None:
            return ['acceptance.recorded_without_order']

        order.supplier_confirm_status = PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
        order.supplier_confirm_time = (
            ProcurementAgentCallbackPayloadService.parse_datetime(
                ProcurementAgentCallbackPayloadService.value(payload, 'acceptedAt', 'confirmedAt')
            )
            or now
        )
        order.supplier_confirm_user_name = (
            ProcurementAgentCallbackPayloadService.text(
                ProcurementAgentCallbackPayloadService.value(payload, 'supplierUserName', 'operatorName')
            )
            or '采购AI'
        )
        order.supplier_confirm_remark = ProcurementAgentCallbackPayloadService.summary(
            payload, 'supplier_order_accepted'
        )[:500]
        expected_date = ProcurementAgentCallbackPayloadService.parse_datetime(
            ProcurementAgentCallbackPayloadService.value(payload, 'deliveryDate', 'expectedDate', 'deliveryDueAt')
        )
        if expected_date is not None:
            order.expected_date = expected_date
        order.updated_at = now
        return ['order.accepted']

    @classmethod
    async def apply_exception_event(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        event_type: str,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
        now: datetime,
    ) -> list[str]:
        updates: list[str] = []
        if order is None and group is not None and group.order_id:
            order = await ProcurementAgentCallbackResolutionService.get_order_by_id(db, int(group.order_id))

        if order is not None and event_type in ProcurementAgentCallbackPayloadService.REJECT_EVENTS.union({'no_supplier_accepted'}):
            order.supplier_confirm_status = PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_REJECTED
            order.supplier_confirm_time = now
            order.supplier_confirm_user_name = (
                ProcurementAgentCallbackPayloadService.text(
                    ProcurementAgentCallbackPayloadService.value(payload, 'supplierUserName')
                )
                or '采购AI'
            )
            order.supplier_confirm_remark = ProcurementAgentCallbackPayloadService.summary(payload, event_type)[:500]
            order.updated_at = now
            updates.append('order.rejected')

        if group is not None:
            target_status = (
                PurchaseStatusRegistry.GROUP_STATUS_SUPPLIER_REJECTED
                if event_type in ProcurementAgentCallbackPayloadService.REJECT_EVENTS
                else PurchaseStatusRegistry.GROUP_STATUS_PENDING_TRANSFER
            )
            flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
                group_status=target_status,
                has_order=bool(group.order_id),
                has_delivery=False,
                has_arrival=False,
                has_inbound=False,
                abnormal_flag=True,
                abnormal_reason=event_type,
                abnormal_note=ProcurementAgentCallbackPayloadService.summary(payload, event_type),
                frozen_flag=bool(group.frozen_flag),
            )
            group.group_status = target_status
            group.current_stage_code = flow_fields['current_stage_code']
            group.stage_snapshot = flow_fields['stage_snapshot']
            group.abnormal_flag = flow_fields['abnormal_flag']
            group.abnormal_reason = flow_fields['abnormal_reason']
            group.abnormal_note = flow_fields['abnormal_note']
            group.updated_at = now
            updates.append(f'group.{target_status}')

        return updates or ['exception.recorded_without_source']

    @classmethod
    async def create_supplier_followup_exception(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        partner: Partner | None,
        order: PurchaseOrder | None,
        group: PurchaseRequestSplitGroup | None,
    ) -> int | None:
        exception_payload = payload.get('exception') if isinstance(payload.get('exception'), dict) else {}

        def pick(*keys: str) -> Any:
            for source in (payload, exception_payload):
                value = ProcurementAgentCallbackPayloadService.value(source, *keys)
                if value not in (None, ''):
                    return value
            return None

        exception_type = ProcurementAgentCallbackPayloadService.text(
            pick('exceptionType', 'exception_type', 'type')
        ) or 'purchase_delay'
        description = (
            ProcurementAgentCallbackPayloadService.text(pick('description', 'remark', 'reason', 'message'))
            or ProcurementAgentCallbackPayloadService.summary(payload, 'supplier_followup_exception')
        )
        order_no = (
            ProcurementAgentCallbackPayloadService.text(
                pick(
                    'orderNo',
                    'order_no',
                    'purchaseOrderNo',
                    'purchase_order_no',
                    'relatedDocNo',
                    'related_doc_no',
                )
            )
            or (order.order_no if order is not None else None)
            or (group.order_no if group is not None else None)
        )
        part_no = ProcurementAgentCallbackPayloadService.text(
            pick('partNo', 'part_no', 'affectedMaterialNo', 'affected_material_no', 'materialNo', 'material_no')
        )
        supplier_name = ProcurementAgentCallbackPayloadService.supplier_name(payload, partner)
        affected_resource = ProcurementAgentCallbackPayloadService.text(pick('affectedResource', 'affected_resource'))
        if not affected_resource:
            material_name = ProcurementAgentCallbackPayloadService.text(
                pick('affectedMaterial', 'affected_material', 'partName', 'part_name', 'materialName', 'material_name')
            )
            affected_resource = ' / '.join(item for item in (supplier_name, material_name or part_no) if item) or None

        result = await ProductionExceptionService.add_production_exception_services(
            db,
            ProductionExceptionSaveModel(
                type=exception_type,
                level=ProcurementAgentCallbackPayloadService.normalize_exception_level(
                    pick('level', 'severity', 'riskLevel', 'risk_level')
                ),
                project_no=ProcurementAgentCallbackPayloadService.text(pick('projectNo', 'project_no')),
                mold_no=ProcurementAgentCallbackPayloadService.text(pick('moldNo', 'mold_no')),
                part_no=part_no,
                affected_resource=affected_resource,
                description=description,
                est_hours=ProcurementAgentCallbackPayloadService.number(
                    pick('estHours', 'est_hours', 'estimatedHours', 'estimated_hours')
                ),
                handle_type='manual_followup',
                source_type='purchase',
                source_module='procurement_ai',
                related_doc_type='purchase_order',
                related_doc_no=order_no,
                related_doc_id=int(order.id) if order is not None and order.id is not None else None,
                related_doc_line_id=ProcurementAgentCallbackPayloadService.as_int(
                    pick('purchaseOrderDetailId', 'purchase_order_detail_id', 'orderDetailId', 'order_detail_id')
                ),
                affected_qty=ProcurementAgentCallbackPayloadService.number(pick('affectedQty', 'affected_qty', 'quantity', 'qty')),
                unit=ProcurementAgentCallbackPayloadService.text(pick('unit', 'uom')),
                object_type='supplier_order',
                object_no=supplier_name or ProcurementAgentCallbackPayloadService.supplier_code(payload, partner),
                owner_dept=ProcurementAgentCallbackPayloadService.text(pick('ownerDept', 'owner_dept')) or '采购',
                owner_user=ProcurementAgentCallbackPayloadService.text(
                    pick('ownerUser', 'owner_user', 'supplierName', 'supplier_name')
                ),
                sub_status='采购处理',
                attachments=ProcurementAgentCallbackPayloadService.json_dumps(pick('attachments', 'files')),
            ),
            auto_commit=False,
        )
        return ProcurementAgentCallbackPayloadService.as_int(result.get('id')) if isinstance(result, dict) else None
