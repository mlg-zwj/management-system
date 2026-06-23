from module_admin.service.purchase_split_pricing_service import PurchaseSplitPricingService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseSplitGroupingService:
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
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        return int(value)

    @classmethod
    def _derive_biz_type(cls, row: dict) -> str:
        return cls._clean_text(row.get('biz_type')) or cls._clean_text(row.get('material_category')) or 'general'

    @classmethod
    def _derive_category_name(cls, row: dict) -> str:
        return (
            cls._clean_text(row.get('category_name'))
            or cls._clean_text(row.get('legacy_category_name'))
            or cls._clean_text(row.get('material_category'))
            or 'unmatched'
        )

    @classmethod
    def _is_hardware_biz_type(cls, biz_type: str | None) -> bool:
        return PurchaseSplitPricingService._is_hardware_biz_type(biz_type)

    @classmethod
    def _has_effective_hardware_price(cls, row: dict) -> bool:
        unit_price = row.get('unit_price')
        try:
            normalized_price = float(unit_price)
        except (TypeError, ValueError):
            normalized_price = 0.0
        return normalized_price > 0 and cls._optional_int(row.get('supplier_id')) is not None

    @classmethod
    def _resolve_hardware_price_status(cls, row: dict, *, biz_type: str | None) -> str | None:
        if not cls._is_hardware_biz_type(biz_type):
            return None
        return 'priced' if cls._has_effective_hardware_price(row) else 'unpriced'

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
    def _calculate_split_total_price(
        cls,
        row: dict,
        *,
        unit_price: float | None,
        biz_type: str | None,
        long_fee_price: float | None = None,
    ) -> float:
        return PurchaseSplitPricingService._calculate_split_total_price(
            row,
            unit_price=unit_price,
            biz_type=biz_type,
            long_fee_price=long_fee_price,
        )

    @classmethod
    def _build_group_key(
        cls,
        *,
        supplier_id: int | None,
        mold_id: int | None,
        receive_mode: str,
        biz_type: str | None = None,
        category_name: str | None = None,
        mold_no: str | None = None,
        price_status: str | None = None,
        workbench_service=None,
    ) -> str:
        service = workbench_service or cls
        normalized_biz_type = service._clean_text(biz_type) or 'general'
        normalized_category = service._clean_text(category_name) or 'unmatched'
        normalized_mold = str(mold_id) if mold_id is not None else (service._clean_text(mold_no) or 'no_mold')
        base_key = f'pc:{normalized_biz_type}:{normalized_category}:{normalized_mold}:{receive_mode}'
        if service._is_hardware_biz_type(normalized_biz_type) and price_status:
            supplier_suffix = f':supplier:{supplier_id}' if price_status == 'priced' and supplier_id is not None else ''
            return f'{base_key}:hw_price:{price_status}{supplier_suffix}'
        return base_key

    @classmethod
    def _build_split_candidates_from_workbench_rows(
        cls,
        ready_rows: list[dict],
        *,
        workbench_service=None,
    ) -> list[dict]:
        service = workbench_service or cls
        candidates: list[dict] = []
        for row in ready_rows:
            mold_id = row.get('mold_id')
            remaining_quantity = service._to_number(row.get('remaining_quantity'))
            if remaining_quantity <= 0:
                continue
            receive_mode = service._clean_text(row.get('receive_mode')) or 'company_warehouse'
            normalized_mold_id = service._optional_int(mold_id)
            biz_type = service._derive_biz_type(row)
            category_name = service._derive_category_name(row)
            price_status = service._resolve_hardware_price_status(row, biz_type=biz_type)
            process_type = None if price_status == 'priced' else 'inquiry_required' if price_status == 'unpriced' else None
            action_type = 'inquiry' if process_type == 'inquiry_required' else 'split'
            supplier_id = service._optional_int(row.get('supplier_id')) if price_status == 'priced' else None
            supplier_name = service._clean_text(row.get('supplier_name')) if supplier_id is not None else None
            unit_price = float(row.get('unit_price')) if price_status == 'priced' and row.get('unit_price') is not None else None
            total_price = (
                service._calculate_split_total_price(row, unit_price=unit_price, biz_type=biz_type)
                if price_status == 'priced'
                else 0.0
            )
            split_status = 'grouped'
            abnormal_flag = False
            abnormal_reason = None
            abnormal_note = None
            if price_status == 'unpriced':
                split_status = 'pending_pricing_confirm'
                abnormal_flag = True
                abnormal_reason = 'hardware_price_missing'
                abnormal_note = 'No approved hardware price matched'
            group_key = service._build_group_key(
                supplier_id=supplier_id,
                mold_id=normalized_mold_id,
                receive_mode=receive_mode,
                biz_type=biz_type,
                category_name=category_name,
                mold_no=row.get('mold_no'),
                price_status=price_status,
            )
            candidates.append(
                {
                    'request_detail_id': int(row.get('detail_id')),
                    'request_id': int(row.get('request_id')),
                    'request_no': row.get('request_no'),
                    'request_expected_date': row.get('expected_date') or row.get('request_expected_date'),
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'mold_id': normalized_mold_id,
                    'mold_no': row.get('mold_no'),
                    'group_key': group_key,
                    'biz_type': biz_type,
                    'category_name': category_name,
                    'price_status': price_status,
                    'price_status_label': service._price_status_label(price_status),
                    'price_source': row.get('final_price_source'),
                    'process_type': process_type,
                    'process_type_label': service._process_type_label(process_type),
                    'action_type': action_type,
                    'action_label': service._action_label(action_type),
                    'match_rule_ids': row.get('match_rule_ids') or [],
                    'candidate_suppliers': row.get('candidate_suppliers') or [],
                    'candidate_supplier_summary': row.get('candidate_supplier_summary'),
                    'split_status': split_status,
                    'abnormal_flag': abnormal_flag,
                    'abnormal_reason': abnormal_reason,
                    'abnormal_note': abnormal_note,
                    'receive_mode': receive_mode,
                    'receive_party_type': 'company',
                    'receive_party_id': None,
                    'receive_party_name': None,
                    'receive_site_id': row.get('receive_site_id'),
                    'receive_site_name': row.get('receive_site_name'),
                    'receive_site_type': row.get('receive_site_type'),
                    'receive_address_snapshot': row.get('receive_address_snapshot'),
                    'material_id': row.get('material_id'),
                    'material_no': row.get('material_no'),
                    'material_name': row.get('material_name'),
                    'specification': row.get('specification'),
                    'material_mark': row.get('material_mark'),
                    'match_keyword': row.get('match_keyword'),
                    'match_rule_id': row.get('match_rule_id'),
                    'match_reason': row.get('match_reason') or '待人工分组',
                    'unit': row.get('unit'),
                    'part_id': row.get('part_id'),
                    'part_name': row.get('part_name'),
                    'weight': service._to_number(row.get('weight')),
                    'quantity': service._to_number(row.get('quantity')),
                    'ordered_quantity': service._to_number(row.get('ordered_quantity')),
                    'remaining_quantity': remaining_quantity,
                    'unit_price': unit_price,
                    'total_price': total_price,
                }
            )
        return candidates

    @classmethod
    def _build_workbench_split_groups(
        cls,
        candidates: list[dict],
        *,
        workbench_service=None,
    ) -> list[dict]:
        service = workbench_service or cls
        grouped: dict[str, dict] = {}
        for item in candidates:
            group_key = item.get('group_key') or service._build_group_key(
                supplier_id=item.get('supplier_id'),
                mold_id=item.get('mold_id'),
                receive_mode=str(item.get('receive_mode') or 'company_warehouse'),
                biz_type=item.get('biz_type'),
                category_name=item.get('category_name'),
                mold_no=item.get('mold_no'),
            )
            group = grouped.get(group_key)
            if not group:
                group = {
                    'group_key': group_key,
                    'group_name': item.get('category_name') or item.get('material_name') or group_key,
                    'supplier_id': item.get('supplier_id'),
                    'supplier_name': item.get('supplier_name'),
                    'mold_id': item.get('mold_id'),
                    'mold_no': item.get('mold_no'),
                    'biz_type': item.get('biz_type'),
                    'category_name': item.get('category_name'),
                    'price_status': item.get('price_status'),
                    'price_status_label': item.get('price_status_label'),
                    'process_type': item.get('process_type'),
                    'process_type_label': item.get('process_type_label'),
                    'action_type': item.get('action_type'),
                    'action_label': item.get('action_label'),
                    'match_rule_ids': [],
                    'candidate_suppliers': [],
                    'candidate_supplier_names': set(),
                    'split_status': item.get('split_status') or 'grouped',
                    'abnormal_flag': bool(item.get('abnormal_flag', False)),
                    'abnormal_reason': item.get('abnormal_reason'),
                    'abnormal_note': item.get('abnormal_note'),
                    'receive_mode': item.get('receive_mode') or 'company_warehouse',
                    'receive_party_type': item.get('receive_party_type'),
                    'receive_party_id': item.get('receive_party_id'),
                    'receive_party_name': item.get('receive_party_name'),
                    'receive_site_id': item.get('receive_site_id'),
                    'receive_site_name': item.get('receive_site_name'),
                    'receive_site_type': item.get('receive_site_type'),
                    'receive_address_snapshot': item.get('receive_address_snapshot'),
                    'request_ids': set(),
                    'request_nos': set(),
                    'request_expected_dates': set(),
                    'detail_count': 0,
                    'total_quantity': 0.0,
                    'total_amount': 0.0,
                    'suggested_price': None,
                    'final_confirmed_price': None,
                    'pricing_mode': None,
                    'pricing_remark': None,
                    'group_status': None,
                    'details': [],
                }
                grouped[group_key] = group

            request_id = item.get('request_id')
            request_no = item.get('request_no')
            request_expected_date = item.get('request_expected_date')
            if request_id is not None:
                group['request_ids'].add(int(request_id))
            if request_no:
                group['request_nos'].add(str(request_no))
            if request_expected_date is not None:
                group['request_expected_dates'].add(request_expected_date)
            if item.get('match_rule_id') is not None and item.get('match_rule_id') not in group['match_rule_ids']:
                group['match_rule_ids'].append(item.get('match_rule_id'))
            for supplier in item.get('candidate_suppliers') or []:
                supplier_id = supplier.get('supplier_id') or supplier.get('partner_id')
                supplier_name = supplier.get('supplier_name') or supplier.get('partner_name')
                supplier_key = supplier_id if supplier_id is not None else supplier_name
                if supplier_key in group['candidate_supplier_names']:
                    continue
                group['candidate_supplier_names'].add(supplier_key)
                group['candidate_suppliers'].append(supplier)
            if item.get('split_status') == 'pending_pricing_confirm':
                group['split_status'] = 'pending_pricing_confirm'
            elif group.get('split_status') != 'pending_pricing_confirm' and item.get('split_status') == 'pending_supplier_decision':
                group['split_status'] = 'pending_supplier_decision'
            if item.get('abnormal_flag'):
                group['abnormal_flag'] = True
                group['abnormal_reason'] = item.get('abnormal_reason') or group.get('abnormal_reason')
                group['abnormal_note'] = item.get('abnormal_note') or group.get('abnormal_note')

            group['detail_count'] += 1
            group['total_quantity'] += float(item.get('remaining_quantity') or 0)
            group['total_amount'] += float(item.get('total_price') or 0)
            group['details'].append(item)

        result: list[dict] = []
        for group in grouped.values():
            group['request_ids'] = sorted(group['request_ids'])
            group['request_nos'] = sorted(group['request_nos'])
            group['request_id'] = group['request_ids'][0] if group['request_ids'] else None
            group['request_no'] = group['request_nos'][0] if group['request_nos'] else None
            group['request_expected_dates'] = sorted(group['request_expected_dates'])
            group['match_rule_ids'] = sorted(int(item) for item in group['match_rule_ids'] if item is not None)
            group['candidate_supplier_names'] = []
            group['candidate_supplier_summary'] = ', '.join(
                supplier.get('supplier_name') or supplier.get('partner_name')
                for supplier in group.get('candidate_suppliers', [])[:3]
                if supplier.get('supplier_name') or supplier.get('partner_name')
            ) or None
            group['total_quantity'] = round(group['total_quantity'], 3)
            group_total_amount = round(group['total_amount'], 2)
            if group.get('price_status') == 'priced' and service._is_hardware_biz_type(group.get('biz_type')):
                group['total_amount'] = group_total_amount
                group['suggested_price'] = group_total_amount
                group['final_confirmed_price'] = None
                group['pricing_mode'] = 'hardware_price'
                group['pricing_remark'] = 'Hardware price matched during split; pending manual supplier decision'
                group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
                group['split_status'] = 'pending_supplier_decision'
                group['abnormal_flag'] = False
                group['abnormal_reason'] = None
                group['abnormal_note'] = None
            elif group.get('price_status') == 'unpriced' and service._is_hardware_biz_type(group.get('biz_type')):
                group['total_amount'] = 0.0
                group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
            else:
                group['total_amount'] = 0.0
            group['details'] = sorted(
                group['details'],
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            result.append(group)

        result.sort(
            key=lambda item: (
                item.get('supplier_name') or '',
                item.get('biz_type') or '',
                item.get('category_name') or '',
                item.get('mold_no') or '',
                item.get('receive_mode') or '',
                int(item.get('supplier_id') or 0),
                int(item.get('mold_id') or 0),
            )
        )
        return result
