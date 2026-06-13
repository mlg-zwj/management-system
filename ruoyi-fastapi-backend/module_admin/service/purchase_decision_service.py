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
    PurchaseDecisionRouteSupplierModel,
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
        enabled_rows = [row for row in rows if int(getattr(row, 'enabled', 0) or 0) == 1]
        return sorted(
            enabled_rows,
            key=lambda item: (
                getattr(item, 'priority_no', None) is None,
                int(getattr(item, 'priority_no', 0) or 0) if getattr(item, 'priority_no', None) is not None else 999999,
                int(getattr(item, 'supplier_id', 0) or 0),
            ),
        )

    @staticmethod
    def _candidate_priority_value(value, default: int = 999999) -> int:
        if value is None or value == '':
            return default
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def _apply_price_priority_numbers(cls, payloads: list[dict]) -> None:
        priced_payloads = sorted(
            [item for item in payloads if item.get('price') is not None],
            key=lambda item: (
                float(item.get('price') or 0),
                cls._candidate_priority_value(item.get('rank_no')),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, item in enumerate(priced_payloads, start=1):
            item['price_priority_no'] = index
        for item in payloads:
            item.setdefault('price_priority_no', None)

    @classmethod
    def _apply_candidate_total_scores(cls, payloads: list[dict]) -> None:
        for item in payloads:
            site_priority = cls._candidate_priority_value(item.get('site_priority_level'), 999)
            supplier_priority = cls._candidate_priority_value(item.get('supplier_priority_no'), 999)
            price_priority = cls._candidate_priority_value(item.get('price_priority_no'), 999)
            item['total_score'] = round(max(0, 1000 - site_priority * 100 - supplier_priority * 10 - price_priority), 4)

    @classmethod
    async def _apply_supplier_category_config_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        material_category = cls._clean_text(cls._get_group_value(group, 'biz_type', None))
        category_name = cls._clean_text(cls._get_group_value(group, 'category_name', None))
        if not payloads or not material_category or not category_name or not hasattr(db, 'execute'):
            return payloads

        config_rows = await SupplierSplitCategoryConfigDao.list_by_category(
            db,
            material_category=material_category,
            category_name=category_name,
        )
        if not config_rows:
            return payloads

        sorted_configs = cls._sort_supplier_category_configs(config_rows)
        raw_config_supplier_ids = [
            int(getattr(item, 'supplier_id'))
            for item in sorted_configs
            if getattr(item, 'supplier_id', None) is not None
        ]
        if not raw_config_supplier_ids:
            return []

        payload_supplier_ids = {int(item.get('partner_id')) for item in payloads if item.get('partner_id') is not None}
        if set(raw_config_supplier_ids).issubset(payload_supplier_ids):
            supplier_partner_ref_map = {
                supplier_id: {'partner_id': supplier_id}
                for supplier_id in raw_config_supplier_ids
            }
        else:
            supplier_partner_ref_map = await PurchaseGroupSupplierCandidateService.resolve_supplier_partner_refs(
                db,
                raw_config_supplier_ids,
            )
        allowed_supplier_ids = {
            int(item['partner_id'])
            for item in supplier_partner_ref_map.values()
            if item.get('partner_id') is not None
        }
        if not allowed_supplier_ids:
            return []

        config_order_map = {}
        config_priority_map = {}
        for index, item in enumerate(sorted_configs, start=1):
            raw_supplier_id = getattr(item, 'supplier_id', None)
            if raw_supplier_id is None:
                continue
            supplier_ref = supplier_partner_ref_map.get(int(raw_supplier_id))
            if supplier_ref is None or supplier_ref.get('partner_id') is None:
                continue
            partner_id = int(supplier_ref['partner_id'])
            config_order_map.setdefault(partner_id, index)
            config_priority_map.setdefault(partner_id, getattr(item, 'priority_no', None))

        filtered_payloads = []
        for item in payloads:
            partner_id = item.get('partner_id')
            if partner_id is None:
                continue
            normalized_partner_id = int(partner_id)
            if normalized_partner_id not in allowed_supplier_ids:
                continue
            item['supplier_priority_no'] = config_priority_map.get(normalized_partner_id)
            item['config_rank_order'] = config_order_map.get(normalized_partner_id, 999999)
            item['ranking_reason'] = item.get('ranking_reason') or 'supplier_category_config'
            filtered_payloads.append(item)

        cls._apply_price_priority_numbers(filtered_payloads)
        filtered_payloads = sorted(
            filtered_payloads,
            key=lambda item: (
                int(item.get('site_priority_level') or 999999),
                int(item.get('config_rank_order') or 999999),
                item.get('price') is None,
                float(item.get('price') or 0),
                int(item.get('rank_no') or 999999),
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, payload in enumerate(filtered_payloads, start=1):
            payload['rank_no'] = index
            payload.pop('config_rank_order', None)
        cls._apply_candidate_total_scores(filtered_payloads)
        return filtered_payloads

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
        details = cls._snapshot_group_details(details)
        source_detail_map = await cls._load_group_detail_source_map(db, details)
        normalized_details: list[dict] = []
        steel_price_cache: dict[str, list] = {}
        hardware_price_cache: dict[str, list] = {}
        total_amount = 0.0
        has_unpriced_detail = False
        biz_type = cls._get_group_value(group, 'biz_type', None)
        supplier_id = preview_supplier_id if preview_supplier_id is not None else cls._get_group_value(group, 'supplier_id', None)
        group_status = cls._clean_text(cls._get_group_value(group, 'group_status', None))
        should_preview_hardware_supplier_price = (
            preview_supplier_id is not None
            and PurchaseWorkbenchService._is_hardware_biz_type(biz_type)
            and group_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
        )

        for detail in details:
            request_detail_id = int(cls._get_detail_value(detail, 'request_detail_id', 0) or 0)
            group_quantity = cls._to_number(cls._get_detail_value(detail, 'group_quantity', 0))
            source_detail = source_detail_map.get(request_detail_id)
            material_mark = (
                cls._clean_text(cls._get_detail_value(source_detail, 'material_mark', None))
                or cls._clean_text(cls._get_detail_value(detail, 'material_mark', None))
            )
            specification = cls._get_detail_value(source_detail, 'specification', cls._get_detail_value(detail, 'specification', None))
            weight = cls._to_number(cls._get_detail_value(source_detail, 'weight', cls._get_detail_value(detail, 'weight', 0)))
            length = cls._get_detail_value(source_detail, 'length', cls._get_detail_value(detail, 'length', None))
            unit_price = cls._get_detail_value(detail, 'unit_price', None)
            if should_preview_hardware_supplier_price:
                unit_price = None
            source_material_no = cls._get_detail_value(source_detail, 'material_no', cls._get_detail_value(detail, 'material_no', None))
            source_material_name = cls._get_detail_value(source_detail, 'material_name', cls._get_detail_value(detail, 'material_name', None))
            source_brand = cls._get_detail_value(source_detail, 'brand', None)
            steel_base_unit_price = cls._get_detail_value(detail, 'steel_base_unit_price', None)
            steel_long_fee_rule_id = cls._get_detail_value(detail, 'steel_long_fee_rule_id', None)
            steel_long_fee_price = cls._get_detail_value(detail, 'steel_long_fee_price', None)

            should_lookup_steel_price = (
                PurchaseWorkbenchService._is_steel_biz_type(biz_type)
                and bool(material_mark)
                and (unit_price is None or supplier_id is not None)
            )
            if should_lookup_steel_price:
                if material_mark not in steel_price_cache:
                    steel_price_cache[material_mark] = await PurchaseWorkbenchService._load_active_steel_price_rows(
                        db,
                        material_mark=material_mark,
                    )
                matched_price = PurchaseWorkbenchService._pick_lowest_steel_price_row(
                    steel_price_cache.get(material_mark, []),
                    specification=specification,
                    supplier_id=int(supplier_id) if supplier_id is not None else None,
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    steel_base_unit_price = float(matched_price.unit_price)
                    fee_supplier_id = int(supplier_id) if supplier_id is not None else getattr(matched_price, 'supplier_id', None)
                    matched_fee_rules = await PurchaseWorkbenchService._load_active_steel_long_fee_rules(
                        db,
                        supplier_id=fee_supplier_id,
                        material_mark=material_mark,
                    )
                    selected_fee_rule = PurchaseWorkbenchService._pick_matching_steel_long_fee_rule(
                        matched_fee_rules,
                        length=PurchaseWorkbenchService._resolve_steel_length(
                            length=length,
                            specification=specification,
                        ),
                    )
                    steel_long_fee_rule_id = (
                        int(getattr(selected_fee_rule, 'id')) if selected_fee_rule is not None else None
                    )
                    steel_long_fee_price = (
                        float(getattr(selected_fee_rule, 'fee_price', 0) or 0) if selected_fee_rule is not None else None
                    )
                    unit_price = steel_base_unit_price

            should_lookup_hardware_price = PurchaseWorkbenchService._is_hardware_biz_type(biz_type) and unit_price is None
            if should_lookup_hardware_price:
                material_no = cls._clean_text(source_material_no)
                material_name = cls._clean_text(source_material_name)
                cache_key = f"{(material_no or '').upper()}|{(material_name or '').upper()}"
                if cache_key not in hardware_price_cache:
                    hardware_price_cache[cache_key] = await PurchaseWorkbenchService._load_active_hardware_price_rows(
                        db,
                        material_no=material_no,
                        material_name=material_name,
                    )
                hardware_row = {
                    'material_no': material_no,
                    'material_name': material_name,
                    'specification': specification,
                    'brand': source_brand,
                }
                matched_price = PurchaseWorkbenchService._pick_lowest_hardware_price_row(
                    hardware_price_cache.get(cache_key, []),
                    row=hardware_row,
                    supplier_id=int(supplier_id) if supplier_id is not None else None,
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    unit_price = float(getattr(matched_price, 'unit_price'))

            if unit_price is None:
                has_unpriced_detail = True

            total_price = PurchaseWorkbenchService._calculate_split_total_price(
                {
                    'weight': weight,
                    'quantity': cls._to_number(cls._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                },
                unit_price=unit_price,
                biz_type=biz_type,
                long_fee_price=steel_long_fee_price,
            )
            split_weight = PurchaseWorkbenchService._calculate_remaining_weight(
                {
                    'weight': weight,
                    'quantity': cls._to_number(cls._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                }
            )
            steel_base_amount = (
                round(split_weight * float(steel_base_unit_price), 2)
                if steel_base_unit_price is not None and PurchaseWorkbenchService._is_steel_biz_type(biz_type)
                else None
            )
            steel_long_fee_amount = (
                round(group_quantity * float(steel_long_fee_price), 2)
                if steel_long_fee_price is not None and PurchaseWorkbenchService._is_steel_biz_type(biz_type)
                else None
            )
            total_amount += total_price
            normalized_details.append(
                {
                    'request_detail_id': request_detail_id,
                    'material_no': source_material_no,
                    'material_name': source_material_name,
                    'specification': specification,
                    'material_mark': material_mark,
                    'part_name': cls._get_detail_value(detail, 'part_name', None),
                    'group_quantity': group_quantity,
                    'weight': weight or None,
                    'split_weight': split_weight or None,
                    'unit_price': unit_price,
                    'total_price': total_price,
                    'steel_base_unit_price': steel_base_unit_price,
                    'steel_base_amount': steel_base_amount,
                    'steel_long_fee_rule_id': steel_long_fee_rule_id,
                    'steel_long_fee_price': steel_long_fee_price,
                    'steel_long_fee_amount': steel_long_fee_amount,
                }
            )

        return {
            'detail_rows': normalized_details,
            'group_total_amount': round(total_amount, 2) if details and not has_unpriced_detail else None,
        }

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
        if not PurchaseWorkbenchService._is_steel_biz_type(cls._get_group_value(group, 'biz_type', None)):
            return None

        steel_price_cache: dict[str, list] = {}
        long_fee_cache: dict[tuple[int, str], list] = {}
        total_amount = 0.0
        has_priced_detail = False

        for detail in details:
            request_detail_id = int(cls._get_detail_value(detail, 'request_detail_id', 0) or 0)
            source_detail = source_detail_map.get(request_detail_id)
            material_mark = (
                cls._clean_text(cls._get_detail_value(source_detail, 'material_mark', None))
                or cls._clean_text(cls._get_detail_value(detail, 'material_mark', None))
            )
            if not material_mark:
                return None

            if material_mark not in steel_price_cache:
                steel_price_cache[material_mark] = await PurchaseWorkbenchService._load_active_steel_price_rows(
                    db,
                    material_mark=material_mark,
                )
            matched_price = PurchaseWorkbenchService._pick_lowest_steel_price_row(
                steel_price_cache.get(material_mark, []),
                specification=cls._get_detail_value(source_detail, 'specification', cls._get_detail_value(detail, 'specification', None)),
                supplier_id=supplier_id,
                require_supplier_match=True,
            )
            if matched_price is None or getattr(matched_price, 'unit_price', None) is None:
                return None

            fee_cache_key = (int(supplier_id), material_mark)
            if fee_cache_key not in long_fee_cache:
                long_fee_cache[fee_cache_key] = await PurchaseWorkbenchService._load_active_steel_long_fee_rules(
                    db,
                    supplier_id=supplier_id,
                    material_mark=material_mark,
                )
            length = cls._get_detail_value(source_detail, 'length', cls._get_detail_value(detail, 'length', None))
            selected_fee_rule = PurchaseWorkbenchService._pick_matching_steel_long_fee_rule(
                long_fee_cache.get(fee_cache_key, []),
                length=PurchaseWorkbenchService._resolve_steel_length(
                    length=length,
                    specification=cls._get_detail_value(
                        source_detail,
                        'specification',
                        cls._get_detail_value(detail, 'specification', None),
                    ),
                ),
            )
            long_fee_price = float(getattr(selected_fee_rule, 'fee_price', 0) or 0) if selected_fee_rule is not None else 0.0
            unit_price = float(matched_price.unit_price)
            group_quantity = cls._to_number(cls._get_detail_value(detail, 'group_quantity', 0))
            weight = cls._to_number(cls._get_detail_value(source_detail, 'weight', cls._get_detail_value(detail, 'weight', 0)))
            detail_total = PurchaseWorkbenchService._calculate_split_total_price(
                {
                    'weight': weight,
                    'quantity': cls._to_number(cls._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                },
                unit_price=unit_price,
                biz_type=cls._get_group_value(group, 'biz_type', None),
                long_fee_price=long_fee_price,
            )
            total_amount += detail_total
            has_priced_detail = True

        return round(total_amount, 2) if has_priced_detail else None

    @classmethod
    async def _apply_supplier_price_priority(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
        payloads: list[dict],
    ) -> list[dict]:
        if not payloads or not PurchaseWorkbenchService._is_steel_biz_type(cls._get_group_value(group, 'biz_type', None)):
            return payloads
        source_detail_map = await cls._load_group_detail_source_map(db, details)
        for payload in payloads:
            partner_id = payload.get('partner_id')
            if partner_id is None:
                continue
            reference_price = await cls._calculate_supplier_group_reference_price(
                db,
                group=group,
                details=details,
                source_detail_map=source_detail_map,
                supplier_id=int(partner_id),
            )
            if reference_price is not None:
                payload['price'] = reference_price

        cls._apply_price_priority_numbers(payloads)
        payloads = sorted(
            payloads,
            key=lambda item: (
                int(item.get('site_priority_level') or 999999),
                item.get('price') is None,
                float(item.get('price') or 0),
                int(item.get('rank_no') or 999999),
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, payload in enumerate(payloads, start=1):
            payload['rank_no'] = index
            if payload.get('price') is not None:
                payload['ranking_reason'] = payload.get('ranking_reason') or 'supplier_price'
        cls._apply_candidate_total_scores(payloads)
        return payloads

    @staticmethod
    def _normalize_region_tuple(obj) -> tuple[str | None, str | None, str | None]:
        if obj is None:
            return None, None, None
        province = getattr(obj, 'province_code', None) if not isinstance(obj, dict) else obj.get('province_code')
        city = getattr(obj, 'city_code', None) if not isinstance(obj, dict) else obj.get('city_code')
        district = getattr(obj, 'district_code', None) if not isinstance(obj, dict) else obj.get('district_code')
        return province, city, district

    @classmethod
    def _calculate_geo_rank_score(cls, receive_site, partner) -> tuple[int, str]:
        site_province, site_city, _site_district = cls._normalize_region_tuple(receive_site)
        partner_province, partner_city, _partner_district = cls._normalize_region_tuple(partner)
        if site_city and partner_city and site_city == partner_city:
            return 1, 'same_city'
        if site_province and partner_province and site_province == partner_province:
            return 2, 'same_province'
        return 3, 'cross_province'

    @classmethod
    async def _apply_receive_site_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        receive_site_id = cls._get_group_value(group, 'receive_site_id', None)
        if not payloads:
            return payloads
        if receive_site_id is None:
            for item in payloads:
                item['ranking_reason'] = item.get('ranking_reason') or 'existing_rank'
            return payloads

        supplier_ids = [int(item.get('partner_id')) for item in payloads if item.get('partner_id') is not None]
        site_priorities = await SupplierReceiveSitePriorityDao.list_by_receive_site_and_suppliers(
            db, int(receive_site_id), supplier_ids
        )
        priority_map = {
            int(item.supplier_id): item
            for item in site_priorities
            if getattr(item, 'supplier_id', None) is not None
        }
        receive_site = await ReceiveSiteDao.get_by_id(db, int(receive_site_id))
        partner_rows = await PartnerDao.list_partners_by_ids(db, supplier_ids)
        partner_map = {int(item.id): item for item in partner_rows if getattr(item, 'id', None) is not None}

        for item in payloads:
            partner_id = int(item.get('partner_id'))
            priority = priority_map.get(partner_id)
            if priority is not None:
                item['site_priority_level'] = int(getattr(priority, 'priority_level', 9) or 9)
                item['site_priority_type'] = getattr(priority, 'priority_type', None)
                item['ranking_reason'] = 'receive_site_priority'
                continue

            item['site_priority_level'] = None
            item['site_priority_type'] = None
            partner = partner_map.get(partner_id)
            if receive_site is not None and partner is not None:
                geo_rank, geo_reason = cls._calculate_geo_rank_score(receive_site, partner)
                item['geo_rank'] = geo_rank
                item['ranking_reason'] = geo_reason
            else:
                item['geo_rank'] = 99
                item['ranking_reason'] = 'existing_rank'

        payloads = sorted(
            payloads,
            key=lambda item: (
                int(item.get('site_priority_level') or 999999),
                int(item.get('geo_rank') or 999999),
                int(item.get('rank_no') or 999999),
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, payload in enumerate(payloads, start=1):
            payload['rank_no'] = index
            payload.pop('geo_rank', None)
        return payloads

    @staticmethod
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    async def _build_hardware_price_candidate_payloads(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
    ) -> list[dict]:
        if not PurchaseWorkbenchService._is_hardware_biz_type(cls._get_group_value(group, 'biz_type', None)):
            return []

        details = cls._snapshot_group_details(details)
        if not details:
            return []
        source_detail_map = await cls._load_group_detail_source_map(db, details)
        supplier_candidates: dict[int, dict] | None = None
        biz_type = cls._get_group_value(group, 'biz_type', None)

        for detail in details:
            request_detail_id = int(cls._get_detail_value(detail, 'request_detail_id', 0) or 0)
            source_detail = source_detail_map.get(request_detail_id)
            material_no = cls._clean_text(
                cls._get_detail_value(source_detail, 'material_no', cls._get_detail_value(detail, 'material_no', None))
            )
            material_name = cls._clean_text(
                cls._get_detail_value(source_detail, 'material_name', cls._get_detail_value(detail, 'material_name', None))
            )
            specification = cls._get_detail_value(source_detail, 'specification', cls._get_detail_value(detail, 'specification', None))
            brand = cls._get_detail_value(source_detail, 'brand', None)
            group_quantity = cls._to_number(cls._get_detail_value(detail, 'group_quantity', 0))
            weight = cls._to_number(cls._get_detail_value(source_detail, 'weight', cls._get_detail_value(detail, 'weight', 0)))
            source_quantity = cls._to_number(cls._get_detail_value(source_detail, 'quantity', group_quantity))
            price_rows = await PurchaseWorkbenchService._load_active_hardware_price_rows(
                db,
                material_no=material_no,
                material_name=material_name,
            )
            row_snapshot = {
                'material_no': material_no,
                'material_name': material_name,
                'specification': specification,
                'brand': brand,
            }
            detail_supplier_prices: dict[int, dict] = {}
            for price_row in price_rows:
                supplier_id = cls._optional_int(getattr(price_row, 'supplier_id', None))
                if supplier_id is None or not PurchaseWorkbenchService._hardware_price_matches(price_row, row_snapshot):
                    continue
                unit_price = float(getattr(price_row, 'unit_price', 0) or 0)
                total_price = PurchaseWorkbenchService._calculate_split_total_price(
                    {
                        'weight': weight,
                        'quantity': source_quantity,
                        'remaining_quantity': group_quantity,
                    },
                    unit_price=unit_price,
                    biz_type=biz_type,
                )
                previous = detail_supplier_prices.get(supplier_id)
                if previous is None or total_price < previous['total_price']:
                    detail_supplier_prices[supplier_id] = {
                        'supplier_id': supplier_id,
                        'supplier_name': cls._clean_text(getattr(price_row, 'supplier_name', None)),
                        'total_price': total_price,
                    }

            if not detail_supplier_prices:
                return []
            if supplier_candidates is None:
                supplier_candidates = {
                    supplier_id: {
                        'supplier_id': supplier_id,
                        'supplier_name': item['supplier_name'],
                        'total_price': item['total_price'],
                        'detail_ids': [request_detail_id],
                    }
                    for supplier_id, item in detail_supplier_prices.items()
                }
                continue

            for supplier_id in list(supplier_candidates.keys()):
                item = detail_supplier_prices.get(supplier_id)
                if item is None:
                    supplier_candidates.pop(supplier_id, None)
                    continue
                supplier_candidates[supplier_id]['total_price'] += item['total_price']
                supplier_candidates[supplier_id]['detail_ids'].append(request_detail_id)
                supplier_candidates[supplier_id]['supplier_name'] = (
                    supplier_candidates[supplier_id].get('supplier_name') or item.get('supplier_name')
                )

        if not supplier_candidates:
            return []

        sorted_candidates = sorted(
            supplier_candidates.values(),
            key=lambda item: (
                float(item.get('total_price') or 0),
                int(item.get('supplier_id') or 0),
            ),
        )
        selected_supplier_id = cls._optional_int(cls._get_group_value(group, 'supplier_id', None))
        selected_status = cls._clean_text(cls._get_group_value(group, 'group_status', None))
        payloads = []
        for rank_no, item in enumerate(sorted_candidates, start=1):
            supplier_id = int(item['supplier_id'])
            payloads.append(
                {
                    'request_id': int(cls._get_group_value(group, 'request_id')),
                    'split_group_id': int(cls._get_group_value(group, 'id')),
                    'group_uid': cls._get_group_value(group, 'group_uid'),
                    'biz_type': cls._get_group_value(group, 'biz_type'),
                    'category_name': cls._get_group_value(group, 'category_name'),
                    'partner_id': supplier_id,
                    'partner_name': item.get('supplier_name') or f'供应商 {supplier_id}',
                    'rank_no': rank_no,
                    'match_score': 0,
                    'price_score': 0,
                    'delivery_score': 0,
                    'quality_score': 0,
                    'cooperation_score': 0,
                    'total_score': 0,
                    'price': round(float(item.get('total_price') or 0), 2),
                    'status': (
                        'selected'
                        if selected_supplier_id == supplier_id
                        and selected_status == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
                        else 'pending'
                    ),
                    'source_type': 'hardware_price',
                    'match_rule_id': None,
                    'match_reason': '五金价目表命中',
                    'metadata': {'detailIds': item.get('detail_ids') or []},
                }
            )
        cls._apply_price_priority_numbers(payloads)
        cls._apply_candidate_total_scores(payloads)
        return payloads

    @classmethod
    async def _get_or_rebuild_group_candidates(cls, db: AsyncSession, group_id: int, group, details: list | None = None) -> list:
        candidates = await PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id(db, group_id)
        details = cls._snapshot_group_details(
            details
            if details is not None
            else await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
            if hasattr(db, 'execute')
            else []
        )
        hardware_price_payloads = await cls._build_hardware_price_candidate_payloads(db, group, details)
        if hardware_price_payloads:
            return [cls._candidate_payload_to_object(item) for item in hardware_price_payloads]

        if candidates:
            payloads = [cls._candidate_row_to_payload(item) for item in candidates]
            payloads = await cls._normalize_candidate_payload_partner_refs(db, payloads)
            payloads = await cls._apply_receive_site_priority(db, group, payloads)
            payloads = await cls._apply_supplier_price_priority(db, group, details, payloads)
            payloads = await cls._apply_supplier_category_config_priority(db, group, payloads)
            return [cls._candidate_payload_to_object(item) for item in payloads]

        payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
            db,
            group=group,
            details=details,
            operator_id=None,
        )
        payloads = await cls._apply_receive_site_priority(db, group, payloads)
        payloads = await cls._apply_supplier_price_priority(db, group, details, payloads)
        payloads = await cls._apply_supplier_category_config_priority(db, group, payloads)
        if not payloads:
            return []

        await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, group_id)
        rebuilt_candidates = []
        for payload in payloads:
            rebuilt_candidates.append(
                await PurchaseRequestSupplierCandidateDao.add_group_candidate(
                    db,
                    cls._sanitize_group_candidate_payload(payload),
                )
            )
        return rebuilt_candidates

    @classmethod
    def _candidate_row_to_payload(cls, candidate) -> dict:
        metadata = getattr(candidate, 'metadata_json', None) or {}
        return {
            'id': getattr(candidate, 'id', None),
            'request_id': getattr(candidate, 'request_id', None),
            'split_group_id': getattr(candidate, 'split_group_id', None),
            'group_uid': getattr(candidate, 'group_uid', None),
            'biz_type': getattr(candidate, 'biz_type', None),
            'category_name': getattr(candidate, 'category_name', None),
            'partner_id': getattr(candidate, 'partner_id', None),
            'partner_name': getattr(candidate, 'partner_name', None),
            'rank_no': getattr(candidate, 'rank_no', None),
            'match_score': float(getattr(candidate, 'match_score', 0) or 0),
            'price_score': float(getattr(candidate, 'price_score', 0) or 0),
            'delivery_score': float(getattr(candidate, 'delivery_score', 0) or 0),
            'quality_score': float(getattr(candidate, 'quality_score', 0) or 0),
            'cooperation_score': float(getattr(candidate, 'cooperation_score', 0) or 0),
            'total_score': float(getattr(candidate, 'total_score', 0) or 0),
            'price': float(getattr(candidate, 'price')) if getattr(candidate, 'price', None) is not None else None,
            'status': getattr(candidate, 'status', None),
            'source_type': getattr(candidate, 'source_type', None),
            'match_rule_id': getattr(candidate, 'match_rule_id', None),
            'match_reason': getattr(candidate, 'match_reason', None),
            'site_priority_level': getattr(candidate, 'site_priority_level', None),
            'site_priority_type': getattr(candidate, 'site_priority_type', None),
            'ranking_reason': getattr(candidate, 'ranking_reason', None),
            'supplier_priority_no': metadata.get('supplierPriorityNo') or metadata.get('supplier_priority_no')
            if isinstance(metadata, dict)
            else None,
            'price_priority_no': metadata.get('pricePriorityNo') or metadata.get('price_priority_no')
            if isinstance(metadata, dict)
            else None,
            'metadata': metadata if isinstance(metadata, dict) else {},
        }

    @classmethod
    async def _normalize_candidate_payload_partner_refs(cls, db: AsyncSession, payloads: list[dict]) -> list[dict]:
        if not payloads or not hasattr(db, 'execute'):
            return payloads

        supplier_ids = [
            int(item.get('partner_id'))
            for item in payloads
            if item.get('partner_id') is not None
        ]
        if not supplier_ids:
            return []

        supplier_ref_map = await PurchaseGroupSupplierCandidateService.resolve_supplier_partner_refs(db, supplier_ids)
        normalized_payloads = []
        for item in payloads:
            partner_id = item.get('partner_id')
            if partner_id is None:
                continue
            supplier_ref = supplier_ref_map.get(int(partner_id))
            if supplier_ref is None or supplier_ref.get('partner_id') is None:
                continue
            normalized_partner_id = int(supplier_ref['partner_id'])
            item['partner_id'] = normalized_partner_id
            item['partner_name'] = supplier_ref.get('partner_name') or item.get('partner_name')
            normalized_payloads.append(item)
        return normalized_payloads

    @staticmethod
    def _candidate_payload_to_object(payload: dict):
        metadata = dict(payload.get('metadata') or {})
        if payload.get('supplier_priority_no') is not None:
            metadata['supplierPriorityNo'] = payload.get('supplier_priority_no')
        if payload.get('price_priority_no') is not None:
            metadata['pricePriorityNo'] = payload.get('price_priority_no')
        return type('CandidateSnapshot', (), {
            'metadata_json': metadata,
            **payload,
        })()

    @classmethod
    def _sanitize_group_candidate_payload(cls, payload: dict) -> dict:
        cleaned = dict(payload)
        cleaned.pop('config_rank_order', None)
        cleaned.pop('geo_rank', None)
        priority_metadata = dict(cleaned.get('metadata') or cleaned.get('metadata_json') or {})
        if cleaned.get('supplier_priority_no') is not None:
            priority_metadata['supplierPriorityNo'] = cleaned.get('supplier_priority_no')
        if cleaned.get('price_priority_no') is not None:
            priority_metadata['pricePriorityNo'] = cleaned.get('price_priority_no')
        if priority_metadata:
            cleaned['metadata_json'] = priority_metadata
        cleaned.pop('metadata', None)
        cleaned.pop('supplier_priority_no', None)
        cleaned.pop('price_priority_no', None)
        return cleaned

    @classmethod
    def _label_material_category(cls, value: str | None) -> str | None:
        return PurchaseGroupSupplierCandidateService._category_label(value)

    @classmethod
    def _normalize_match_rule_reason_text(cls, reason: str | None, material_category: str | None) -> str | None:
        text = cls._clean_text(reason)
        if not text:
            return None
        if '分类=' in text or '鍒嗙被=' in text:
            return text

        parts: list[str] = []
        if '物料分类匹配' in text or '鐗╂枡鍒嗙被鍖归厤' in text:
            category_label = cls._label_material_category(material_category)
            if category_label:
                parts.append(f'分类={category_label}')
        if '物料精确匹配' in text or '鐗╂枡绮剧‘鍖归厤' in text:
            parts.append('物料=精确匹配')

        for marker in ('关键词命中:', '鍏抽敭璇嶅懡涓?'):
            if marker not in text:
                continue
            keyword = cls._clean_text(text.split(marker, 1)[1].split('；', 1)[0].split(';', 1)[0])
            if keyword:
                parts.append(f'关键词={keyword}')
                break
        return '，'.join(parts) if parts else text

    @classmethod
    def _build_group_candidate_models(cls, candidates: list, group) -> list[PurchaseDecisionGroupCandidateModel]:
        category_code = cls._get_group_value(group, 'biz_type', None)
        result: list[PurchaseDecisionGroupCandidateModel] = []
        for item in candidates:
            payload = PurchaseDecisionGroupCandidateModel.model_validate(item).model_dump()
            metadata = getattr(item, 'metadata_json', None) or {}
            if isinstance(metadata, dict):
                supplier_priority_no = metadata.get('supplierPriorityNo') or metadata.get('supplier_priority_no')
                price_priority_no = metadata.get('pricePriorityNo') or metadata.get('price_priority_no')
                if supplier_priority_no is not None:
                    payload['supplier_priority_no'] = supplier_priority_no
                if price_priority_no is not None:
                    payload['price_priority_no'] = price_priority_no
            payload['match_reason'] = cls._normalize_match_rule_reason_text(
                payload.get('match_reason'),
                category_code,
            )
            result.append(PurchaseDecisionGroupCandidateModel.model_validate(payload))
        return result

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
        value = cls._get_group_value(item, 'partner_id', None)
        if value is None:
            value = cls._get_group_value(item, 'supplier_id', None)
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @classmethod
    def _route_supplier_name(cls, item) -> str | None:
        return cls._clean_text(
            cls._get_group_value(item, 'partner_name', None)
            or cls._get_group_value(item, 'supplier_name', None)
        )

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
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = cls._snapshot_group(group)
        group_no = str(group_snapshot.get('group_no') or group_id)
        normalized_status = cls._normalize_group_status(group_snapshot)
        if normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED or group_snapshot.get('order_no'):
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组已生成采购订单，不能重复询价或下单',
                blocked_reason='ordered',
            )
        if normalized_status == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组已完成采购决策，不能重复询价或定标',
                blocked_reason='decision_confirmed',
            )
        if bool(group_snapshot.get('abnormal_flag', False)) and cls._clean_text(group_snapshot.get('abnormal_reason')) not in {
            'steel_price_missing',
            'hardware_price_missing',
            None,
        }:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组存在未处理异常，需先在 ERP 处理',
                blocked_reason='abnormal',
            )

        details = cls._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, group_id))
        if not details:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组没有可决策明细',
                blocked_reason='empty_details',
            )

        candidates = cls._build_group_candidate_models(
            await cls._get_or_rebuild_group_candidates(db, group_id, group_snapshot, details),
            group_snapshot,
        )
        allowed_supplier_ids = {int(item) for item in (supplier_ids or []) if item is not None}
        if allowed_supplier_ids:
            candidates = [
                item
                for item in candidates
                if item.partner_id is not None and int(item.partner_id) in allowed_supplier_ids
            ]
        if not candidates:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组没有可用候选供应商',
                blocked_reason='empty_supplier_pool',
            )

        supplier_routes: list[PurchaseDecisionRouteSupplierModel] = []
        for candidate in candidates:
            supplier_id = cls._route_candidate_supplier_id(candidate)
            if supplier_id is None:
                continue
            pricing_payload = await cls._resolve_group_pricing(
                db,
                group_snapshot,
                details,
                preview_supplier_id=supplier_id,
            )
            detail_rows = pricing_payload.get('detail_rows') or []
            missing_detail_count = len(
                [
                    item
                    for item in detail_rows
                    if cls._get_detail_value(item, 'unit_price', None) is None
                ]
            )
            priced_detail_count = len(detail_rows) - missing_detail_count
            group_price = pricing_payload.get('group_total_amount')
            full_priced = bool(detail_rows) and missing_detail_count == 0 and group_price is not None and float(group_price) > 0
            if full_priced:
                price_status = 'priced'
                resolved_price = float(group_price)
            elif priced_detail_count > 0:
                price_status = 'partial_priced'
                resolved_price = None
            else:
                price_status = 'unpriced'
                resolved_price = None
            supplier_routes.append(
                PurchaseDecisionRouteSupplierModel(
                    supplier_id=supplier_id,
                    supplier_name=cls._route_supplier_name(candidate),
                    rank_no=cls._get_group_value(candidate, 'rank_no', None),
                    price=resolved_price,
                    price_status=price_status,
                    missing_detail_count=missing_detail_count,
                )
            )

        if not supplier_routes:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组没有可用候选供应商',
                blocked_reason='empty_supplier_pool',
            )

        priced_suppliers = [item for item in supplier_routes if item.price_status == 'priced']
        partial_suppliers = [item for item in supplier_routes if item.price_status == 'partial_priced']
        unpriced_suppliers = [item for item in supplier_routes if item.price_status == 'unpriced']
        resolved_delivery_date = delivery_date or await cls._resolve_group_delivery_date(db, group_snapshot)
        resolved_pricing_mode = cls._clean_text(pricing_mode) or cls._clean_text(group_snapshot.get('pricing_mode')) or cls._default_pricing_mode(
            group_snapshot.get('biz_type')
        )

        if priced_suppliers and resolved_delivery_date is not None:
            recommended = sorted(
                priced_suppliers,
                key=lambda item: (
                    float(item.price or 0),
                    item.rank_no is None,
                    int(item.rank_no or 999999),
                    str(item.supplier_name or ''),
                ),
            )[0]
            decision_payload = {
                'groupId': int(group_id),
                'supplierId': int(recommended.supplier_id),
                'supplierName': recommended.supplier_name,
                'deliveryDate': resolved_delivery_date,
                'pricingMode': resolved_pricing_mode,
                'suggestedPrice': float(recommended.price or 0),
                'finalConfirmedPrice': float(recommended.price or 0),
                'pricingRemark': 'ERP 路由预览：拆单组已有完整价格，可进入供应商接单确认',
            }
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='direct_award',
                price_status='priced',
                route_reason='候选供应商已有完整价格，可直接确认采购决策并生成采购订单',
                delivery_date=resolved_delivery_date,
                pricing_mode=resolved_pricing_mode,
                recommended_supplier_id=int(recommended.supplier_id),
                recommended_supplier_name=recommended.supplier_name,
                suggested_price=float(recommended.price or 0),
                final_confirmed_price=float(recommended.price or 0),
                can_confirm_decision=True,
                can_create_order=True,
                should_dispatch_quote=False,
                supplier_count=len(supplier_routes),
                priced_supplier_count=len(priced_suppliers),
                partial_supplier_count=len(partial_suppliers),
                unpriced_supplier_count=len(unpriced_suppliers),
                candidate_suppliers=supplier_routes,
                decision_payload=decision_payload,
            )

        if priced_suppliers:
            route_reason = '候选供应商已有完整价格，但缺少交期，需补齐后才能下单'
            route_status = 'manual_review'
            price_status = 'priced'
            should_dispatch_quote = False
        elif partial_suppliers:
            route_reason = '候选供应商存在部分明细缺价，需要人工复核或继续询价'
            route_status = 'manual_review'
            price_status = 'partial_priced'
            should_dispatch_quote = True
        else:
            route_reason = '候选供应商没有可用价格，需要先发起询价'
            route_status = 'inquiry_required'
            price_status = 'unpriced'
            should_dispatch_quote = True

        return PurchaseDecisionRoutePreviewModel(
            group_id=int(group_id),
            group_no=group_no,
            route_status=route_status,
            price_status=price_status,
            route_reason=route_reason,
            delivery_date=resolved_delivery_date,
            pricing_mode=resolved_pricing_mode,
            can_confirm_decision=False,
            can_create_order=False,
            should_dispatch_quote=should_dispatch_quote,
            supplier_count=len(supplier_routes),
            priced_supplier_count=len(priced_suppliers),
            partial_supplier_count=len(partial_suppliers),
            unpriced_supplier_count=len(unpriced_suppliers),
            candidate_suppliers=supplier_routes,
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
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = cls._snapshot_group(group)
        if not PurchaseWorkbenchService._is_hardware_biz_type(group_snapshot.get('biz_type')):
            raise ValueError('只有五金拆单组支持提交报价审批')
        if cls._clean_text(group_snapshot.get('group_status')) == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('当前五金组已具备下单价格，无需重复提交报价审批')
        if not payload.lines:
            raise ValueError('请至少填写一条报价明细')

        supplier = await ProcurePriceDao.get_supplier_by_id(db, int(payload.supplier_id))
        if not supplier:
            raise ValueError('报价供应商不存在')
        supplier_name = getattr(supplier, 'partner_name', None)
        supplier_code = getattr(supplier, 'partner_code', None)
        detail_rows = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        detail_map = {int(getattr(item, 'request_detail_id')): item for item in detail_rows}
        approval_ids: list[int] = []
        now = datetime.now()

        for line in payload.lines:
            if float(line.unit_price or 0) <= 0:
                raise ValueError('报价单价必须大于 0')
            detail = detail_map.get(int(line.request_detail_id))
            if detail is None:
                raise ValueError(f'报价明细不属于当前拆单组: {line.request_detail_id}')
            material_name = cls._clean_text(getattr(detail, 'material_name', None)) or f'明细{line.request_detail_id}'
            hardware_price = await ProcurePriceDao.add_hardware_price(
                db,
                ProcureHardwarePriceModel(
                    material_no=cls._clean_text(getattr(detail, 'material_no', None)),
                    material_name=material_name,
                    specification=cls._clean_text(getattr(detail, 'specification', None)),
                    unit_price=Decimal(str(line.unit_price)),
                    supplier_id=int(payload.supplier_id),
                    supplier_code=supplier_code,
                    supplier_name=supplier_name,
                    effective_status='active',
                    approval_status='pending',
                    source_type='split_group_quote',
                    source_ref=f'split_group:{int(group_id)}:detail:{int(line.request_detail_id)}',
                    remark=payload.remark,
                    created_by=operator_id,
                    created_at=now,
                    updated_by=operator_id,
                    updated_at=now,
                ),
            )
            approval = await ProcurePriceDao.add_price_approval(
                db,
                ProcurePriceApprovalModel(
                    price_type='hardware',
                    price_id=int(hardware_price.id),
                    action_type='create',
                    material_no=hardware_price.material_no,
                    material_name=hardware_price.material_name,
                    supplier_id=int(payload.supplier_id),
                    supplier_name=supplier_name,
                    before_price=None,
                    after_price=Decimal(str(line.unit_price)),
                    status='pending',
                    apply_reason=payload.remark or f'五金拆单组 {group_snapshot.get("group_no")} 询价报价',
                    applied_by=operator_id,
                    applied_at=now,
                ),
            )
            approval_ids.append(int(approval.id))

        await PurchaseRequestSplitGroupDao.update_group(
            db,
            group_id,
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                'pricing_mode': 'hardware_quote',
                'pricing_remark': f'Hardware quote approval pending: {",".join(str(item) for item in approval_ids)}',
                'updated_by': operator_id,
                'updated_at': now,
            },
        )
        await db.commit()
        return PurchaseDecisionHardwareQuoteSubmitResultModel(
            group_id=int(group_id),
            approval_count=len(approval_ids),
            approval_ids=approval_ids,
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
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = cls._snapshot_group(group)
        if not PurchaseWorkbenchService._is_hardware_biz_type(group_snapshot.get('biz_type')):
            raise ValueError('只有五金拆单组支持供应商询价')

        supplier_id = int(payload.supplier_id)
        supplier = await ProcurePriceDao.get_supplier_by_id(db, supplier_id)
        if not supplier:
            raise ValueError('询价供应商不存在')
        candidates = await cls._get_or_rebuild_group_candidates(db, group_id, group_snapshot)
        candidate_ids = {
            int(getattr(candidate, 'partner_id'))
            for candidate in candidates
            if getattr(candidate, 'partner_id', None) is not None
        }
        if candidate_ids and supplier_id not in candidate_ids:
            raise ValueError('询价供应商不属于当前拆单组候选供应商')

        detail_rows = cls._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, group_id))
        if not detail_rows:
            raise ValueError('当前拆单组没有可询价明细')

        group_no = str(group_snapshot.get('group_no') or group_id)
        title = f'采购询价信息 - {group_no}'
        delivery_date = await cls._resolve_group_delivery_date(db, group_snapshot)
        delivery_date_value = cls._date_value(delivery_date)
        today = datetime.now().date()
        scope_json = cls._build_supplier_inquiry_scope(group_snapshot, detail_rows)

        existing_request = (
            await db.execute(
                select(EntrustOutsourceRequest).where(
                    EntrustOutsourceRequest.order_no == group_no,
                    EntrustOutsourceRequest.title == title,
                )
            )
        ).scalars().first()
        if existing_request:
            inquiry = existing_request
            inquiry.scope_json = scope_json
            inquiry.deadline = delivery_date_value or inquiry.deadline
            inquiry.delivery_date = delivery_date_value or inquiry.delivery_date
            inquiry.status = 'sent'
            inquiry.updated_at = datetime.now()
        else:
            inquiry = EntrustOutsourceRequest(
                project_id=int(group_snapshot.get('request_id') or 0),
                title=title,
                scope_json=scope_json,
                deadline=delivery_date_value,
                status='sent',
                created_by=operator_id,
                customer_name='采购',
                order_no=group_no,
                inquiry_date=today,
                delivery_date=delivery_date_value,
                material_preparation='our_side',
            )
            db.add(inquiry)
            await db.flush()

        existing_invitation = (
            await db.execute(
                select(EntrustInvitation).where(
                    EntrustInvitation.request_id == int(inquiry.id),
                    EntrustInvitation.supplier_id == supplier_id,
                )
            )
        ).scalars().first()
        reused = existing_invitation is not None
        if existing_invitation:
            invitation = existing_invitation
            if invitation.status == 'declined':
                invitation.status = 'sent'
                invitation.decline_remark = None
                invitation.sent_at = datetime.now()
        else:
            invitation = EntrustInvitation(
                request_id=int(inquiry.id),
                supplier_id=supplier_id,
                status='sent',
                sent_at=datetime.now(),
            )
            db.add(invitation)
            await db.flush()

        await PurchaseRequestSplitGroupDao.update_group(
            db,
            group_id,
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                'pricing_mode': 'detail_sum',
                'pricing_remark': f'已向供应商 {getattr(supplier, "partner_name", None) or supplier_id} 发送询价',
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
        return PurchaseDecisionSupplierInquirySendResultModel(
            group_id=int(group_id),
            group_no=group_no,
            supplier_id=supplier_id,
            inquiry_id=int(inquiry.id),
            invitation_id=int(invitation.id),
            status=str(invitation.status or 'sent'),
            reused=reused,
        )

    @staticmethod
    def _date_value(value):
        if value is None:
            return None
        if hasattr(value, 'date'):
            return value.date()
        return value

    @classmethod
    def _build_supplier_inquiry_scope(cls, group_snapshot: dict, details: list[dict]) -> list[dict]:
        scope = []
        for index, item in enumerate(details):
            request_detail_id = item.get('request_detail_id')
            part_name = (
                cls._clean_text(item.get('material_name'))
                or cls._clean_text(item.get('part_name'))
                or cls._clean_text(item.get('material_no'))
                or f'物料{index + 1}'
            )
            scope.append(
                {
                    'request_detail_id': request_detail_id,
                    'mold_code': group_snapshot.get('mold_no') or '',
                    'part_no': item.get('material_no') or str(request_detail_id or index + 1),
                    'part_name': part_name,
                    'material': item.get('material_mark') or '',
                    'qty': cls._to_number(item.get('group_quantity') or item.get('quantity') or 1),
                    'spec': item.get('specification') or '',
                    'processes': [],
                    'unit_price': item.get('unit_price') or 0,
                    'total_amount': item.get('total_price') or 0,
                    'purchase_group_id': group_snapshot.get('id'),
                    'purchase_group_no': group_snapshot.get('group_no'),
                }
            )
        return scope
    @classmethod
    async def _load_active_idle_decision_map(
        cls,
        db: AsyncSession,
        details: list[dict],
    ) -> dict[int, PurchaseRequestDetailScrapDecision]:
        detail_ids = [
            int(cls._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if cls._get_detail_value(item, 'request_detail_id', None) is not None
        ]
        decisions = await PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids(db, detail_ids)
        return {
            int(item.request_detail_id): item
            for item in decisions
            if getattr(item, 'request_detail_id', None) is not None
            and getattr(item, 'decision', None) in {'use', 'partial'}
        }

    @classmethod
    def _apply_idle_decisions_to_group_details(
        cls,
        details: list[dict],
        decision_map: dict[int, PurchaseRequestDetailScrapDecision],
    ) -> tuple[list[dict], list[PurchaseRequestDetailScrapDecision]]:
        adjusted_details: list[dict] = []
        applied_decisions: list[PurchaseRequestDetailScrapDecision] = []
        applied_decision_ids: set[int] = set()

        for item in details:
            request_detail_id = int(cls._get_detail_value(item, 'request_detail_id', 0) or 0)
            original_quantity = cls._to_number(cls._get_detail_value(item, 'group_quantity', 0))
            decision = decision_map.get(request_detail_id)
            idle_quantity = cls._to_number(getattr(decision, 'used_quantity', 0)) if decision else 0
            order_quantity = round(max(original_quantity - idle_quantity, 0), 3)

            if decision and getattr(decision, 'id', None) is not None and int(decision.id) not in applied_decision_ids:
                applied_decisions.append(decision)
                applied_decision_ids.add(int(decision.id))

            if order_quantity <= 0:
                continue

            adjusted_item = dict(item)
            adjusted_item['group_quantity'] = order_quantity
            adjusted_details.append(adjusted_item)

        return adjusted_details, applied_decisions

    @classmethod
    async def _finalize_idle_decisions_for_order(
        cls,
        db: AsyncSession,
        decisions: list[PurchaseRequestDetailScrapDecision],
        operator_id: int | None,
    ) -> None:
        now = datetime.now()
        for decision in decisions:
            scrap_inventory_id = getattr(decision, 'scrap_inventory_id', None)
            used_quantity = cls._to_decimal(getattr(decision, 'used_quantity', None))
            if scrap_inventory_id is None or used_quantity <= 0:
                continue

            scrap = await ScrapInventoryDao.get_by_id_for_update(db, int(scrap_inventory_id))
            if not scrap:
                raise ValueError('闲置库存不存在，不能生成采购订单')

            before_reserved = cls._to_decimal(getattr(scrap, 'reserved_quantity', None))
            before_used = cls._to_decimal(getattr(scrap, 'used_quantity', None))
            before_available = cls._to_decimal(getattr(scrap, 'available_quantity', None))
            if before_reserved < used_quantity:
                raise ValueError('闲置库存占用数量不足，不能生成采购订单')

            after_reserved = max(Decimal('0'), before_reserved - used_quantity)
            after_used = before_used + used_quantity
            if before_available > 0:
                next_status = 'available'
            elif after_reserved > 0:
                next_status = 'reserved'
            else:
                next_status = 'depleted'

            await ScrapInventoryDao.edit(
                db,
                int(scrap.id),
                {
                    'reserved_quantity': after_reserved,
                    'used_quantity': after_used,
                    'status': next_status,
                    'updated_by': operator_id,
                    'updated_at': now,
                },
            )
            await ScrapInventoryFlowDao.add(
                db,
                ScrapInventoryFlow(
                    scrap_inventory_id=int(scrap.id),
                    flow_type='use',
                    quantity=used_quantity,
                    before_quantity=before_reserved,
                    after_quantity=after_reserved,
                    business_type='purchase_request_detail',
                    business_id=getattr(decision, 'request_detail_id', None),
                    remark='设计订单使用闲置料抵扣采购',
                    created_by=operator_id,
                    created_at=now,
                ),
            )
            await PurchaseRequestDetailScrapDecisionDao.update_values(
                db,
                int(decision.id),
                {
                    'status': 'used',
                    'updated_by': operator_id,
                    'updated_at': now,
                },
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
        group = await PurchaseRequestSplitGroupDao.get_group_by_id_for_update(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = cls._snapshot_group(group)
        if group_snapshot.get('order_id') is not None or group_snapshot.get('order_no'):
            raise ValueError('当前拆单组已生成采购订单，不能重复下单')
        normalized_status = cls._normalize_group_status(group_snapshot)
        if (
            normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED
            and group_snapshot.get('order_id') is not None
            and group_snapshot.get('order_no')
        ):
            return cls._existing_order_batch_result(
                group_snapshot,
                int(group_snapshot['order_id']),
                str(group_snapshot['order_no']),
            )
        if normalized_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('当前分组尚未完成采购决策，不能生成采购订单')

        if bool(group_snapshot.get('abnormal_flag', False)):
            raise ValueError('异常分组未处理完成，不能生成采购订单')
        if group_snapshot.get('supplier_id') is None:
            raise ValueError('当前拆单组未确认供应商，不能生成采购订单')
        if group_snapshot.get('delivery_date') is None:
            raise ValueError('当前拆单组未确认交期，不能生成采购订单')
        if group_snapshot.get('final_confirmed_price') is None:
            raise ValueError('当前拆单组未确认最终价格，不能生成采购订单')

        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(group_snapshot['request_id']))
        if not purchase_request:
            raise ValueError(f'当前拆单组关联的采购申请已失效，请重新拆单: {int(group_snapshot["request_id"])}')

        derived_order_no = cls.derive_order_no_from_group_no(group_snapshot.get('group_no'))
        existing_order = await PurchaseOrderDao.get_purchase_order_entity_by_order_no(db, derived_order_no)
        if existing_order is not None:
            existing_group = await PurchaseRequestSplitGroupDao.get_group_by_order_id(db, int(existing_order.id))
            if int(getattr(group, 'order_id', 0) or 0) == int(existing_order.id) or (
                existing_group is not None and int(existing_group.id) == int(group_id)
            ):
                return cls._existing_order_batch_result(group_snapshot, int(existing_order.id), derived_order_no)
            raise ValueError(f'Derived purchase order no already exists: {derived_order_no}')

        details = cls._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, group_id))
        idle_decision_map = await cls._load_active_idle_decision_map(db, details)
        order_details, applied_idle_decisions = cls._apply_idle_decisions_to_group_details(details, idle_decision_map)
        if not order_details and not applied_idle_decisions:
            raise ValueError('当前分组没有可下单明细')
        pricing_payload = await cls._resolve_group_pricing(db, group_snapshot, order_details)
        pricing_detail_map = {
            int(item.get('request_detail_id')): item
            for item in pricing_payload.get('detail_rows', [])
            if item.get('request_detail_id') is not None
        }
        group_mold_id, group_mold_no = await cls._resolve_group_mold_snapshot(db, group_snapshot)
        adjusted_total_quantity = round(sum(cls._to_number(item.get('group_quantity', 0)) for item in order_details), 3)
        adjusted_total_amount = pricing_payload.get('group_total_amount')
        if adjusted_total_amount is None:
            adjusted_total_amount = 0 if applied_idle_decisions else float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0)
        group_payload = {
            'order_no': derived_order_no,
            'supplier_id': int(group_snapshot['supplier_id']),
            'supplier_name': group_snapshot.get('supplier_name'),
            'mold_id': group_mold_id,
            'mold_no': group_mold_no,
            'receive_mode': group_snapshot.get('receive_mode') or 'company_warehouse',
            'receive_party_type': 'company',
            'receive_party_id': None,
            'receive_party_name': None,
            'request_ids': [int(group_snapshot['request_id'])],
            'request_nos': [group_snapshot['request_no']] if group_snapshot.get('request_no') else [],
            'request_expected_dates': [group_snapshot['delivery_date']] if group_snapshot.get('delivery_date') else [],
            'detail_count': len(order_details),
            'total_quantity': adjusted_total_quantity,
            'total_amount': float(adjusted_total_amount or 0),
            'details': [
                {
                    'request_detail_id': int(item['request_detail_id']),
                    'request_id': int(group_snapshot['request_id']),
                    'request_no': group_snapshot.get('request_no'),
                    'supplier_id': int(group_snapshot['supplier_id']),
                    'supplier_name': group_snapshot.get('supplier_name'),
                    'mold_id': group_mold_id,
                    'mold_no': group_mold_no,
                    'receive_mode': group_snapshot.get('receive_mode') or 'company_warehouse',
                    'receive_party_type': 'company',
                    'receive_party_id': None,
                    'receive_party_name': None,
                    'material_no': item.get('material_no'),
                    'material_name': item.get('material_name'),
                    'specification': pricing_detail_map.get(int(item['request_detail_id']), {}).get('specification')
                    or item.get('specification'),
                    'part_name': item.get('part_name'),
                    'remaining_quantity': cls._to_number(item.get('group_quantity', 0)),
                    'unit_price': pricing_detail_map.get(int(item['request_detail_id']), {}).get('unit_price')
                    if pricing_detail_map.get(int(item['request_detail_id']), {}).get('unit_price') is not None
                    else (
                        float(item.get('unit_price')) if item.get('unit_price') is not None else None
                    ),
                    'total_price': pricing_detail_map.get(int(item['request_detail_id']), {}).get('total_price')
                    if pricing_detail_map.get(int(item['request_detail_id']), {}).get('total_price') is not None
                    else float(item.get('total_price') or 0),
                }
                for item in order_details
            ],
        }
        if group_payload['details']:
            result = await PurchaseOrderService.create_purchase_orders_from_workbench_groups_services(
                db,
                [group_payload],
                expected_date=group_snapshot.get('delivery_date'),
                operator_id=operator_id,
                operator_name=operator_name,
                remark=group_snapshot.get('pricing_remark'),
                commit=False,
            )
        else:
            result = PurchaseOrderBatchCreateResultModel(
                order_count=0,
                total_detail_count=0,
                total_quantity=0,
                total_amount=0,
                orders=[],
            )
        await cls._finalize_idle_decisions_for_order(db, applied_idle_decisions, operator_id)
        first_order = result.orders[0] if result.orders else None
        await PurchaseRequestSplitGroupDao.mark_group_ordered(
            db,
            group_id=group_id,
            order_id=int(first_order.order_id) if first_order else None,
            order_no=getattr(first_order, 'order_no', None) if first_order else None,
            operator_id=operator_id,
        )
        affected_detail_ids = {
            int(cls._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if cls._get_detail_value(item, 'request_detail_id', None) is not None
        }
        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, affected_detail_ids)
        await PurchaseRequestService.sync_status_by_detail_services(db, {int(group_snapshot['request_id'])})
        await PurchaseRequestService.refresh_purchase_request_flow_fields(db, int(group_snapshot['request_id']))
        await db.commit()
        return result
