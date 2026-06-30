from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionRoutePreviewModel,
    PurchaseDecisionRouteSupplierModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseDecisionRoutePreviewService:
    """采购决策 route preview 只读编排。"""

    @classmethod
    async def preview_group_route_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_ids: list[int] | None = None,
        delivery_date=None,
        pricing_mode: str | None = None,
        decision_service: Any,
    ) -> PurchaseDecisionRoutePreviewModel:
        helpers = decision_service
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = helpers._snapshot_group(group)
        group_no = str(group_snapshot.get('group_no') or group_id)
        normalized_status = helpers._normalize_group_status(group_snapshot)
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
        if bool(group_snapshot.get('abnormal_flag', False)) and helpers._clean_text(group_snapshot.get('abnormal_reason')) not in {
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

        details = helpers._snapshot_group_details(
            await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        )
        if not details:
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='blocked',
                price_status='blocked',
                route_reason='当前拆单组没有可决策明细',
                blocked_reason='empty_details',
            )

        candidates = helpers._build_group_candidate_models(
            await helpers._get_or_rebuild_group_candidates(db, group_id, group_snapshot, details),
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
        candidate_order_map: dict[int, int] = {}
        for candidate in candidates:
            supplier_id = helpers._route_candidate_supplier_id(candidate)
            if supplier_id is None:
                continue
            candidate_order_map.setdefault(int(supplier_id), len(candidate_order_map) + 1)
            pricing_payload = await helpers._resolve_group_pricing(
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
                    if helpers._get_detail_value(item, 'unit_price', None) is None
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
                    supplier_name=helpers._route_supplier_name(candidate),
                    rank_no=helpers._get_group_value(candidate, 'rank_no', None),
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
        resolved_delivery_date = delivery_date or await helpers._resolve_group_delivery_date(db, group_snapshot)
        resolved_pricing_mode = helpers._clean_text(pricing_mode) or helpers._clean_text(group_snapshot.get('pricing_mode')) or helpers._default_pricing_mode(
            group_snapshot.get('biz_type')
        )

        if priced_suppliers and resolved_delivery_date is not None:
            recommended = sorted(
                priced_suppliers,
                key=lambda item: (
                    float(item.price or 0),
                    candidate_order_map.get(int(item.supplier_id), 999999),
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
                'pricingRemark': 'ERP 路由预览：拆单组已有完整价格，按有价候选最低价自动进入供应商接单确认',
            }
            return PurchaseDecisionRoutePreviewModel(
                group_id=int(group_id),
                group_no=group_no,
                route_status='direct_award',
                price_status='priced',
                route_reason='候选供应商已有完整价格，按有价候选最低价直接确认采购决策并生成采购订单',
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
