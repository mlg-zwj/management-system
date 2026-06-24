from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchCandidateSupplierModel,
    PurchaseWorkbenchSplitDetailItemModel,
    PurchaseWorkbenchSplitDetailModel,
    PurchaseWorkbenchSplitGroupModel,
    PurchaseWorkbenchSplitRowModel,
)
from module_admin.service.purchase_split_pricing_service import PurchaseSplitPricingService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_drawing_snapshot_service import PurchaseDrawingSnapshotService


class PurchaseSplitWorkbenchService:
    """待拆单工作台读侧、规则快照和卡片 VO 构建。"""

    ACTIVE_REQUEST_STATUSES = (1, 2)

    @staticmethod
    def _workbench_service(workbench_service=None):
        if workbench_service is not None:
            return workbench_service
        from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService

        return PurchaseWorkbenchService

    @staticmethod
    def _facade_module_attr(workbench_service, name: str, fallback):
        if workbench_service is None:
            return fallback
        module_name = getattr(workbench_service, '__module__', None)
        if not module_name:
            return fallback
        import sys

        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        return int(value)

    @classmethod
    def _has_split_supplier(cls, row: dict) -> bool:
        supplier_id = row.get('supplier_id')
        try:
            return supplier_id is not None and int(supplier_id) > 0
        except (TypeError, ValueError):
            return False

    @classmethod
    def _is_split_candidate(cls, row: dict, *, workbench_service=None) -> bool:
        service = cls._workbench_service(workbench_service)
        return service._to_number(row.get('remaining_quantity')) > 0

    @classmethod
    def _is_request_split_allowed(cls, row: dict, *, workbench_service=None) -> bool:
        service = cls._workbench_service(workbench_service)
        if 'request_status' not in row:
            return True
        try:
            return int(row.get('request_status') or -1) in service.ACTIVE_REQUEST_STATUSES
        except (TypeError, ValueError):
            return False

    @classmethod
    def _filter_split_allowed_rows(cls, rows: list[dict], *, workbench_service=None) -> list[dict]:
        service = cls._workbench_service(workbench_service)
        return [row for row in rows if service._is_request_split_allowed(row)]

    @classmethod
    async def _load_request_detail_rows(
        cls, db: AsyncSession, *, include_all_statuses: bool = False, workbench_service=None
    ) -> list[dict]:
        service = cls._workbench_service(workbench_service)
        conditions = [PurchaseRequest.is_deleted == 0]
        if not include_all_statuses:
            conditions.append(PurchaseRequest.status.in_(service.ACTIVE_REQUEST_STATUSES))
        rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.id.label('detail_id'),
                    PurchaseRequestDetail.request_id.label('request_id'),
                    PurchaseRequest.request_no.label('request_no'),
                    PurchaseRequest.expected_date.label('expected_date'),
                    PurchaseRequest.status.label('request_status'),
                    PurchaseRequest.approval_time.label('approval_time'),
                    PurchaseRequest.remark.label('request_remark'),
                    PurchaseRequestDetail.material_no.label('material_no'),
                    PurchaseRequestDetail.material_name.label('material_name'),
                    PurchaseRequestDetail.specification.label('specification'),
                    PurchaseRequestDetail.material_mark.label('material_mark'),
                    PurchaseRequestDetail.brand.label('brand'),
                    PurchaseRequestDetail.length.label('length'),
                    PurchaseRequestDetail.quantity.label('quantity'),
                    PurchaseRequestDetail.weight.label('weight'),
                    PurchaseRequestDetail.unit_price.label('unit_price'),
                    PurchaseRequestDetail.total_price.label('total_price'),
                    PurchaseRequestDetail.supplier_id.label('supplier_id'),
                    PurchaseRequestDetail.supplier_name.label('supplier_name'),
                    PurchaseRequestDetail.supplier_confirmed_flag.label('supplier_confirmed_flag'),
                    PurchaseRequestDetail.final_price_source.label('final_price_source'),
                    PurchaseRequestDetail.material_category.label('material_category'),
                    PurchaseRequestDetail.procurement_strategy.label('procurement_strategy'),
                    PurchaseRequestDetail.mold_id.label('mold_id'),
                    PurchaseRequestDetail.mold_no.label('mold_no'),
                    PurchaseRequestDetail.part_name.label('part_name'),
                    PurchaseRequestDetail.remark.label('detail_remark'),
                )
                .select_from(PurchaseRequestDetail)
                .join(PurchaseRequest, PurchaseRequest.id == PurchaseRequestDetail.request_id)
                .where(*conditions)
                .order_by(PurchaseRequest.expected_date.asc().nullslast(), PurchaseRequestDetail.id.asc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_ordered_quantity_map(cls, db: AsyncSession, request_detail_ids: list[int]) -> dict[int, float]:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                )
                .where(PurchaseOrderDetail.request_detail_id.in_(normalized_ids))
                .group_by(PurchaseOrderDetail.request_detail_id)
            )
        ).mappings().all()
        return {
            int(row.get('request_detail_id')): cls._to_number(row.get('ordered_quantity'))
            for row in rows
            if row.get('request_detail_id') is not None
        }

    @classmethod
    def _decorate_request_rows(cls, detail_rows: list[dict], ordered_quantity_map: dict[int, float]) -> list[dict]:
        decorated_rows: list[dict] = []
        for row in detail_rows:
            detail_id = int(row.get('detail_id') or 0)
            quantity = cls._to_number(row.get('quantity'))
            ordered_quantity = ordered_quantity_map.get(detail_id, 0.0)
            remaining_quantity = round(max(quantity - ordered_quantity, 0), 3)
            decorated_rows.append(
                {
                    **row,
                    'quantity': quantity,
                    'ordered_quantity': ordered_quantity,
                    'remaining_quantity': remaining_quantity,
                    **PurchaseDrawingSnapshotService.parse_remark(row.get('detail_remark')),
                }
            )
        return decorated_rows

    @classmethod
    async def _filter_ungrouped_rows(cls, db: AsyncSession, rows: list[dict], *, workbench_service=None) -> list[dict]:
        if not rows:
            return []
        dao = cls._facade_module_attr(workbench_service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        grouped_detail_ids = await dao.list_grouped_request_detail_ids(db)
        if not grouped_detail_ids:
            return rows
        return [
            row
            for row in rows
            if int(row.get('detail_id') or 0) not in grouped_detail_ids
        ]

    @classmethod
    def _derive_biz_type(cls, row: dict) -> str:
        return cls._clean_text(row.get('biz_type')) or cls._clean_text(row.get('material_category')) or 'general'

    @classmethod
    def _derive_category_name(cls, row: dict) -> str | None:
        return (
            cls._clean_text(row.get('category_name'))
            or cls._clean_text(row.get('legacy_category_name'))
            or cls._clean_text(row.get('material_category'))
        )

    @classmethod
    def _is_hardware_biz_type(cls, biz_type: str | None) -> bool:
        return PurchaseSplitPricingService._is_hardware_biz_type(biz_type)

    @classmethod
    def _has_effective_hardware_price(cls, row: dict, *, workbench_service=None) -> bool:
        service = cls._workbench_service(workbench_service)
        unit_price = row.get('unit_price')
        try:
            normalized_price = float(unit_price)
        except (TypeError, ValueError):
            normalized_price = 0.0
        return normalized_price > 0 and service._optional_int(row.get('supplier_id')) is not None

    @classmethod
    def _resolve_hardware_price_status(cls, row: dict, *, biz_type: str | None, workbench_service=None) -> str | None:
        service = cls._workbench_service(workbench_service)
        if not service._is_hardware_biz_type(biz_type):
            return None
        return 'priced' if service._has_effective_hardware_price(row) else 'unpriced'

    @staticmethod
    def _price_status_label(price_status: str | None) -> str | None:
        return {
            'priced': '有价格',
            'unpriced': '无价格',
        }.get(price_status)

    @staticmethod
    def _process_type_label(process_type: str | None) -> str | None:
        return {
            'direct_order': '可直接下单',
            'inquiry_required': '需先询价',
        }.get(process_type)

    @staticmethod
    def _action_label(action_type: str | None) -> str | None:
        return {
            'order': '生成订单',
            'inquiry': '发起询价',
            'split': '拆单处理',
        }.get(action_type)

    @classmethod
    def _resolve_split_status_label(cls, group: dict) -> str:
        process_type = cls._clean_text(group.get('process_type'))
        if process_type == 'direct_order':
            return '待下单'
        if process_type == 'inquiry_required':
            return '待询价'
        status = cls._clean_text(group.get('split_status'))
        if status == 'pending_pricing_confirm':
            return '待定价确认'
        if status == 'pending_supplier_decision':
            return '待供应商决策'
        return '待拆单'

    @classmethod
    def _split_rule_keywords(cls, value: str | None) -> list[str]:
        text = cls._clean_text(value)
        if not text:
            return []
        normalized = (
            text.replace('，', ',')
            .replace('、', ',')
            .replace(';', ',')
            .replace('\n', ',')
            .replace('\r', ',')
            .replace('\t', ',')
        )
        result: list[str] = []
        for item in normalized.split(','):
            keyword = cls._clean_text(item)
            if keyword and keyword not in result:
                result.append(keyword)
        return result

    @classmethod
    def _is_fallback_keyword_rule(cls, rule) -> bool:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        fallback_keywords = {'剩余其它', '剩余其他', '其它', '其他'}
        return any(
            keyword in fallback_keywords or any(marker in keyword for marker in fallback_keywords)
            for keyword in keywords
        )

    @classmethod
    def _match_rule_keywords(cls, row: dict, rule) -> list[str]:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        if not keywords:
            return []
        fields = [
            row.get('material_no'),
            row.get('material_name'),
            row.get('specification'),
            row.get('material_mark'),
            row.get('part_name'),
            row.get('mold_no'),
        ]
        detail_fields = [field for field in (cls._clean_text(item) for item in fields) if field]
        if not detail_fields:
            return []
        detail_text = ' | '.join(detail_fields).lower()
        is_exact = int(getattr(rule, 'is_exact', 0) or 0) == 1
        matched: list[str] = []
        for keyword in keywords:
            keyword_text = keyword.lower()
            if is_exact:
                if any(field.lower() == keyword_text for field in detail_fields):
                    matched.append(keyword)
            elif keyword_text in detail_text:
                matched.append(keyword)
        if not matched and cls._is_fallback_keyword_rule(rule):
            matched.append('fallback')
        return matched

    @classmethod
    def _select_row_match_rules(cls, row: dict, rules: list) -> tuple[object | None, list[str], list]:
        specific_matches: list[tuple[object, list[str]]] = []
        fallback_matches: list[tuple[object, list[str]]] = []

        for rule in rules:
            matched_keywords = cls._match_rule_keywords(row, rule)
            rule_keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
            if rule_keywords and not matched_keywords:
                continue
            if matched_keywords == ['fallback']:
                fallback_matches.append((rule, matched_keywords))
            else:
                specific_matches.append((rule, matched_keywords))

        selected_matches = specific_matches if specific_matches else fallback_matches
        if not selected_matches:
            return None, [], []

        matched_rule, matched_keywords = selected_matches[-1]
        matched_rules = [rule for rule, _ in selected_matches]
        return matched_rule, matched_keywords, matched_rules

    @classmethod
    def _build_rule_candidate_supplier_snapshot(cls, rules: list, *, workbench_service=None) -> tuple[list[dict], str | None]:
        service = cls._workbench_service(workbench_service)
        candidates: list[dict] = []
        seen_supplier_ids: set[int] = set()
        for rule in rules:
            supplier_id = service._optional_int(getattr(rule, 'supplier_id', None))
            if supplier_id is None or supplier_id in seen_supplier_ids:
                continue
            seen_supplier_ids.add(supplier_id)
            supplier_name = service._clean_text(getattr(rule, 'supplier_name', None)) or f'Supplier#{supplier_id}'
            candidates.append(
                {
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'match_rule_id': int(rule.id) if getattr(rule, 'id', None) is not None else None,
                    'priority': int(getattr(rule, 'priority', 100) or 100),
                }
            )
        candidates.sort(key=lambda item: (int(item.get('priority') or 100), item.get('supplier_name') or ''))
        summary = ', '.join(item['supplier_name'] for item in candidates[:3]) if candidates else None
        return candidates, summary

    @classmethod
    def _candidate_supplier_payload_to_workbench_model(
        cls, payload: dict | PurchaseWorkbenchCandidateSupplierModel, *, workbench_service=None
    ) -> PurchaseWorkbenchCandidateSupplierModel:
        if isinstance(payload, PurchaseWorkbenchCandidateSupplierModel):
            return payload
        service = cls._workbench_service(workbench_service)
        metadata = payload.get('metadata') or payload.get('metadata_json') or {}
        supplier_priority_no = None
        if isinstance(metadata, dict):
            supplier_priority_no = metadata.get('supplierPriorityNo') or metadata.get('supplier_priority_no')
        supplier_id = payload.get('partner_id') or payload.get('supplier_id')
        return PurchaseWorkbenchCandidateSupplierModel(
            supplierId=service._optional_int(supplier_id),
            supplierName=payload.get('partner_name') or payload.get('supplier_name'),
            rankNo=service._optional_int(payload.get('rank_no') or payload.get('priority')),
            sourceType=payload.get('source_type'),
            matchRuleId=service._optional_int(payload.get('match_rule_id')),
            matchReason=payload.get('match_reason'),
            supplierPriorityNo=service._optional_int(supplier_priority_no),
            rankingReason=payload.get('ranking_reason'),
        )

    @classmethod
    async def _attach_workbench_group_candidate_suppliers(
        cls, db: AsyncSession, groups: list[dict], *, operator_id: int | None = None, workbench_service=None
    ) -> list[dict]:
        service = cls._workbench_service(workbench_service)
        if not groups or not hasattr(db, 'execute'):
            return groups
        from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService

        decorated_groups: list[dict] = []
        for group in groups:
            if group.get('candidate_suppliers'):
                decorated_groups.append(group)
                continue
            group_for_builder = {**group, 'id': 0}
            try:
                payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                    db,
                    group=group_for_builder,
                    details=group.get('details', []),
                    operator_id=operator_id,
                )
            except (AttributeError, TypeError, ValueError):
                payloads = []
            candidate_suppliers = [
                service._candidate_supplier_payload_to_workbench_model(payload)
                for payload in payloads
            ]
            if not candidate_suppliers:
                candidate_suppliers = [
                    service._candidate_supplier_payload_to_workbench_model(payload)
                    for payload in group.get('candidate_suppliers', [])
                ]
            decorated_groups.append(
                {
                    **group,
                    'candidate_suppliers': candidate_suppliers,
                    'candidate_supplier_summary': '、'.join(
                        item.supplierName
                        for item in candidate_suppliers[:3]
                        if item.supplierName
                    )
                    or None,
                }
            )
        return decorated_groups

    @classmethod
    async def _decorate_rule_match_snapshots(
        cls, db: AsyncSession, rows: list[dict], *, workbench_service=None
    ) -> list[dict]:
        service = cls._workbench_service(workbench_service)
        dao = cls._facade_module_attr(workbench_service, 'PurchaseRequestSupplierCandidateDao', PurchaseRequestSupplierCandidateDao)
        if not rows:
            return []
        if not hasattr(db, 'execute'):
            return [
                {
                    **row,
                    'category_name': service._derive_category_name(row),
                    'match_rule_ids': row.get('match_rule_ids') or [],
                    'candidate_suppliers': row.get('candidate_suppliers') or [],
                    'candidate_supplier_summary': row.get('candidate_supplier_summary'),
                    'match_reason': service._clean_text(row.get('match_reason'))
                    or ('待人工分组' if row.get('supplier_id') is None else None),
                }
                for row in rows
            ]
        rule_cache: dict[tuple[str | None, int | None], list] = {}
        decorated_rows: list[dict] = []
        for row in rows:
            material_category = service._clean_text(row.get('material_category')) or None
            material_id = service._optional_int(row.get('material_id'))
            cache_key = (material_category, material_id)
            if cache_key not in rule_cache:
                rule_cache[cache_key] = await dao.list_rules(
                    db,
                    material_category,
                    material_id,
                )
            matched_rule, matched_keywords, matched_rules = service._select_row_match_rules(row, rule_cache[cache_key])
            if matched_rule:
                category_name = (
                    service._clean_text(getattr(matched_rule, 'category_name', None))
                    or service._clean_text(getattr(matched_rule, 'legacy_category_name', None))
                    or service._derive_category_name(row)
                )
                candidate_suppliers, candidate_supplier_summary = service._build_rule_candidate_supplier_snapshot(
                    matched_rules
                )
                match_keyword = '、'.join(matched_keywords) if matched_keywords else None
                match_reason = f'命中规则#{int(matched_rule.id)}'
                if match_keyword:
                    match_reason = f'{match_reason}: {match_keyword}'
                decorated_rows.append(
                    {
                        **row,
                        'category_name': category_name,
                        'match_keyword': match_keyword,
                        'match_rule_id': int(matched_rule.id),
                        'match_rule_ids': [
                            int(rule.id) for rule in matched_rules if getattr(rule, 'id', None) is not None
                        ],
                        'match_reason': match_reason,
                        'candidate_suppliers': candidate_suppliers,
                        'candidate_supplier_summary': candidate_supplier_summary,
                    }
                )
            else:
                decorated_rows.append(
                    {
                        **row,
                        'category_name': service._derive_category_name(row),
                        'match_keyword': None,
                        'match_rule_id': None,
                        'match_rule_ids': [],
                        'match_reason': service._clean_text(row.get('match_reason'))
                        or ('待人工分组' if row.get('supplier_id') is None else None),
                        'candidate_suppliers': [],
                        'candidate_supplier_summary': None,
                    }
                )
        return decorated_rows

    @classmethod
    def _build_workbench_group_model(cls, group: dict, *, workbench_service=None) -> PurchaseWorkbenchSplitGroupModel:
        service = cls._workbench_service(workbench_service)
        group_key = service._build_group_key(
            supplier_id=None,
            mold_id=service._optional_int(group.get('mold_id')),
            receive_mode=str(group.get('receive_mode') or 'company_warehouse'),
            biz_type=group.get('biz_type'),
            category_name=group.get('category_name'),
            mold_no=group.get('mold_no'),
        )
        return PurchaseWorkbenchSplitGroupModel(
            groupKey=group.get('group_key') or group_key,
            supplierId=None,
            supplierName=None,
            candidateSupplierSummary=group.get('candidate_supplier_summary'),
            candidateSuppliers=[
                service._candidate_supplier_payload_to_workbench_model(item)
                for item in group.get('candidate_suppliers', [])
            ],
            moldId=service._optional_int(group.get('mold_id')),
            moldNo=group.get('mold_no'),
            bizType=group.get('biz_type'),
            categoryName=group.get('category_name'),
            splitStatus=group.get('split_status'),
            splitStatusLabel=service._resolve_split_status_label(group),
            groupStatus=group.get('group_status'),
            priceStatus=group.get('price_status'),
            priceStatusLabel=group.get('price_status_label') or service._price_status_label(group.get('price_status')),
            processType=group.get('process_type'),
            processTypeLabel=group.get('process_type_label') or service._process_type_label(group.get('process_type')),
            actionType=group.get('action_type'),
            actionLabel=group.get('action_label') or service._action_label(group.get('action_type')),
            receiveMode=group.get('receive_mode') or 'company_warehouse',
            receiveSiteId=service._optional_int(group.get('receive_site_id')),
            receiveSiteName=group.get('receive_site_name'),
            receiveSiteType=group.get('receive_site_type'),
            receiveAddressSnapshot=group.get('receive_address_snapshot'),
            detailCount=int(group.get('detail_count') or 0),
            totalQuantity=service._to_number(group.get('total_quantity')),
            totalAmount=service._to_number(group.get('total_amount')),
            detailIds=[int(item.get('request_detail_id')) for item in group.get('details', []) if item.get('request_detail_id') is not None],
        )

    @classmethod
    def _build_workbench_pending_detail(
        cls, row: dict, *, workbench_service=None
    ) -> PurchaseWorkbenchSplitDetailItemModel:
        service = cls._workbench_service(workbench_service)
        biz_type = service._derive_biz_type(row)
        price_status = service._resolve_hardware_price_status(row, biz_type=biz_type)
        process_type = None if price_status == 'priced' else 'inquiry_required' if price_status == 'unpriced' else None
        return PurchaseWorkbenchSplitDetailItemModel(
            requestDetailId=int(row.get('detail_id')),
            requestId=int(row.get('request_id')),
            requestNo=row.get('request_no'),
            materialNo=row.get('material_no'),
            materialName=row.get('material_name'),
            specification=row.get('specification'),
            supplierId=None,
            supplierName=None,
            candidateSupplierSummary=None,
            moldId=int(row.get('mold_id')) if row.get('mold_id') is not None else None,
            moldNo=row.get('mold_no'),
            bizType=biz_type,
            priceStatus=price_status,
            priceStatusLabel=service._price_status_label(price_status),
            processType=process_type,
            processTypeLabel=service._process_type_label(process_type),
            receiveMode=service._clean_text(row.get('receive_mode')) or 'company_warehouse',
            quantity=service._to_number(row.get('quantity')),
            orderedQuantity=service._to_number(row.get('ordered_quantity')),
            remainingQuantity=service._to_number(row.get('remaining_quantity')),
            weight=service._to_number(row.get('weight')),
            unitPrice=float(row.get('unit_price')) if price_status == 'priced' and row.get('unit_price') is not None else None,
            totalAmount=(
                service._calculate_split_total_price(row, unit_price=float(row.get('unit_price')), biz_type=biz_type)
                if price_status == 'priced' and row.get('unit_price') is not None
                else 0
            ),
            drawingStatus=row.get('drawing_status'),
            drawingStatusLabel=row.get('drawing_status_label'),
            drawingSource=row.get('drawing_source'),
            drawingPreviewUrl=row.get('drawing_preview_url'),
            drawingDownloadUrl=row.get('drawing_download_url'),
            drawingFileName=row.get('drawing_file_name'),
        )

    @classmethod
    def _build_split_workbench_row(
        cls, request_id: int, rows: list[dict], *, workbench_service=None
    ) -> PurchaseWorkbenchSplitRowModel:
        service = cls._workbench_service(workbench_service)
        request_no = service._clean_text(rows[0].get('request_no')) if rows else None
        mold_nos = sorted({service._clean_text(row.get('mold_no')) for row in rows if service._clean_text(row.get('mold_no'))})
        hardware_rows = [row for row in rows if service._is_hardware_biz_type(service._derive_biz_type(row))]
        price_statuses = [
            service._resolve_hardware_price_status(row, biz_type=service._derive_biz_type(row))
            for row in hardware_rows
        ]
        priced_count = len([item for item in price_statuses if item == 'priced'])
        unpriced_count = len([item for item in price_statuses if item == 'unpriced'])
        price_summary = None
        process_summary = None
        split_status_label = '待拆单'
        action_type = 'split'
        if hardware_rows:
            if priced_count and not unpriced_count:
                price_summary = '有价格'
                process_summary = '需人工决策'
                split_status_label = '待供应商决策'
                action_type = 'split'
            elif unpriced_count and not priced_count:
                price_summary = '无价格'
                process_summary = '需先询价'
                split_status_label = '待询价确认'
                action_type = 'inquiry'
            else:
                price_summary = f'有价{priced_count} / 无价{unpriced_count}'
                process_summary = '需拆分处理'
                split_status_label = '待分组处理'
        supplier_names = sorted(
            {
                service._clean_text(supplier.get('supplier_name'))
                for row in rows
                for supplier in (row.get('candidate_suppliers') or [])
                if service._clean_text(supplier.get('supplier_name'))
            }
        )
        expected_dates = [row.get('expected_date') or row.get('request_expected_date') for row in rows]
        normalized_expected_dates = [item for item in expected_dates if item is not None]
        return PurchaseWorkbenchSplitRowModel(
            requestId=int(request_id),
            requestNo=request_no,
            moldNo=mold_nos[0] if len(mold_nos) == 1 else '多模具',
            expectedDate=min(normalized_expected_dates) if normalized_expected_dates else None,
            quantity=round(sum(service._to_number(row.get('remaining_quantity')) for row in rows), 3),
            pendingDetailCount=len(rows),
            supplierSummary='、'.join(supplier_names[:3]) if supplier_names else None,
            splitStatusLabel=split_status_label,
            priceSummary=price_summary,
            processSummary=process_summary,
            actionType=action_type,
            actionLabel={
                'order': '下单处理',
                'inquiry': '询价处理',
                'split': '拆单处理',
            }.get(action_type, '拆单处理'),
        )

    @classmethod
    async def get_split_workbench_detail_services(
        cls, db: AsyncSession, request_id: int, *, workbench_service=None
    ) -> PurchaseWorkbenchSplitDetailModel:
        service = cls._workbench_service(workbench_service)
        detail_rows = await service._load_request_detail_rows(db, include_all_statuses=True)
        scoped_rows = [row for row in detail_rows if int(row.get('request_id') or 0) == int(request_id)]
        if scoped_rows and not any(service._is_request_split_allowed(row) for row in scoped_rows):
            raise ValueError('采购申请审批通过后才能进入拆单分组')
        scoped_rows = service._filter_split_allowed_rows(scoped_rows)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in scoped_rows if row.get('detail_id') is not None],
        )
        request_rows = service._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if service._is_split_candidate(row)
        ]
        ready_rows = await service._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await service._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await service._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        if not ready_rows:
            raise ValueError('当前申请没有可拆单明细')
        candidates = service._build_split_candidates_from_workbench_rows(ready_rows)
        groups = service._build_workbench_split_groups(candidates)
        groups = await service._attach_workbench_group_candidate_suppliers(db, groups)
        return PurchaseWorkbenchSplitDetailModel(
            requestId=int(request_id),
            requestNo=ready_rows[0].get('request_no'),
            pendingDetails=[service._build_workbench_pending_detail(row) for row in ready_rows],
            groups=[service._build_workbench_group_model(group) for group in groups],
        )

    @classmethod
    async def list_split_workbench_rows_services(
        cls, db: AsyncSession, *, workbench_service=None
    ) -> list[PurchaseWorkbenchSplitRowModel]:
        service = cls._workbench_service(workbench_service)
        detail_rows = await service._load_request_detail_rows(db, include_all_statuses=True)
        detail_rows = service._filter_split_allowed_rows(detail_rows)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = service._decorate_request_rows(detail_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if service._is_split_candidate(row)
        ]
        ready_rows = await service._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await service._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await service._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        grouped_rows: dict[int, list[dict]] = {}
        for row in ready_rows:
            request_id = int(row.get('request_id'))
            grouped_rows.setdefault(request_id, []).append(row)
        result = [
            service._build_split_workbench_row(request_id, rows)
            for request_id, rows in sorted(grouped_rows.items(), key=lambda item: item[0])
        ]
        return result
