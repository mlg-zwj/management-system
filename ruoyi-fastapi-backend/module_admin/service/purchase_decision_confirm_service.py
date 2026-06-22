from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionConfirmResultModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseDecisionConfirmService:
    """采购决策确认编排。"""

    @classmethod
    async def resolve_confirmed_supplier(
        cls,
        db: AsyncSession,
        group_id: int,
        group,
        payload: PurchaseDecisionConfirmModel,
        *,
        decision_service,
    ) -> tuple[int, str | None]:
        payload_supplier_id = int(payload.supplier_id) if payload.supplier_id is not None else None
        current_supplier_id = (
            int(decision_service._get_group_value(group, 'supplier_id'))
            if decision_service._get_group_value(group, 'supplier_id') is not None
            else None
        )
        current_supplier_name = decision_service._get_group_value(group, 'supplier_name', None)
        if payload_supplier_id is None:
            if current_supplier_id is None:
                raise ValueError('请先选择候选供应商，再确认采购决策')
            return current_supplier_id, current_supplier_name
        if current_supplier_id is not None and payload_supplier_id == current_supplier_id:
            return current_supplier_id, current_supplier_name

        candidates = await decision_service._get_or_rebuild_group_candidates(db, group_id, group)
        matched_candidate = next(
            (
                candidate
                for candidate in candidates
                if getattr(candidate, 'partner_id', None) is not None
                and int(getattr(candidate, 'partner_id')) == payload_supplier_id
            ),
            None,
        )
        if matched_candidate is None:
            raise ValueError('确认供应商必须来自当前拆单组候选供应商')
        return payload_supplier_id, getattr(matched_candidate, 'partner_name', None)

    @classmethod
    async def confirm_group_decision_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionConfirmModel,
        operator_id: int,
        operator_name: str | None = None,
        decision_service,
    ) -> PurchaseDecisionConfirmResultModel:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = decision_service._snapshot_group(group)
        if decision_service._clean_text(group_snapshot.get('group_status')) == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            raise ValueError('已生成采购订单的分组不支持再次确认决策')
        if (
            decision_service._clean_text(group_snapshot.get('group_status'))
            == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
        ):
            raise ValueError('采购决策已完成，不支持再次确认')
        supplier_id, supplier_name = await decision_service._resolve_confirmed_supplier(
            db,
            group_id,
            group_snapshot,
            payload,
        )

        group_no = str(group_snapshot['group_no'])
        now = datetime.now()
        resolved_price_exception = await decision_service._is_price_exception_resolved(
            db,
            group_snapshot=group_snapshot,
            payload=payload,
            supplier_id=supplier_id,
        )
        abnormal_flag = False if resolved_price_exception else bool(group_snapshot.get('abnormal_flag', False))
        abnormal_reason = None if resolved_price_exception else group_snapshot.get('abnormal_reason')
        abnormal_note = None if resolved_price_exception else group_snapshot.get('abnormal_note')
        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=abnormal_flag,
            abnormal_reason=abnormal_reason,
            abnormal_note=abnormal_note,
            frozen_flag=False,
        )
        await PurchaseRequestSplitGroupDao.update_group(
            db,
            group_id,
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
                'supplier_id': supplier_id,
                'supplier_name': supplier_name,
                'delivery_date': payload.delivery_date,
                'pricing_mode': payload.pricing_mode,
                'suggested_price': payload.suggested_price,
                'final_confirmed_price': payload.final_confirmed_price,
                'pricing_remark': decision_service._clean_text(payload.pricing_remark),
                'decision_confirmed_by': operator_id,
                'decision_confirmed_at': now,
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
                'frozen_flag': flow_fields['frozen_flag'],
                'updated_by': operator_id,
                'updated_at': now,
            },
        )
        await PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot(
            db,
            group_id=group_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
        )
        await decision_service._sync_group_request_detail_supplier_confirmation(
            db,
            group_id=group_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            operator_id=operator_id,
        )
        await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, group_id, supplier_id)
        await db.commit()
        return PurchaseDecisionConfirmResultModel(
            group_id=int(group_id),
            group_no=group_no,
            group_status=PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            decision_confirmed_at=now,
        )
