from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.dao.scrap_inventory_flow_dao import ScrapInventoryFlowDao
from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionConfirmResultModel,
    PurchaseDecisionDetailItemModel,
    PurchaseDecisionDetailModel,
    PurchaseDecisionGroupCandidateModel,
    PurchaseDecisionHardwareQuoteSubmitModel,
    PurchaseDecisionHardwareQuoteSubmitResultModel,
    PurchaseDecisionRoutePreviewModel,
    PurchaseDecisionRowModel,
    PurchaseDecisionSupplierInquirySendModel,
    PurchaseDecisionSupplierInquirySendResultModel,
)
from module_admin.entity.vo.procure_price_vo import ProcureHardwarePriceModel, ProcurePriceApprovalModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateItemModel, PurchaseOrderBatchCreateResultModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_decision_candidate_service import PurchaseDecisionCandidateService
from module_admin.service.purchase_decision_hardware_quote_service import PurchaseDecisionHardwareQuoteService
from module_admin.service.purchase_decision_idle_service import PurchaseDecisionIdleService
from module_admin.service.purchase_decision_inquiry_service import PurchaseDecisionInquiryService
from module_admin.service.purchase_decision_order_service import PurchaseDecisionOrderService
from module_admin.service.purchase_decision_route_preview_service import PurchaseDecisionRoutePreviewService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from utils.log_util import logger
from module_entrust.entity.do.entrust_do import EntrustInvitation, EntrustOutsourceRequest


