from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionConfirmResultModel,
    PurchaseDecisionDetailItemModel,
    PurchaseDecisionDetailModel,
    PurchaseDecisionGroupCandidateModel,
    PurchaseDecisionRowModel,
)
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateResultModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_request_supplier_match_service import PurchaseRequestSupplierMatchService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseDecisionService:
    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _build_group_candidate_payloads(
        cls,
        *,
        group_id: int,
        group,
        details: list,
        detail_candidate_map: dict[int, list],
    ) -> list[dict]:
        aggregated: dict[int, dict] = {}
        request_id = int(group.request_id)
        for detail in details:
            detail_id = int(detail.request_detail_id)
            for candidate in detail_candidate_map.get(detail_id, []):
                partner_id = getattr(candidate, 'partner_id', None)
                if partner_id is None:
                    continue
                key = int(partner_id)
                current = aggregated.get(key)
                if not current:
                    current = {
                        'request_id': request_id,
                        'split_group_id': int(group_id),
                        'group_uid': getattr(group, 'group_uid', None),
                        'biz_type': getattr(group, 'biz_type', None),
                        'category_name': getattr(group, 'category_name', None),
                        'partner_id': key,
                        'partner_name': getattr(candidate, 'partner_name', None),
                        'rank_no': getattr(candidate, 'rank_no', None),
                        'match_score': float(getattr(candidate, 'match_score', 0) or 0),
                        'price_score': float(getattr(candidate, 'price_score', 0) or 0),
                        'delivery_score': float(getattr(candidate, 'delivery_score', 0) or 0),
                        'quality_score': float(getattr(candidate, 'quality_score', 0) or 0),
                        'cooperation_score': float(getattr(candidate, 'cooperation_score', 0) or 0),
                        'total_score': float(getattr(candidate, 'total_score', 0) or 0),
                        'price': None,
                        'status': 'pending',
                        'source_type': getattr(candidate, 'source_type', None),
                        'match_rule_id': None,
                        'match_reason': getattr(candidate, 'match_reason', None),
                        'metadata': {'detailIds': [detail_id]},
                        'created_by': None,
                        'updated_by': None,
                    }
                    aggregated[key] = current
                    continue
                current['match_score'] += float(getattr(candidate, 'match_score', 0) or 0)
                current['price_score'] += float(getattr(candidate, 'price_score', 0) or 0)
                current['delivery_score'] += float(getattr(candidate, 'delivery_score', 0) or 0)
                current['quality_score'] += float(getattr(candidate, 'quality_score', 0) or 0)
                current['cooperation_score'] += float(getattr(candidate, 'cooperation_score', 0) or 0)
                current['total_score'] += float(getattr(candidate, 'total_score', 0) or 0)
                current_rank = current.get('rank_no')
                candidate_rank = getattr(candidate, 'rank_no', None)
                if candidate_rank is not None:
                    current['rank_no'] = candidate_rank if current_rank is None else min(int(current_rank), int(candidate_rank))
                detail_ids = current.setdefault('metadata', {}).setdefault('detailIds', [])
                if detail_id not in detail_ids:
                    detail_ids.append(detail_id)
                if not current.get('match_reason') and getattr(candidate, 'match_reason', None):
                    current['match_reason'] = getattr(candidate, 'match_reason', None)

        payloads = sorted(
            aggregated.values(),
            key=lambda item: (
                int(item.get('rank_no') or 999999),
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, payload in enumerate(payloads, start=1):
            payload['rank_no'] = index
        return payloads

    @classmethod
    async def _get_or_rebuild_group_candidates(cls, db: AsyncSession, group_id: int, group, details: list | None = None) -> list:
        candidates = await PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id(db, group_id)
        if candidates:
            return candidates

        details = details if details is not None else await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        detail_candidate_map: dict[int, list] = {}
        for detail in details:
            detail_id = int(detail.request_detail_id)
            detail_candidate_map[detail_id] = await PurchaseRequestSupplierMatchService.list_candidates_by_detail_services(
                db, detail_id
            )

        payloads = cls._build_group_candidate_payloads(
            group_id=group_id,
            group=group,
            details=details,
            detail_candidate_map=detail_candidate_map,
        )
        if not payloads:
            return []

        await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, group_id)
        rebuilt_candidates = []
        for payload in payloads:
            rebuilt_candidates.append(await PurchaseRequestSupplierCandidateDao.add_group_candidate(db, payload))
        return rebuilt_candidates

    @classmethod
    def _build_group_candidate_models(cls, candidates: list, group) -> list[PurchaseDecisionGroupCandidateModel]:
        category_code = getattr(group, 'biz_type', None)
        result: list[PurchaseDecisionGroupCandidateModel] = []
        for item in candidates:
            payload = PurchaseDecisionGroupCandidateModel.model_validate(item).model_dump()
            payload['match_reason'] = PurchaseRequestSupplierMatchService._normalize_match_rule_reason_text(
                payload.get('match_reason'),
                category_code,
            )
            result.append(PurchaseDecisionGroupCandidateModel.model_validate(payload))
        return result

    @classmethod
    def _build_status_label(cls, group) -> str:
        status = (
            cls._clean_text(getattr(group, 'group_status', None))
            or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        )
        label = PurchaseStatusRegistry.label_split_group_status(status)
        return label if label != status else '待决策'

    @classmethod
    def _normalize_group_status(cls, group) -> str:
        status = (
            cls._clean_text(getattr(group, 'group_status', None))
            or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        )
        if status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            return status
        if getattr(group, 'final_confirmed_price', None) is not None and getattr(group, 'delivery_date', None):
            return PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
        if getattr(group, 'delivery_date', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
        if getattr(group, 'supplier_id', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_DELIVERY_CONFIRM
        return status

    @classmethod
    async def _resolve_confirmed_supplier(cls, db: AsyncSession, group_id: int, group, payload: PurchaseDecisionConfirmModel) -> tuple[int, str | None]:
        payload_supplier_id = int(payload.supplier_id) if payload.supplier_id is not None else None
        current_supplier_id = int(group.supplier_id) if getattr(group, 'supplier_id', None) is not None else None
        current_supplier_name = getattr(group, 'supplier_name', None)
        if payload_supplier_id is None:
            if current_supplier_id is None:
                raise ValueError('请先选择候选供应商，再确认采购决策')
            return current_supplier_id, current_supplier_name
        if current_supplier_id is not None and payload_supplier_id == current_supplier_id:
            return current_supplier_id, current_supplier_name

        candidates = await cls._get_or_rebuild_group_candidates(db, group_id, group)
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
    async def list_group_rows_services(cls, db: AsyncSession) -> list[PurchaseDecisionRowModel]:
        rows = await PurchaseRequestSplitGroupDao.list_group_rows(db)
        result: list[PurchaseDecisionRowModel] = []
        for group in rows:
            result.append(
                PurchaseDecisionRowModel(
                    group_id=int(group.id),
                    group_no=str(group.group_no),
                    request_id=int(group.request_id),
                    request_no=getattr(group, 'request_no', None),
                    biz_type=getattr(group, 'biz_type', None),
                    mold_no=getattr(group, 'mold_no', None),
                    receive_mode=getattr(group, 'receive_mode', None),
                    supplier_name=getattr(group, 'supplier_name', None),
                    detail_count=int(getattr(group, 'detail_count', 0) or 0),
                    total_quantity=cls._to_number(getattr(group, 'total_quantity', 0)),
                    total_amount=round(float(getattr(group, 'total_amount', 0) or 0), 2),
                    delivery_region=getattr(group, 'delivery_region', None),
                    delivery_date=getattr(group, 'delivery_date', None),
                    pricing_mode=getattr(group, 'pricing_mode', None),
                    final_confirmed_price=float(getattr(group, 'final_confirmed_price', 0))
                    if getattr(group, 'final_confirmed_price', None) is not None
                    else None,
                    group_status=cls._normalize_group_status(group),
                    decision_status_label=cls._build_status_label(group),
                )
            )
        return result

    @classmethod
    async def get_group_detail_services(cls, db: AsyncSession, group_id: int) -> PurchaseDecisionDetailModel:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        candidates = await cls._get_or_rebuild_group_candidates(db, group_id, group, details)
        return PurchaseDecisionDetailModel(
            group_id=int(group.id),
            group_no=str(group.group_no),
            request_id=int(group.request_id),
            request_no=getattr(group, 'request_no', None),
            biz_type=getattr(group, 'biz_type', None),
            supplier_id=int(group.supplier_id) if getattr(group, 'supplier_id', None) is not None else None,
            supplier_name=getattr(group, 'supplier_name', None),
            mold_no=getattr(group, 'mold_no', None),
            receive_mode=getattr(group, 'receive_mode', None),
            detail_count=int(getattr(group, 'detail_count', 0) or 0),
            total_quantity=cls._to_number(getattr(group, 'total_quantity', 0)),
            total_amount=round(float(getattr(group, 'total_amount', 0) or 0), 2),
            delivery_region=getattr(group, 'delivery_region', None),
            delivery_date=getattr(group, 'delivery_date', None),
            pricing_mode=getattr(group, 'pricing_mode', None),
            suggested_price=float(getattr(group, 'suggested_price', 0))
            if getattr(group, 'suggested_price', None) is not None
            else None,
            final_confirmed_price=float(getattr(group, 'final_confirmed_price', 0))
            if getattr(group, 'final_confirmed_price', None) is not None
            else None,
            pricing_remark=getattr(group, 'pricing_remark', None),
            group_status=cls._normalize_group_status(group),
            decision_status_label=cls._build_status_label(group),
            current_stage_code=getattr(group, 'current_stage_code', None),
            abnormal_flag=bool(getattr(group, 'abnormal_flag', False)),
            abnormal_reason=getattr(group, 'abnormal_reason', None),
            frozen_flag=bool(getattr(group, 'frozen_flag', False)),
            order_no=getattr(group, 'order_no', None),
            details=[
                PurchaseDecisionDetailItemModel(
                    request_detail_id=int(item.request_detail_id),
                    material_no=getattr(item, 'material_no', None),
                    material_name=getattr(item, 'material_name', None),
                    specification=getattr(item, 'specification', None),
                    part_name=getattr(item, 'part_name', None),
                    group_quantity=cls._to_number(getattr(item, 'group_quantity', 0)),
                )
                for item in details
            ],
            candidates=cls._build_group_candidate_models(candidates, group),
        )

    @classmethod
    async def confirm_group_decision_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionConfirmModel,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseDecisionConfirmResultModel:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        if cls._clean_text(getattr(group, 'group_status', None)) == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            raise ValueError('已生成采购订单的分组不支持再次确认决策')
        if cls._clean_text(getattr(group, 'group_status', None)) == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('采购决策已完成，不支持再次确认')
        supplier_id, supplier_name = await cls._resolve_confirmed_supplier(db, group_id, group, payload)

        group_no = str(group.group_no)
        now = datetime.now()
        resolved_price_exception = (
            cls._clean_text(getattr(group, 'abnormal_reason', None)) == 'steel_price_missing'
            and payload.final_confirmed_price is not None
        )
        abnormal_flag = False if resolved_price_exception else bool(getattr(group, 'abnormal_flag', False))
        abnormal_reason = None if resolved_price_exception else getattr(group, 'abnormal_reason', None)
        abnormal_note = None if resolved_price_exception else getattr(group, 'abnormal_note', None)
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
                'delivery_region': payload.delivery_region,
                'delivery_date': payload.delivery_date,
                'pricing_mode': payload.pricing_mode,
                'suggested_price': payload.suggested_price,
                'final_confirmed_price': payload.final_confirmed_price,
                'pricing_remark': cls._clean_text(payload.pricing_remark),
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
        await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, group_id, supplier_id)
        await db.commit()
        return PurchaseDecisionConfirmResultModel(
            group_id=int(group_id),
            group_no=group_no,
            group_status=PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            decision_confirmed_at=now,
        )

    @classmethod
    async def create_purchase_order_from_group_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseOrderBatchCreateResultModel:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        normalized_status = cls._normalize_group_status(group)
        if normalized_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('当前分组尚未完成采购决策，不能生成采购订单')

        if bool(getattr(group, 'abnormal_flag', False)):
            raise ValueError('异常分组未处理完成，不能生成采购订单')
        if getattr(group, 'supplier_id', None) is None:
            raise ValueError('当前拆单组未确认供应商，不能生成采购订单')
        if getattr(group, 'delivery_date', None) is None:
            raise ValueError('当前拆单组未确认交期，不能生成采购订单')
        if getattr(group, 'final_confirmed_price', None) is None:
            raise ValueError('当前拆单组未确认最终价格，不能生成采购订单')

        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(group.request_id))
        if not purchase_request:
            raise ValueError(f'当前拆单组关联的采购申请已失效，请重新拆单: {int(group.request_id)}')

        details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        group_mold_id = int(group.mold_id) if getattr(group, 'mold_id', None) is not None else None
        group_payload = {
            'supplier_id': int(group.supplier_id),
            'supplier_name': getattr(group, 'supplier_name', None),
            'mold_id': group_mold_id,
            'mold_no': getattr(group, 'mold_no', None),
            'receive_mode': getattr(group, 'receive_mode', None) or 'company_warehouse',
            'receive_party_type': 'company',
            'receive_party_id': None,
            'receive_party_name': None,
            'request_ids': [int(group.request_id)],
            'request_nos': [group.request_no] if getattr(group, 'request_no', None) else [],
            'request_expected_dates': [group.delivery_date] if getattr(group, 'delivery_date', None) else [],
            'detail_count': len(details),
            'total_quantity': cls._to_number(getattr(group, 'total_quantity', 0)),
            'total_amount': float(getattr(group, 'final_confirmed_price', None) or getattr(group, 'total_amount', 0) or 0),
            'details': [
                {
                    'request_detail_id': int(item.request_detail_id),
                    'request_id': int(group.request_id),
                    'request_no': getattr(group, 'request_no', None),
                    'supplier_id': int(group.supplier_id),
                    'supplier_name': getattr(group, 'supplier_name', None),
                    'mold_id': group_mold_id,
                    'mold_no': getattr(group, 'mold_no', None),
                    'receive_mode': getattr(group, 'receive_mode', None) or 'company_warehouse',
                    'receive_party_type': 'company',
                    'receive_party_id': None,
                    'receive_party_name': None,
                    'material_no': getattr(item, 'material_no', None),
                    'material_name': getattr(item, 'material_name', None),
                    'specification': getattr(item, 'specification', None),
                    'part_name': getattr(item, 'part_name', None),
                    'remaining_quantity': cls._to_number(getattr(item, 'group_quantity', 0)),
                    'unit_price': float(getattr(item, 'unit_price', None)) if getattr(item, 'unit_price', None) is not None else None,
                    'total_price': float(getattr(item, 'total_price', 0) or 0),
                }
                for item in details
            ],
        }
        result = await PurchaseOrderService.create_purchase_orders_from_workbench_groups_services(
            db,
            [group_payload],
            expected_date=getattr(group, 'delivery_date', None),
            operator_id=operator_id,
            operator_name=operator_name,
            remark=getattr(group, 'pricing_remark', None),
        )
        first_order = result.orders[0] if result.orders else None
        await PurchaseRequestSplitGroupDao.mark_group_ordered(
            db,
            group_id=group_id,
            order_id=int(first_order.order_id) if first_order else None,
            order_no=getattr(first_order, 'order_no', None) if first_order else None,
            operator_id=operator_id,
        )
        await db.commit()
        return result
