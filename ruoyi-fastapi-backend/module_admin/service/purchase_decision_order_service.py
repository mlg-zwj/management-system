from __future__ import annotations

import sys

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import PurchaseSupplierAiDispatch
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateResultModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseDecisionOrderService:
    """采购决策确认后生成采购订单的主链路。"""

    @staticmethod
    def _decision_service(decision_service=None):
        if decision_service is not None:
            return decision_service
        from module_admin.service.purchase_decision_service import PurchaseDecisionService

        return PurchaseDecisionService

    @staticmethod
    def _facade_module_attr(decision_service, name: str, fallback):
        if decision_service is None:
            return fallback
        module_name = getattr(decision_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @staticmethod
    def _to_float(value) -> float | None:
        if value is None or value == '':
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @classmethod
    async def _resolve_supplier_quote_pricing_payload(
        cls,
        db: AsyncSession,
        *,
        group_snapshot: dict,
        order_details: list[dict],
        pricing_payload: dict,
    ) -> dict:
        if cls._clean_text(group_snapshot.get('pricing_mode')) != 'supplier_quote':
            return pricing_payload
        supplier_id = cls._to_int(group_snapshot.get('supplier_id'))
        group_id = cls._to_int(group_snapshot.get('id'))
        if supplier_id is None or group_id is None or not order_details:
            return pricing_payload
        quote = await cls._load_supplier_quote_for_group(
            db,
            group_id=group_id,
            supplier_id=supplier_id,
        )
        if quote is None:
            return pricing_payload
        detail_rows = cls._supplier_quote_detail_rows(
            order_details=order_details,
            pricing_payload=pricing_payload,
            quote=quote,
            final_confirmed_price=cls._to_float(group_snapshot.get('final_confirmed_price')),
        )
        if not detail_rows:
            return pricing_payload
        has_unpriced = any(item.get('unit_price') is None for item in detail_rows)
        total_amount = (
            None
            if has_unpriced
            else round(sum(float(item.get('total_price') or 0) for item in detail_rows), 2)
        )
        return {
            **pricing_payload,
            'detail_rows': detail_rows,
            'group_total_amount': total_amount,
            'pricing_source': 'supplier_quote',
        }

    @classmethod
    async def _load_supplier_quote_for_group(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
    ) -> dict | None:
        result = await db.execute(
            select(PurchaseSupplierAiDispatch)
            .where(
                PurchaseSupplierAiDispatch.source_type == 'split_group',
                PurchaseSupplierAiDispatch.source_id == int(group_id),
                PurchaseSupplierAiDispatch.supplier_id == int(supplier_id),
                PurchaseSupplierAiDispatch.stage == 'quote',
                PurchaseSupplierAiDispatch.status.in_(
                    ('quote_replied', 'quote_submitted', 'quoted', 'closed', 'cancelled')
                ),
                func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
            )
            .order_by(PurchaseSupplierAiDispatch.id.desc())
        )
        for dispatch in result.scalars().all():
            reply = getattr(dispatch, 'reply', None)
            if not isinstance(reply, dict):
                continue
            quote_results = reply.get('quoteResults')
            if isinstance(quote_results, list):
                for item in quote_results:
                    if isinstance(item, dict):
                        return item
                continue
            return reply
        return None

    @classmethod
    def _supplier_quote_detail_rows(
        cls,
        *,
        order_details: list[dict],
        pricing_payload: dict,
        quote: dict,
        final_confirmed_price: float | None,
    ) -> list[dict]:
        base_rows = {
            int(item.get('request_detail_id')): item
            for item in pricing_payload.get('detail_rows', [])
            if item.get('request_detail_id') is not None
        }
        line_prices = [
            item for item in quote.get('linePrices', []) if isinstance(item, dict)
        ]
        rows: list[dict] = []
        for index, detail in enumerate(order_details):
            request_detail_id = cls._to_int(detail.get('request_detail_id'))
            base_row = dict(base_rows.get(request_detail_id, {}))
            line = cls._supplier_quote_line_for_detail(
                line_prices,
                detail=detail,
                index=index,
            )
            quantity = cls._to_float(detail.get('group_quantity')) or 1
            unit_price, total_price = cls._supplier_quote_line_amounts(
                line,
                quantity=quantity,
                fallback_total=final_confirmed_price if len(order_details) == 1 else None,
            )
            rows.append(
                {
                    **base_row,
                    'request_detail_id': request_detail_id,
                    'material_no': base_row.get('material_no') or detail.get('material_no'),
                    'material_name': base_row.get('material_name') or detail.get('material_name'),
                    'specification': base_row.get('specification') or detail.get('specification'),
                    'part_name': base_row.get('part_name') or detail.get('part_name'),
                    'group_quantity': quantity,
                    'unit_price': unit_price,
                    'total_price': total_price,
                }
            )
        return rows

    @classmethod
    def _supplier_quote_line_for_detail(
        cls,
        line_prices: list[dict],
        *,
        detail: dict,
        index: int,
    ) -> dict | None:
        request_detail_id = cls._to_int(detail.get('request_detail_id'))
        material_no = cls._clean_text(detail.get('material_no'))
        for line in line_prices:
            line_detail_id = cls._to_int(
                line.get('requestDetailId')
                or line.get('request_detail_id')
                or line.get('detailId')
                or line.get('detail_id')
            )
            if request_detail_id is not None and line_detail_id == request_detail_id:
                return line
            line_index = cls._to_int(line.get('detailIndex') or line.get('detail_index'))
            if line_index is not None and line_index in {index, index + 1}:
                return line
            line_material_no = cls._clean_text(line.get('materialNo') or line.get('material_no'))
            if material_no and line_material_no == material_no:
                return line
        return line_prices[index] if index < len(line_prices) else None

    @classmethod
    def _supplier_quote_line_amounts(
        cls,
        line: dict | None,
        *,
        quantity: float,
        fallback_total: float | None,
    ) -> tuple[float | None, float | None]:
        line = line or {}
        unit_price = cls._to_float(
            line.get('quotedPrice')
            or line.get('unitPrice')
            or line.get('price')
            or line.get('unit_price')
        )
        total_price = cls._to_float(
            line.get('totalPrice')
            or line.get('total_price')
            or line.get('amount')
        )
        if unit_price is None and total_price is None:
            total_price = fallback_total
        if unit_price is None and total_price is not None:
            unit_price = round(total_price / quantity, 6) if quantity else total_price
        if total_price is None and unit_price is not None:
            total_price = round(unit_price * quantity, 2)
        return unit_price, total_price

    @staticmethod
    def _to_int(value) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def build_order_create_block_reason(
        cls,
        *,
        group_snapshot: dict,
        normalized_status: str,
        pricing_payload: dict | None = None,
    ) -> str | None:
        if normalized_status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED or group_snapshot.get('order_id') is not None or group_snapshot.get('order_no'):
            return '当前拆单组已生成采购订单，不能重复下单'
        if normalized_status != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            return '当前分组尚未完成采购决策，不能生成采购订单'
        if bool(group_snapshot.get('abnormal_flag', False)):
            return '异常分组未处理完成，不能生成采购订单'
        if group_snapshot.get('supplier_id') is None:
            return '当前拆单组未确认供应商，不能生成采购订单'
        if group_snapshot.get('delivery_date') is None:
            return '当前拆单组未确认交期，不能生成采购订单'
        final_confirmed_price = cls._to_float(group_snapshot.get('final_confirmed_price'))
        if final_confirmed_price is None:
            return '当前拆单组未确认最终价格，不能生成采购订单'
        if pricing_payload is None:
            return None

        detail_rows = pricing_payload.get('detail_rows') or []
        has_unpriced_detail = any(item.get('unit_price') is None for item in detail_rows)
        effective_total_amount = cls._to_float(pricing_payload.get('group_total_amount'))
        if has_unpriced_detail or effective_total_amount is None:
            return '当前分组存在无有效历史价格或价格已过期的明细，不能生成待接单采购订单，请先发起询价'
        if abs(final_confirmed_price - effective_total_amount) > 0.01:
            return '当前最终价格与有效历史价不一致，需先完成价格审批后再生成待接单采购订单'
        return None

    @classmethod
    async def create_purchase_order_from_group_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        operator_id: int,
        operator_name: str | None = None,
        decision_service=None,
    ) -> PurchaseOrderBatchCreateResultModel:
        service = cls._decision_service(decision_service)
        split_group_dao = cls._facade_module_attr(service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        request_dao = cls._facade_module_attr(service, 'PurchaseRequestDao', PurchaseRequestDao)
        order_dao = cls._facade_module_attr(service, 'PurchaseOrderDao', PurchaseOrderDao)
        order_service = cls._facade_module_attr(service, 'PurchaseOrderService', PurchaseOrderService)
        request_detail_service = cls._facade_module_attr(
            service,
            'PurchaseRequestDetailService',
            PurchaseRequestDetailService,
        )
        request_service = cls._facade_module_attr(service, 'PurchaseRequestService', PurchaseRequestService)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        batch_result_model = cls._facade_module_attr(
            service,
            'PurchaseOrderBatchCreateResultModel',
            PurchaseOrderBatchCreateResultModel,
        )

        group = await split_group_dao.get_group_by_id_for_update(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = service._snapshot_group(group)
        normalized_status = service._normalize_group_status(group_snapshot)
        if (
            normalized_status == status_registry.GROUP_STATUS_ORDERED
            and group_snapshot.get('order_id') is not None
            and group_snapshot.get('order_no')
        ):
            return service._existing_order_batch_result(
                group_snapshot,
                int(group_snapshot['order_id']),
                str(group_snapshot['order_no']),
            )
        if group_snapshot.get('order_id') is not None or group_snapshot.get('order_no'):
            raise ValueError('当前拆单组已生成采购订单，不能重复下单')
        if normalized_status != status_registry.GROUP_STATUS_DECISION_CONFIRMED:
            raise ValueError('当前分组尚未完成采购决策，不能生成采购订单')

        if bool(group_snapshot.get('abnormal_flag', False)):
            raise ValueError('异常分组未处理完成，不能生成采购订单')
        if group_snapshot.get('supplier_id') is None:
            raise ValueError('当前拆单组未确认供应商，不能生成采购订单')
        if group_snapshot.get('delivery_date') is None:
            raise ValueError('当前拆单组未确认交期，不能生成采购订单')
        if group_snapshot.get('final_confirmed_price') is None:
            raise ValueError('当前拆单组未确认最终价格，不能生成采购订单')

        purchase_request = await request_dao.get_purchase_request_by_id(db, int(group_snapshot['request_id']))
        if not purchase_request:
            raise ValueError(f'当前拆单组关联的采购申请已失效，请重新拆单: {int(group_snapshot["request_id"])}')

        derived_order_no = service.derive_order_no_from_group_no(group_snapshot.get('group_no'))
        existing_order = await order_dao.get_purchase_order_entity_by_order_no(db, derived_order_no)
        if existing_order is not None:
            existing_group = await split_group_dao.get_group_by_order_id(db, int(existing_order.id))
            if int(getattr(group, 'order_id', 0) or 0) == int(existing_order.id) or (
                existing_group is not None and int(existing_group.id) == int(group_id)
            ):
                return service._existing_order_batch_result(group_snapshot, int(existing_order.id), derived_order_no)
            raise ValueError(f'Derived purchase order no already exists: {derived_order_no}')

        details = service._snapshot_group_details(await split_group_dao.list_group_details(db, group_id))
        idle_decision_map = await service._load_active_idle_decision_map(db, details)
        order_details, applied_idle_decisions = service._apply_idle_decisions_to_group_details(
            details,
            idle_decision_map,
        )
        if not order_details and not applied_idle_decisions:
            raise ValueError('当前分组没有可下单明细')
        pricing_payload = await service._resolve_group_pricing(db, group_snapshot, order_details)
        pricing_payload = await cls._resolve_supplier_quote_pricing_payload(
            db,
            group_snapshot=group_snapshot,
            order_details=order_details,
            pricing_payload=pricing_payload,
        )
        block_reason = cls.build_order_create_block_reason(
            group_snapshot=group_snapshot,
            normalized_status=normalized_status,
            pricing_payload=pricing_payload if order_details else None,
        )
        if block_reason:
            raise ValueError(block_reason)
        pricing_detail_map = {
            int(item.get('request_detail_id')): item
            for item in pricing_payload.get('detail_rows', [])
            if item.get('request_detail_id') is not None
        }
        group_mold_id, group_mold_no = await service._resolve_group_mold_snapshot(db, group_snapshot)
        adjusted_total_quantity = round(sum(service._to_number(item.get('group_quantity', 0)) for item in order_details), 3)
        adjusted_total_amount = pricing_payload.get('group_total_amount')
        if adjusted_total_amount is None:
            adjusted_total_amount = (
                0
                if applied_idle_decisions
                else float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0)
            )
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
                    'remaining_quantity': service._to_number(item.get('group_quantity', 0)),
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
            result = await order_service.create_purchase_orders_from_workbench_groups_services(
                db,
                [group_payload],
                expected_date=group_snapshot.get('delivery_date'),
                operator_id=operator_id,
                operator_name=operator_name,
                remark=group_snapshot.get('pricing_remark'),
                commit=False,
            )
        else:
            result = batch_result_model(
                order_count=0,
                total_detail_count=0,
                total_quantity=0,
                total_amount=0,
                orders=[],
            )
        await service._finalize_idle_decisions_for_order(db, applied_idle_decisions, operator_id)
        first_order = result.orders[0] if result.orders else None
        await split_group_dao.mark_group_ordered(
            db,
            group_id=group_id,
            order_id=int(first_order.order_id) if first_order else None,
            order_no=getattr(first_order, 'order_no', None) if first_order else None,
            operator_id=operator_id,
        )
        affected_detail_ids = {
            int(service._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if service._get_detail_value(item, 'request_detail_id', None) is not None
        }
        await request_detail_service.sync_tracking_for_request_details(db, affected_detail_ids)
        await request_service.sync_status_by_detail_services(db, {int(group_snapshot['request_id'])})
        await request_service.refresh_purchase_request_flow_fields(db, int(group_snapshot['request_id']))
        await db.commit()
        return result
