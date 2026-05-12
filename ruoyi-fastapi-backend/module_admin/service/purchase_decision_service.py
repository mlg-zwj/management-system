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
        candidates = await PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id(db, group_id)
        return PurchaseDecisionDetailModel(
            group_id=int(group.id),
            group_no=str(group.group_no),
            request_id=int(group.request_id),
            request_no=getattr(group, 'request_no', None),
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
            candidates=[PurchaseDecisionGroupCandidateModel.model_validate(item) for item in candidates],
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
        if getattr(group, 'supplier_id', None) is None:
            raise ValueError('当前拆单组缺少供应商，不能确认决策')

        group_no = str(group.group_no)
        now = datetime.now()
        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=bool(getattr(group, 'abnormal_flag', False)),
            abnormal_reason=getattr(group, 'abnormal_reason', None),
            abnormal_note=getattr(group, 'abnormal_note', None),
            frozen_flag=False,
        )
        await PurchaseRequestSplitGroupDao.update_group(
            db,
            group_id,
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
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

        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(group.request_id))
        if not purchase_request:
            raise ValueError(f'当前拆单组关联的采购申请已失效，请重新拆单: {int(group.request_id)}')

        details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        group_payload = {
            'supplier_id': int(group.supplier_id),
            'supplier_name': getattr(group, 'supplier_name', None),
            'mold_id': int(group.mold_id),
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
                    'mold_id': int(group.mold_id),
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
