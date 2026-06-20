from __future__ import annotations

import sys

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


class PurchaseDecisionPricingService:
    """采购决策分组明细价格解析与供应商价格优先级计算。"""

    @staticmethod
    def _decision_service(decision_service=None):
        if decision_service is not None:
            return decision_service
        from module_admin.service.purchase_decision_candidate_service import PurchaseDecisionCandidateService

        return PurchaseDecisionCandidateService

    @staticmethod
    def _facade_module_attr(decision_service, name: str, fallback):
        if decision_service is None:
            return fallback
        module_name = getattr(decision_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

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
        service = cls._decision_service(decision_service)
        workbench_service = cls._facade_module_attr(service, 'PurchaseWorkbenchService', PurchaseWorkbenchService)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)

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
            and workbench_service._is_hardware_biz_type(biz_type)
            and group_status != status_registry.GROUP_STATUS_DECISION_CONFIRMED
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
                workbench_service._is_steel_biz_type(biz_type)
                and bool(material_mark)
                and (unit_price is None or supplier_id is not None)
            )
            if should_lookup_steel_price:
                if material_mark not in steel_price_cache:
                    steel_price_cache[material_mark] = await workbench_service._load_active_steel_price_rows(
                        db,
                        material_mark=material_mark,
                    )
                matched_price = workbench_service._pick_lowest_steel_price_row(
                    steel_price_cache.get(material_mark, []),
                    specification=specification,
                    supplier_id=int(supplier_id) if supplier_id is not None else None,
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    steel_base_unit_price = float(matched_price.unit_price)
                    fee_supplier_id = int(supplier_id) if supplier_id is not None else getattr(matched_price, 'supplier_id', None)
                    matched_fee_rules = await workbench_service._load_active_steel_long_fee_rules(
                        db,
                        supplier_id=fee_supplier_id,
                        material_mark=material_mark,
                    )
                    selected_fee_rule = workbench_service._pick_matching_steel_long_fee_rule(
                        matched_fee_rules,
                        length=workbench_service._resolve_steel_length(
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

            should_lookup_hardware_price = workbench_service._is_hardware_biz_type(biz_type) and unit_price is None
            if should_lookup_hardware_price:
                material_no = service._clean_text(source_material_no)
                material_name = service._clean_text(source_material_name)
                cache_key = f"{(material_no or '').upper()}|{(material_name or '').upper()}"
                if cache_key not in hardware_price_cache:
                    hardware_price_cache[cache_key] = await workbench_service._load_active_hardware_price_rows(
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
                matched_price = workbench_service._pick_lowest_hardware_price_row(
                    hardware_price_cache.get(cache_key, []),
                    row=hardware_row,
                    supplier_id=int(supplier_id) if supplier_id is not None else None,
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    unit_price = float(getattr(matched_price, 'unit_price'))

            if unit_price is None:
                has_unpriced_detail = True

            total_price = workbench_service._calculate_split_total_price(
                {
                    'weight': weight,
                    'quantity': service._to_number(service._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                },
                unit_price=unit_price,
                biz_type=biz_type,
                long_fee_price=steel_long_fee_price,
            )
            split_weight = workbench_service._calculate_remaining_weight(
                {
                    'weight': weight,
                    'quantity': service._to_number(service._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                }
            )
            steel_base_amount = (
                round(split_weight * float(steel_base_unit_price), 2)
                if steel_base_unit_price is not None and workbench_service._is_steel_biz_type(biz_type)
                else None
            )
            steel_long_fee_amount = (
                round(group_quantity * float(steel_long_fee_price), 2)
                if steel_long_fee_price is not None and workbench_service._is_steel_biz_type(biz_type)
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

    @classmethod
    async def calculate_supplier_group_reference_price(
        cls,
        db: AsyncSession,
        *,
        group,
        details: list[dict],
        source_detail_map: dict[int, object],
        supplier_id: int,
        decision_service=None,
    ) -> float | None:
        service = cls._decision_service(decision_service)
        workbench_service = cls._facade_module_attr(service, 'PurchaseWorkbenchService', PurchaseWorkbenchService)
        if not workbench_service._is_steel_biz_type(service._get_group_value(group, 'biz_type', None)):
            return None

        steel_price_cache: dict[str, list] = {}
        long_fee_cache: dict[tuple[int, str], list] = {}
        total_amount = 0.0
        has_priced_detail = False

        for detail in details:
            request_detail_id = int(service._get_detail_value(detail, 'request_detail_id', 0) or 0)
            source_detail = source_detail_map.get(request_detail_id)
            material_mark = (
                service._clean_text(service._get_detail_value(source_detail, 'material_mark', None))
                or service._clean_text(service._get_detail_value(detail, 'material_mark', None))
            )
            if not material_mark:
                return None

            if material_mark not in steel_price_cache:
                steel_price_cache[material_mark] = await workbench_service._load_active_steel_price_rows(
                    db,
                    material_mark=material_mark,
                )
            matched_price = workbench_service._pick_lowest_steel_price_row(
                steel_price_cache.get(material_mark, []),
                specification=service._get_detail_value(source_detail, 'specification', service._get_detail_value(detail, 'specification', None)),
                supplier_id=supplier_id,
                require_supplier_match=True,
            )
            if matched_price is None or getattr(matched_price, 'unit_price', None) is None:
                return None

            fee_cache_key = (int(supplier_id), material_mark)
            if fee_cache_key not in long_fee_cache:
                long_fee_cache[fee_cache_key] = await workbench_service._load_active_steel_long_fee_rules(
                    db,
                    supplier_id=supplier_id,
                    material_mark=material_mark,
                )
            length = service._get_detail_value(source_detail, 'length', service._get_detail_value(detail, 'length', None))
            selected_fee_rule = workbench_service._pick_matching_steel_long_fee_rule(
                long_fee_cache.get(fee_cache_key, []),
                length=workbench_service._resolve_steel_length(
                    length=length,
                    specification=service._get_detail_value(
                        source_detail,
                        'specification',
                        service._get_detail_value(detail, 'specification', None),
                    ),
                ),
            )
            long_fee_price = float(getattr(selected_fee_rule, 'fee_price', 0) or 0) if selected_fee_rule is not None else 0.0
            unit_price = float(matched_price.unit_price)
            group_quantity = service._to_number(service._get_detail_value(detail, 'group_quantity', 0))
            weight = service._to_number(service._get_detail_value(source_detail, 'weight', service._get_detail_value(detail, 'weight', 0)))
            detail_total = workbench_service._calculate_split_total_price(
                {
                    'weight': weight,
                    'quantity': service._to_number(service._get_detail_value(source_detail, 'quantity', group_quantity)),
                    'remaining_quantity': group_quantity,
                },
                unit_price=unit_price,
                biz_type=service._get_group_value(group, 'biz_type', None),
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
        *,
        decision_service=None,
    ) -> list[dict]:
        service = cls._decision_service(decision_service)
        workbench_service = cls._facade_module_attr(service, 'PurchaseWorkbenchService', PurchaseWorkbenchService)
        if not payloads or not workbench_service._is_steel_biz_type(service._get_group_value(group, 'biz_type', None)):
            return payloads
        source_detail_map = await service._load_group_detail_source_map(db, details)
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
                decision_service=service,
            )
            if reference_price is not None:
                payload['price'] = reference_price

        service.apply_price_priority_numbers(payloads)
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
        service.apply_candidate_total_scores(payloads)
        return payloads
