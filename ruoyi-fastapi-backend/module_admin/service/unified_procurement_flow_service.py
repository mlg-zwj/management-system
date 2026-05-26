from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class UnifiedProcurementFlowService:
    STAGES = [
        ('upload_import', '上传导入'),
        ('approval_confirm', '审批确认'),
        ('split_group', '拆单分组'),
        ('supplier_decision', '供应商决策'),
        ('place_order', '下单'),
        ('follow_up', '跟单催货'),
        ('shipping_logistics', '发货物流'),
        ('receiving_inspection', '收货验收'),
        ('finish_inbound', '完工入库'),
    ]

    @classmethod
    def stage_label(cls, stage_code: str | None) -> str | None:
        if not stage_code:
            return None
        for code, label in cls.STAGES:
            if code == stage_code:
                return label
        return stage_code

    @classmethod
    def _build_snapshot(cls, completed_codes: set[str], current_stage_code: str) -> dict:
        nodes: list[dict] = []
        for code, label in cls.STAGES:
            if code in completed_codes:
                status = 'completed'
            elif code == current_stage_code:
                status = 'current'
            else:
                status = 'pending'
            nodes.append(
                {
                    'code': code,
                    'label': label,
                    'completed': code in completed_codes,
                    'status': status,
                }
            )
        return {
            'currentStageCode': current_stage_code,
            'nodes': nodes,
        }

    @classmethod
    def build_request_flow_fields(
        cls,
        *,
        request_status: int | None,
        approval_status: str | None,
        split_group_count: int,
        supplier_decision_done: bool,
        purchase_order_count: int,
        accepted_order_count: int,
        delivery_count: int,
        arrival_count: int,
        inbound_count: int,
        abnormal_flag: bool,
        abnormal_reason: str | None,
        abnormal_note: str | None,
        ordered_quantity: float | int | None = None,
        inbound_quantity: float | int | None = None,
    ) -> dict:
        normalized_ordered_quantity = float(ordered_quantity or 0)
        normalized_inbound_quantity = float(inbound_quantity or 0)
        completed_codes = {'upload_import'}
        if approval_status == 'approved' or int(request_status or 0) >= PurchaseStatusRegistry.REQUEST_STATUS_APPROVED:
            completed_codes.add('approval_confirm')
        if int(split_group_count or 0) > 0:
            completed_codes.add('split_group')
        if supplier_decision_done or int(purchase_order_count or 0) > 0:
            completed_codes.add('supplier_decision')
        if int(purchase_order_count or 0) > 0:
            completed_codes.add('place_order')
        if int(accepted_order_count or 0) > 0 or int(delivery_count or 0) > 0 or int(arrival_count or 0) > 0 or int(inbound_count or 0) > 0:
            completed_codes.add('follow_up')
        if int(delivery_count or 0) > 0 or int(arrival_count or 0) > 0 or int(inbound_count or 0) > 0:
            completed_codes.add('shipping_logistics')
        if int(arrival_count or 0) > 0 or int(inbound_count or 0) > 0:
            completed_codes.add('receiving_inspection')
        if normalized_ordered_quantity > 0 and normalized_inbound_quantity >= normalized_ordered_quantity:
            completed_codes.add('finish_inbound')

        current_stage_code = 'finish_inbound'
        for code, _label in cls.STAGES:
            if code not in completed_codes:
                current_stage_code = code
                break

        return {
            'current_stage_code': current_stage_code,
            'stage_snapshot': cls._build_snapshot(completed_codes, current_stage_code),
            'abnormal_flag': bool(abnormal_flag),
            'abnormal_reason': abnormal_reason,
            'abnormal_note': abnormal_note,
        }

    @classmethod
    def build_group_flow_fields(
        cls,
        *,
        group_status: str | None,
        has_order: bool,
        has_delivery: bool,
        has_arrival: bool,
        has_inbound: bool,
        abnormal_flag: bool,
        abnormal_reason: str | None,
        abnormal_note: str | None,
        frozen_flag: bool,
    ) -> dict:
        normalized_status = str(group_status or '').strip()
        completed_codes = {'upload_import', 'approval_confirm', 'split_group'}
        if normalized_status in {
            PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
        } or has_order:
            completed_codes.add('supplier_decision')
        if normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED or has_order:
            completed_codes.add('place_order')
        if has_delivery or has_arrival or has_inbound:
            completed_codes.add('follow_up')
            completed_codes.add('shipping_logistics')
        elif normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED or has_order:
            completed_codes.add('follow_up')
        if has_arrival or has_inbound:
            completed_codes.add('receiving_inspection')
        if has_inbound:
            completed_codes.add('finish_inbound')

        current_stage_code = 'finish_inbound'
        for code, _label in cls.STAGES:
            if code not in completed_codes:
                current_stage_code = code
                break

        return {
            'current_stage_code': current_stage_code,
            'stage_snapshot': cls._build_snapshot(completed_codes, current_stage_code),
            'abnormal_flag': bool(abnormal_flag),
            'abnormal_reason': abnormal_reason,
            'abnormal_note': abnormal_note,
            'frozen_flag': bool(frozen_flag),
        }