class PurchaseDecisionService:
    DEFAULT_FACTORY_RECEIVE_SITE = {
        'receive_site_id': None,
        'receive_site_name': '本厂默认仓',
        'receive_site_type': 'factory',
        'receive_address_snapshot': None,
    }

    DEFAULT_OUTSOURCE_RECEIVE_SITE = {
        'receive_site_id': None,
        'receive_site_name': '委外默认点',
        'receive_site_type': 'outsource',
        'receive_address_snapshot': None,
    }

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
    def _to_decimal(cls, value) -> Decimal:
        try:
            return Decimal(str(value or 0)).quantize(Decimal('0.001'))
        except Exception:
            return Decimal('0')

    @staticmethod
    def _get_detail_value(detail, field_name: str, default=None):
        if isinstance(detail, dict):
            return detail.get(field_name, default)
        return getattr(detail, field_name, default)

    @classmethod
    def derive_order_no_from_group_no(cls, group_no: str | None) -> str:
        value = str(group_no or '').strip()
        if not value.startswith('PG') or len(value) <= 2:
            raise ValueError('Invalid split group no; cannot derive purchase order no')
        return f'PO{value[2:]}'

    @classmethod
    def _existing_order_batch_result(cls, group_snapshot: dict, order_id: int, order_no: str) -> PurchaseOrderBatchCreateResultModel:
        return PurchaseOrderBatchCreateResultModel(
            order_count=1,
            total_detail_count=int(group_snapshot.get('detail_count') or 0),
            total_quantity=cls._to_number(group_snapshot.get('total_quantity', 0)),
            total_amount=round(float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0), 2),
            orders=[
                PurchaseOrderBatchCreateItemModel(
                    order_id=int(order_id),
                    order_no=str(order_no),
                    supplier_id=int(group_snapshot['supplier_id']),
                    supplier_name=group_snapshot.get('supplier_name'),
                    mold_id=group_snapshot.get('mold_id'),
                    mold_no=group_snapshot.get('mold_no'),
                    receive_mode=group_snapshot.get('receive_mode') or 'company_warehouse',
                    receive_party_type='company',
                    receive_party_id=None,
                    receive_party_name=None,
                    request_ids=[int(group_snapshot['request_id'])] if group_snapshot.get('request_id') is not None else [],
                    request_nos=[group_snapshot['request_no']] if group_snapshot.get('request_no') else [],
                    detail_count=int(group_snapshot.get('detail_count') or 0),
                    total_quantity=cls._to_number(group_snapshot.get('total_quantity', 0)),
                    total_amount=round(float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0), 2),
                )
            ],
        )

    @staticmethod
    def _get_group_value(group, field_name: str, default=None):
        if isinstance(group, dict):
            return group.get(field_name, default)
        return getattr(group, field_name, default)

    @staticmethod
    def _sort_supplier_category_configs(rows: list) -> list:
        return PurchaseDecisionCandidateService.sort_supplier_category_configs(rows)

    @staticmethod
    def _candidate_priority_value(value, default: int = 999999) -> int:
        return PurchaseDecisionCandidateService.candidate_priority_value(value, default)

    @classmethod
    def _apply_price_priority_numbers(cls, payloads: list[dict]) -> None:
        PurchaseDecisionCandidateService.apply_price_priority_numbers(payloads)

    @classmethod
    def _apply_candidate_total_scores(cls, payloads: list[dict]) -> None:
        PurchaseDecisionCandidateService.apply_candidate_total_scores(payloads)

    @classmethod
    async def _apply_supplier_category_config_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_supplier_category_config_priority(db, group, payloads)

    @classmethod
    async def _sync_group_request_detail_supplier_confirmation(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
        supplier_name: str | None,
        operator_id: int,
    ) -> None:
        now = datetime.now()
        group_details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        for item in group_details:
            request_detail_id = cls._get_detail_value(item, 'request_detail_id')
            if request_detail_id is None:
                continue
            await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(
                db,
                {
                    'id': int(request_detail_id),
                    'supplier_id': int(supplier_id),
                    'supplier_name': supplier_name,
                    'supplier_confirmed_flag': 1,
                    'updated_by': operator_id,
                    'updated_at': now,
                },
            )

    @classmethod
    async def _resolve_group_delivery_date(cls, db: AsyncSession, group_snapshot: dict) -> object:
        delivery_date = group_snapshot.get('delivery_date')
        if delivery_date is not None:
            return delivery_date
        request_id = group_snapshot.get('request_id')
        if request_id is None:
            return delivery_date
        try:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(request_id))
        except Exception:
            return delivery_date
        return getattr(purchase_request, 'expected_date', None) if purchase_request else None

    @classmethod
    async def _is_price_exception_resolved(
        cls,
        db: AsyncSession,
        *,
        group_snapshot: dict,
        payload: PurchaseDecisionConfirmModel,
        supplier_id: int,
    ) -> bool:
        abnormal_reason = cls._clean_text(group_snapshot.get('abnormal_reason'))
        if abnormal_reason == 'steel_price_missing':
            return payload.final_confirmed_price is not None
        if abnormal_reason != 'hardware_price_missing':
            return False

        if payload.final_confirmed_price is not None:
            return True
        if not PurchaseWorkbenchService._is_hardware_biz_type(group_snapshot.get('biz_type')):
            return False

        details = cls._snapshot_group_details(
            await PurchaseRequestSplitGroupDao.list_group_details(db, int(group_snapshot['id']))
        )
        if not details:
            return False

        pricing_group = {**group_snapshot, 'supplier_id': supplier_id}
        pricing_payload = await cls._resolve_group_pricing(db, pricing_group, details)
        detail_rows = pricing_payload.get('detail_rows', [])
        return bool(detail_rows) and all(item.get('unit_price') is not None for item in detail_rows)

    @classmethod
    def _snapshot_group(cls, group) -> dict:
        snapshot_fields = (
            'id',
            'group_no',
            'request_id',
            'request_no',
            'supplier_id',
            'supplier_name',
            'group_uid',
            'biz_type',
            'category_name',
            'mold_id',
            'mold_no',
            'receive_mode',
            'receive_site_id',
            'receive_site_name',
            'receive_site_type',
            'receive_address_snapshot',
            'detail_count',
            'total_quantity',
            'total_amount',
            'delivery_date',
            'pricing_mode',
            'suggested_price',
            'final_confirmed_price',
            'pricing_remark',
            'group_status',
            'current_stage_code',
            'abnormal_flag',
            'abnormal_reason',
            'abnormal_note',
            'frozen_flag',
            'order_id',
            'order_no',
        )
        snapshot = {field: cls._get_group_value(group, field, None) for field in snapshot_fields}
        if snapshot.get('receive_site_id') is None:
            receive_mode = cls._clean_text(snapshot.get('receive_mode'))
            fallback = cls.DEFAULT_OUTSOURCE_RECEIVE_SITE if receive_mode == 'direct_to_outsource' else cls.DEFAULT_FACTORY_RECEIVE_SITE
            for key, value in fallback.items():
                if snapshot.get(key) is None:
                    snapshot[key] = value
        return snapshot

    @classmethod
    async def _get_group_for_order_creation(cls, db: AsyncSession, group_id: int):
        if isinstance(db, AsyncSession):
            return await PurchaseRequestSplitGroupDao.get_group_by_id_for_update(db, group_id)
        return await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)

    @classmethod
    def _snapshot_group_details(cls, details: list) -> list[dict]:
        snapshot_fields = (
            'request_detail_id',
            'material_no',
            'material_name',
            'specification',
            'material_mark',
            'part_name',
            'group_quantity',
            'weight',
            'length',
            'quantity',
            'unit_price',
            'total_price',
            'steel_base_unit_price',
            'steel_long_fee_rule_id',
            'steel_long_fee_price',
        )
        snapshots: list[dict] = []
        for detail in details:
            snapshots.append({field: cls._get_detail_value(detail, field, None) for field in snapshot_fields})
        return snapshots

    @classmethod
    async def _resolve_group_mold_snapshot(cls, db: AsyncSession, group_snapshot: dict) -> tuple[int | None, str | None]:
        raw_mold_id = group_snapshot.get('mold_id')
        mold_id = int(raw_mold_id) if raw_mold_id not in (None, '') else None
        mold_no = cls._clean_text(group_snapshot.get('mold_no'))
        if mold_id is not None:
            return mold_id, mold_no
        if not mold_no:
            return None, None

        mold = await MoldDao.get_mold_by_mold_no(db, mold_no)
        if not mold:
            return None, mold_no
        resolved_mold_id = int(mold.id) if getattr(mold, 'id', None) is not None else None
        resolved_mold_no = getattr(mold, 'mold_no', None) or mold_no
        return resolved_mold_id, resolved_mold_no

    @classmethod
    async def _load_group_detail_source_map(cls, db: AsyncSession, details: list) -> dict[int, object]:
        detail_ids = [
            int(cls._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if cls._get_detail_value(item, 'request_detail_id', None) is not None
        ]
        if not detail_ids:
            return {}
        if not hasattr(db, 'execute'):
            return {}
        source_details = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, detail_ids)
        return {
            int(item.id): item
            for item in source_details
            if getattr(item, 'id', None) is not None
        }

    @classmethod
    async def _resolve_group_pricing(cls, db: AsyncSession, group, details: list, preview_supplier_id: int | None = None) -> dict:
        return await PurchaseDecisionCandidateService.resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=preview_supplier_id,
            decision_service=cls,
        )

    @classmethod
    async def _calculate_supplier_group_reference_price(
        cls,
        db: AsyncSession,
        *,
        group,
        details: list[dict],
        source_detail_map: dict[int, object],
        supplier_id: int,
    ) -> float | None:
        return await PurchaseDecisionCandidateService.calculate_supplier_group_reference_price(
            db,
            group=group,
            details=details,
            source_detail_map=source_detail_map,
            supplier_id=supplier_id,
        )

    @classmethod
    async def _apply_supplier_price_priority(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
        payloads: list[dict],
    ) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_supplier_price_priority(db, group, details, payloads)

    @staticmethod
    def _normalize_region_tuple(obj) -> tuple[str | None, str | None, str | None]:
        return PurchaseDecisionCandidateService.normalize_region_tuple(obj)

    @classmethod
    def _calculate_geo_rank_score(cls, receive_site, partner) -> tuple[int, str]:
        return PurchaseDecisionCandidateService.calculate_geo_rank_score(receive_site, partner)

    @classmethod
    async def _apply_receive_site_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_receive_site_priority(
            db,
            group,
            payloads,
            decision_service=cls,
        )

    @staticmethod
    def _optional_int(value) -> int | None:
        return PurchaseDecisionCandidateService.optional_int(value)

    @classmethod
    async def _build_hardware_price_candidate_payloads(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
    ) -> list[dict]:
        return await PurchaseDecisionCandidateService.build_hardware_price_candidate_payloads(db, group, details)

    @classmethod
    async def _get_or_rebuild_group_candidates(cls, db: AsyncSession, group_id: int, group, details: list | None = None) -> list:
        return await PurchaseDecisionCandidateService.get_or_rebuild_group_candidates(
            db,
            group_id,
            group,
            details,
            decision_service=cls,
        )

    @classmethod
    def _candidate_row_to_payload(cls, candidate) -> dict:
        return PurchaseDecisionCandidateService.candidate_row_to_payload(candidate)

    @classmethod
    async def _normalize_candidate_payload_partner_refs(cls, db: AsyncSession, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.normalize_candidate_payload_partner_refs(db, payloads)

    @staticmethod
    def _candidate_payload_to_object(payload: dict):
        return PurchaseDecisionCandidateService.candidate_payload_to_object(payload)

    @classmethod
    def _sanitize_group_candidate_payload(cls, payload: dict) -> dict:
        return PurchaseDecisionCandidateService.sanitize_group_candidate_payload(payload)

    @classmethod
    def _label_material_category(cls, value: str | None) -> str | None:
        return PurchaseDecisionCandidateService.label_material_category(value)

    @classmethod
    def _normalize_match_rule_reason_text(cls, reason: str | None, material_category: str | None) -> str | None:
        return PurchaseDecisionCandidateService.normalize_match_rule_reason_text(reason, material_category)

    @classmethod
    def _build_group_candidate_models(cls, candidates: list, group) -> list[PurchaseDecisionGroupCandidateModel]:
        return PurchaseDecisionCandidateService.build_group_candidate_models(candidates, group)

    @classmethod
    def _build_status_label(cls, group) -> str:
        status = (
            cls._clean_text(cls._get_group_value(group, 'group_status', None))
            or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        )
        label = PurchaseStatusRegistry.label_split_group_status(status)
        return label if label != status else '待决策'

    @classmethod
    def _normalize_group_status(cls, group) -> str:
        raw_status = cls._clean_text(cls._get_group_value(group, 'group_status', None))
        status = raw_status or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        if status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            return status
        if raw_status:
            return status
        if cls._get_group_value(group, 'delivery_date', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
        if cls._get_group_value(group, 'supplier_id', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_DELIVERY_CONFIRM
        return status

    @classmethod
    def _default_pricing_mode(cls, biz_type: str | None) -> str:
        normalized = cls._clean_text(biz_type)
        if normalized in {'steel', 'steel_plate'}:
            return 'weight_based'
        if normalized in {'hardware', 'hardware_standard'}:
            return 'detail_sum'
        return 'system_price'

    @classmethod
    def _route_candidate_supplier_id(cls, item) -> int | None:
        return PurchaseDecisionCandidateService.route_candidate_supplier_id(item)

    @classmethod
    def _route_supplier_name(cls, item) -> str | None:
        return PurchaseDecisionCandidateService.route_supplier_name(item)

    @classmethod
    async def preview_group_route_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_ids: list[int] | None = None,
        delivery_date=None,
        pricing_mode: str | None = None,
    ) -> PurchaseDecisionRoutePreviewModel:
        return await PurchaseDecisionRoutePreviewService.preview_group_route_services(
            db,
            group_id=group_id,
            supplier_ids=supplier_ids,
            delivery_date=delivery_date,
            pricing_mode=pricing_mode,
            decision_service=cls,
        )

    @classmethod
    async def _resolve_confirmed_supplier(cls, db: AsyncSession, group_id: int, group, payload: PurchaseDecisionConfirmModel) -> tuple[int, str | None]:
        payload_supplier_id = int(payload.supplier_id) if payload.supplier_id is not None else None
        current_supplier_id = int(cls._get_group_value(group, 'supplier_id')) if cls._get_group_value(group, 'supplier_id') is not None else None
        current_supplier_name = cls._get_group_value(group, 'supplier_name', None)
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
    async def list_group_rows_services(cls, db: AsyncSession, mold_no: str | None = None) -> list[PurchaseDecisionRowModel]:
        try:
            from module_admin.service.purchase_supplier_ai_conversation_service import (
                PurchaseSupplierAiConversationService,
            )

            await PurchaseSupplierAiConversationService.sync_pending_decision_ai_orders_services(db)
        except Exception as exc:
            logger.warning('采购决策列表刷新时同步 AI 接单状态失败: {}', exc)
        rows = await PurchaseRequestSplitGroupDao.list_group_rows(db, mold_no=mold_no)
        result: list[PurchaseDecisionRowModel] = []
        for group in rows:
            group_snapshot = cls._snapshot_group(group)
            details = cls._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, int(group_snapshot['id'])))
            pricing_payload = await cls._resolve_group_pricing(db, group_snapshot, details)
            result.append(
                PurchaseDecisionRowModel(
                    group_id=int(group_snapshot['id']),
                    group_no=str(group_snapshot['group_no']),
                    request_id=int(group_snapshot['request_id']),
                    request_no=group_snapshot.get('request_no'),
                    biz_type=group_snapshot.get('biz_type'),
                    mold_no=group_snapshot.get('mold_no'),
                    receive_mode=group_snapshot.get('receive_mode'),
                    receive_site_id=int(group_snapshot['receive_site_id']) if group_snapshot.get('receive_site_id') is not None else None,
                    receive_site_name=group_snapshot.get('receive_site_name'),
                    receive_site_type=group_snapshot.get('receive_site_type'),
                    supplier_name=group_snapshot.get('supplier_name'),
                    detail_count=int(group_snapshot.get('detail_count') or 0),
                    total_quantity=cls._to_number(group_snapshot.get('total_quantity', 0)),
                    total_amount=pricing_payload.get('group_total_amount')
                    if pricing_payload.get('group_total_amount') is not None
                    else round(float(group_snapshot.get('total_amount') or 0), 2),
                    delivery_date=await cls._resolve_group_delivery_date(db, group_snapshot),
                    pricing_mode=group_snapshot.get('pricing_mode'),
                    final_confirmed_price=float(group_snapshot.get('final_confirmed_price', 0))
                    if group_snapshot.get('final_confirmed_price') is not None
                    else None,
                    group_status=cls._normalize_group_status(group_snapshot),
                    decision_status_label=cls._build_status_label(group_snapshot),
                )
            )
        return result

    @classmethod
    async def get_group_detail_services(cls, db: AsyncSession, group_id: int, preview_supplier_id: int | None = None) -> PurchaseDecisionDetailModel:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = cls._snapshot_group(group)
        details = cls._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, group_id))
        if preview_supplier_id is None:
            pricing_payload = await cls._resolve_group_pricing(db, group_snapshot, details)
        else:
            pricing_payload = await cls._resolve_group_pricing(db, group_snapshot, details, preview_supplier_id=preview_supplier_id)
        candidates = await cls._get_or_rebuild_group_candidates(db, group_id, group_snapshot, details)
        return PurchaseDecisionDetailModel(
            group_id=int(group_snapshot['id']),
            group_no=str(group_snapshot['group_no']),
            request_id=int(group_snapshot['request_id']),
            request_no=group_snapshot.get('request_no'),
            biz_type=group_snapshot.get('biz_type'),
            supplier_id=int(preview_supplier_id)
            if preview_supplier_id is not None
            else int(group_snapshot['supplier_id']) if group_snapshot.get('supplier_id') is not None else None,
            supplier_name=group_snapshot.get('supplier_name'),
            mold_no=group_snapshot.get('mold_no'),
            receive_mode=group_snapshot.get('receive_mode'),
            receive_site_id=int(group_snapshot['receive_site_id']) if group_snapshot.get('receive_site_id') is not None else None,
            receive_site_name=group_snapshot.get('receive_site_name'),
            receive_site_type=group_snapshot.get('receive_site_type'),
            receive_address_snapshot=group_snapshot.get('receive_address_snapshot'),
            detail_count=int(group_snapshot.get('detail_count') or 0),
            total_quantity=cls._to_number(group_snapshot.get('total_quantity', 0)),
            total_amount=pricing_payload.get('group_total_amount')
            if pricing_payload.get('group_total_amount') is not None
            else round(float(group_snapshot.get('total_amount') or 0), 2),
            delivery_date=await cls._resolve_group_delivery_date(db, group_snapshot),
            pricing_mode=group_snapshot.get('pricing_mode'),
            suggested_price=float(group_snapshot.get('suggested_price', 0))
            if group_snapshot.get('suggested_price') is not None
            else pricing_payload.get('group_total_amount'),
            final_confirmed_price=float(group_snapshot.get('final_confirmed_price', 0))
            if group_snapshot.get('final_confirmed_price') is not None
            else None,
            pricing_remark=group_snapshot.get('pricing_remark'),
            group_status=cls._normalize_group_status(group_snapshot),
            decision_status_label=cls._build_status_label(group_snapshot),
            current_stage_code=group_snapshot.get('current_stage_code'),
            abnormal_flag=bool(group_snapshot.get('abnormal_flag', False)),
            abnormal_reason=group_snapshot.get('abnormal_reason'),
            frozen_flag=bool(group_snapshot.get('frozen_flag', False)),
            order_no=group_snapshot.get('order_no'),
            details=[PurchaseDecisionDetailItemModel.model_validate(item) for item in pricing_payload.get('detail_rows', [])],
            candidates=cls._build_group_candidate_models(candidates, group_snapshot),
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
        group_snapshot = cls._snapshot_group(group)
        if cls._clean_text(group_snapshot.get('group_status')) == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            raise ValueError('已生成采购订单的分组不支持再次确认决策')
        if cls._clean_text(group_snapshot.get('group_status')) == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('采购决策已完成，不支持再次确认')
        supplier_id, supplier_name = await cls._resolve_confirmed_supplier(db, group_id, group_snapshot, payload)

        group_no = str(group_snapshot['group_no'])
        now = datetime.now()
        resolved_price_exception = await cls._is_price_exception_resolved(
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
        await cls._sync_group_request_detail_supplier_confirmation(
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

    @classmethod
    async def submit_hardware_quote_for_approval_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionHardwareQuoteSubmitModel,
        operator_id: int,
    ) -> PurchaseDecisionHardwareQuoteSubmitResultModel:
        return await PurchaseDecisionHardwareQuoteService.submit_hardware_quote_for_approval_services(
            db,
            group_id=group_id,
            payload=payload,
            operator_id=operator_id,
            decision_service=cls,
        )

    @classmethod
    async def send_supplier_inquiry_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionSupplierInquirySendModel,
        operator_id: int,
    ) -> PurchaseDecisionSupplierInquirySendResultModel:
        return await PurchaseDecisionInquiryService.send_supplier_inquiry_services(
            db,
            group_id=group_id,
            payload=payload,
            operator_id=operator_id,
            decision_service=cls,
        )

    @staticmethod
    def _date_value(value):
        return PurchaseDecisionInquiryService.date_value(value)

    @classmethod
    def _build_supplier_inquiry_scope(cls, group_snapshot: dict, details: list[dict]) -> list[dict]:
        return PurchaseDecisionInquiryService.build_supplier_inquiry_scope(
            group_snapshot,
            details,
            decision_service=cls,
        )
    @classmethod
    async def _load_active_idle_decision_map(
        cls,
        db: AsyncSession,
        details: list[dict],
    ) -> dict[int, PurchaseRequestDetailScrapDecision]:
        return await PurchaseDecisionIdleService.load_active_idle_decision_map(
            db,
            details,
            decision_service=cls,
        )

    @classmethod
    def _apply_idle_decisions_to_group_details(
        cls,
        details: list[dict],
        decision_map: dict[int, PurchaseRequestDetailScrapDecision],
    ) -> tuple[list[dict], list[PurchaseRequestDetailScrapDecision]]:
        return PurchaseDecisionIdleService.apply_idle_decisions_to_group_details(
            details,
            decision_map,
            decision_service=cls,
        )

    @classmethod
    async def _finalize_idle_decisions_for_order(
        cls,
        db: AsyncSession,
        decisions: list[PurchaseRequestDetailScrapDecision],
        operator_id: int | None,
    ) -> None:
        await PurchaseDecisionIdleService.finalize_idle_decisions_for_order(
            db,
            decisions,
            operator_id,
            decision_service=cls,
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
        return await PurchaseDecisionOrderService.create_purchase_order_from_group_services(
            db,
            group_id=group_id,
            operator_id=operator_id,
            operator_name=operator_name,
            decision_service=cls,
        )
