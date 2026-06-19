from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionGroupCandidateModel
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


class PurchaseDecisionCandidateService:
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

    @staticmethod
    def _get_detail_value(detail, field_name: str, default=None):
        if isinstance(detail, dict):
            return detail.get(field_name, default)
        return getattr(detail, field_name, default)

    @staticmethod
    def _get_group_value(group, field_name: str, default=None):
        if isinstance(group, dict):
            return group.get(field_name, default)
        return getattr(group, field_name, default)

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
        return [
            {field: cls._get_detail_value(detail, field, None) for field in snapshot_fields}
            for detail in details
        ]

    @classmethod
    async def _load_group_detail_source_map(cls, db: AsyncSession, details: list) -> dict[int, object]:
        detail_ids = [
            int(cls._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if cls._get_detail_value(item, 'request_detail_id', None) is not None
        ]
        if not detail_ids or not hasattr(db, 'execute'):
            return {}
        source_details = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, detail_ids)
        return {
            int(item.id): item
            for item in source_details
            if getattr(item, 'id', None) is not None
        }


    @classmethod
    async def resolve_group_pricing(
        cls,
        db: AsyncSession,
        group,
        details: list,
        preview_supplier_id: int | None = None,
        *,
        decision_service=None,
    ) -> dict:
        service = decision_service or cls
        details = service._snapshot_group_details(details)
        source_detail_map = await service._load_group_detail_source_map(db, details)
        normalized_details: list[dict] = []
        steel_price_cache: dict[str, list] = {}
        hardware_price_cache: dict[str, list] = {}
        total_amount = 0.0
        has_unpriced_detail = False
        biz_type = service._get_group_value(group, 'biz_type', None)
        supplier_id = preview_supplier_id if preview_supplier_id is not None else service._get_group_value(group, 'supplier_id', None)
        group_status = service._clean_text(service._get_group_value(group, 'group_status', None))
        should_preview_hardware_supplier_price = (
            preview_supplier_id is not None
            and PurchaseWorkbenchService._is_hardware_biz_type(biz_type)
            and group_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
        )

        for detail in details:
            request_detail_id = int(service._get_detail_value(detail, 'request_detail_id', 0) or 0)
            group_quantity = service._to_number(service._get_detail_value(detail, 'group_quantity', 0))
            source_detail = source_detail_map.get(request_detail_id)
            material_mark = (
                service._clean_text(service._get_detail_value(source_detail, 'material_mark', None))
                or service._clean_text(service._get_detail_value(detail, 'material_mark', None))
            )
            specification = service._get_detail_value(source_detail, 'specification', service._get_detail_value(detail, 'specification', None))
            weight = service._to_number(service._get_detail_value(source_detail, 'weight', service._get_detail_value(detail, 'weight', 0)))
            length = service._get_detail_value(source_detail, 'length', service._get_detail_value(detail, 'length', None))
            unit_price = service._get_detail_value(detail, 'unit_price', None)
            if should_preview_hardware_supplier_price:
                unit_price = None
            source_material_no = service._get_detail_value(source_detail, 'material_no', service._get_detail_value(detail, 'material_no', None))
            source_material_name = service._get_detail_value(source_detail, 'material_name', service._get_detail_value(detail, 'material_name', None))
            source_brand = service._get_detail_value(source_detail, 'brand', None)
            steel_base_unit_price = service._get_detail_value(detail, 'steel_base_unit_price', None)
            steel_long_fee_rule_id = service._get_detail_value(detail, 'steel_long_fee_rule_id', None)
            steel_long_fee_price = service._get_detail_value(detail, 'steel_long_fee_price', None)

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
                material_no = service._clean_text(source_material_no)
                material_name = service._clean_text(source_material_name)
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
                    'quantity': service._to_number(service._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                },
                unit_price=unit_price,
                biz_type=biz_type,
                long_fee_price=steel_long_fee_price,
            )
            split_weight = PurchaseWorkbenchService._calculate_remaining_weight(
                {
                    'weight': weight,
                    'quantity': service._to_number(service._get_detail_value(source_detail, 'quantity', group_quantity)),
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
                    'part_name': service._get_detail_value(detail, 'part_name', None),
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

    @staticmethod
    def sort_supplier_category_configs(rows: list) -> list:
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
    def candidate_priority_value(value, default: int = 999999) -> int:
        if value is None or value == '':
            return default
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def apply_price_priority_numbers(cls, payloads: list[dict]) -> None:
        priced_payloads = sorted(
            [item for item in payloads if item.get('price') is not None],
            key=lambda item: (
                float(item.get('price') or 0),
                cls.candidate_priority_value(item.get('rank_no')),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, item in enumerate(priced_payloads, start=1):
            item['price_priority_no'] = index
        for item in payloads:
            item.setdefault('price_priority_no', None)

    @classmethod
    def apply_candidate_total_scores(cls, payloads: list[dict]) -> None:
        for item in payloads:
            site_priority = cls.candidate_priority_value(item.get('site_priority_level'), 999)
            supplier_priority = cls.candidate_priority_value(item.get('supplier_priority_no'), 999)
            price_priority = cls.candidate_priority_value(item.get('price_priority_no'), 999)
            item['total_score'] = round(max(0, 1000 - site_priority * 100 - supplier_priority * 10 - price_priority), 4)

    @classmethod
    async def apply_supplier_category_config_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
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

        sorted_configs = cls.sort_supplier_category_configs(config_rows)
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

        cls.apply_price_priority_numbers(filtered_payloads)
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
        cls.apply_candidate_total_scores(filtered_payloads)
        return filtered_payloads

    @classmethod
    async def calculate_supplier_group_reference_price(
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
    async def apply_supplier_price_priority(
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
            reference_price = await cls.calculate_supplier_group_reference_price(
                db,
                group=group,
                details=details,
                source_detail_map=source_detail_map,
                supplier_id=int(partner_id),
            )
            if reference_price is not None:
                payload['price'] = reference_price

        cls.apply_price_priority_numbers(payloads)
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
        cls.apply_candidate_total_scores(payloads)
        return payloads

    @staticmethod
    def normalize_region_tuple(obj) -> tuple[str | None, str | None, str | None]:
        if obj is None:
            return None, None, None
        province = getattr(obj, 'province_code', None) if not isinstance(obj, dict) else obj.get('province_code')
        city = getattr(obj, 'city_code', None) if not isinstance(obj, dict) else obj.get('city_code')
        district = getattr(obj, 'district_code', None) if not isinstance(obj, dict) else obj.get('district_code')
        return province, city, district

    @classmethod
    def calculate_geo_rank_score(cls, receive_site, partner) -> tuple[int, str]:
        site_province, site_city, _site_district = cls.normalize_region_tuple(receive_site)
        partner_province, partner_city, _partner_district = cls.normalize_region_tuple(partner)
        if site_city and partner_city and site_city == partner_city:
            return 1, 'same_city'
        if site_province and partner_province and site_province == partner_province:
            return 2, 'same_province'
        return 3, 'cross_province'

    @classmethod
    async def apply_receive_site_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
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
                geo_rank, geo_reason = cls.calculate_geo_rank_score(receive_site, partner)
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
    def optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    async def build_hardware_price_candidate_payloads(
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
                supplier_id = cls.optional_int(getattr(price_row, 'supplier_id', None))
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
        selected_supplier_id = cls.optional_int(cls._get_group_value(group, 'supplier_id', None))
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
        cls.apply_price_priority_numbers(payloads)
        cls.apply_candidate_total_scores(payloads)
        return payloads

    @classmethod
    async def get_or_rebuild_group_candidates(
        cls,
        db: AsyncSession,
        group_id: int,
        group,
        details: list | None = None,
        *,
        decision_service=None,
    ) -> list:
        service = decision_service or cls
        candidates = await PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id(db, group_id)
        details = cls._snapshot_group_details(
            details
            if details is not None
            else await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
            if hasattr(db, 'execute')
            else []
        )
        hardware_price_payloads = await service._build_hardware_price_candidate_payloads(db, group, details)
        if hardware_price_payloads:
            return [service._candidate_payload_to_object(item) for item in hardware_price_payloads]

        if candidates:
            payloads = [service._candidate_row_to_payload(item) for item in candidates]
            payloads = await service._normalize_candidate_payload_partner_refs(db, payloads)
            payloads = await service._apply_receive_site_priority(db, group, payloads)
            payloads = await service._apply_supplier_price_priority(db, group, details, payloads)
            payloads = await service._apply_supplier_category_config_priority(db, group, payloads)
            return [service._candidate_payload_to_object(item) for item in payloads]

        payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
            db,
            group=group,
            details=details,
            operator_id=None,
        )
        payloads = await service._apply_receive_site_priority(db, group, payloads)
        payloads = await service._apply_supplier_price_priority(db, group, details, payloads)
        payloads = await service._apply_supplier_category_config_priority(db, group, payloads)
        if not payloads:
            return []

        await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, group_id)
        rebuilt_candidates = []
        for payload in payloads:
            rebuilt_candidates.append(
                await PurchaseRequestSupplierCandidateDao.add_group_candidate(
                    db,
                    service._sanitize_group_candidate_payload(payload),
                )
            )
        return rebuilt_candidates

    @staticmethod
    def candidate_row_to_payload(candidate) -> dict:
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

    @staticmethod
    async def normalize_candidate_payload_partner_refs(db: AsyncSession, payloads: list[dict]) -> list[dict]:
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
    def candidate_payload_to_object(payload: dict):
        metadata = dict(payload.get('metadata') or {})
        if payload.get('supplier_priority_no') is not None:
            metadata['supplierPriorityNo'] = payload.get('supplier_priority_no')
        if payload.get('price_priority_no') is not None:
            metadata['pricePriorityNo'] = payload.get('price_priority_no')
        return type('CandidateSnapshot', (), {
            'metadata_json': metadata,
            **payload,
        })()

    @staticmethod
    def sanitize_group_candidate_payload(payload: dict) -> dict:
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

    @staticmethod
    def label_material_category(value: str | None) -> str | None:
        return PurchaseGroupSupplierCandidateService._category_label(value)

    @classmethod
    def normalize_match_rule_reason_text(cls, reason: str | None, material_category: str | None) -> str | None:
        text = cls._clean_text(reason)
        if not text:
            return None
        if '分类=' in text or '鍒嗙被=' in text:
            return text

        parts: list[str] = []
        if '物料分类匹配' in text or '鐗╂枡鍒嗙被鍖归厤' in text:
            category_label = cls.label_material_category(material_category)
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
    def build_group_candidate_models(cls, candidates: list, group) -> list[PurchaseDecisionGroupCandidateModel]:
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
            payload['match_reason'] = cls.normalize_match_rule_reason_text(
                payload.get('match_reason'),
                category_code,
            )
            result.append(PurchaseDecisionGroupCandidateModel.model_validate(payload))
        return result

    @classmethod
    def route_candidate_supplier_id(cls, item) -> int | None:
        value = cls._get_group_value(item, 'partner_id', None)
        if value is None:
            value = cls._get_group_value(item, 'supplier_id', None)
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @classmethod
    def route_supplier_name(cls, item) -> str | None:
        return cls._clean_text(
            cls._get_group_value(item, 'partner_name', None)
            or cls._get_group_value(item, 'supplier_name', None)
        )
