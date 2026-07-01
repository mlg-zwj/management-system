from __future__ import annotations

import sys
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import (
    PurchaseOrderBatchCreateItemModel,
    PurchaseOrderBatchCreateResultModel,
    PurchaseOrderModel,
    PurchaseOrderSplitRequestModel,
)
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService


class PurchaseOrderCreateService:
    """采购订单创建编排：工作台分组、拆单确认和直接新增订单。"""

    @staticmethod
    def _order_service(order_service=None):
        if order_service is not None:
            return order_service
        from module_admin.service.purchase_order_service import PurchaseOrderService

        return PurchaseOrderService

    @staticmethod
    def _facade_module_attr(order_service, name: str, fallback):
        if order_service is None:
            return fallback
        module_name = getattr(order_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def create_purchase_order_core(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> PurchaseOrder:
        service = cls._order_service(order_service)
        generated_order_no = not purchase_order.order_no
        if not purchase_order.order_no:
            purchase_order.order_no = await service.generate_order_no(db)

        await service._fill_partner_snapshot(db, purchase_order)
        await service._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not service._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await service._validate_direct_order_relation(db, purchase_order)
            service._apply_direct_order_detail_context(purchase_order)

        await service._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await service._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await service._sync_request_order_relation_snapshot(db, purchase_order)
        if purchase_order.detail_list:
            purchase_order.total_amount = cls._calculate_order_total_amount(purchase_order.detail_list or [])

        purchase_order.status = 0
        db_purchase_order = await service._add_purchase_order_with_order_no_retry(
            db,
            purchase_order,
            allow_order_no_retry=generated_order_no,
        )

        purchase_order_detail_dao = cls._facade_module_attr(service, 'PurchaseOrderDetailDao', PurchaseOrderDetailDao)
        for detail in purchase_order.detail_list or []:
            detail.order_id = db_purchase_order.id
            detail.order_no = db_purchase_order.order_no
            await purchase_order_detail_dao.add_purchase_order_detail_dao(db, detail)

        request_detail_service = cls._facade_module_attr(
            service,
            'PurchaseRequestDetailService',
            PurchaseRequestDetailService,
        )
        await request_detail_service.sync_tracking_for_request_details(db, request_detail_ids)
        await service._sync_bom_purchase_state(db, bom_ids)
        return db_purchase_order

    @staticmethod
    def _calculate_order_total_amount(details: list[PurchaseOrderDetailModel]) -> float:
        total = 0.0
        for detail in details:
            detail_total = float(getattr(detail, 'total_price', None) or 0)
            if detail_total <= 0:
                quantity = float(getattr(detail, 'quantity', None) or 0)
                unit_price = getattr(detail, 'unit_price', None)
                if unit_price is not None and quantity > 0:
                    detail_total = quantity * float(unit_price)
            total += detail_total
        return round(total, 2)

    @classmethod
    async def create_purchase_orders_from_workbench_groups_services(
        cls,
        db: AsyncSession,
        groups: list[dict[str, Any]],
        *,
        expected_date=None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        remark: str | None = None,
        exclude_order_ids: list[int] | None = None,
        commit: bool = True,
        order_service=None,
    ) -> PurchaseOrderBatchCreateResultModel:
        service = cls._order_service(order_service)
        created_orders: list[PurchaseOrderBatchCreateItemModel] = []
        affected_request_ids: set[int] = set()
        now = datetime.now()
        try:
            for group in groups:
                affected_request_ids.update(int(item) for item in group.get('request_ids') or [] if item is not None)
                resolved_expected_date = expected_date
                if resolved_expected_date is None and len(group.get('request_expected_dates') or []) == 1:
                    resolved_expected_date = group['request_expected_dates'][0]

                detail_list = [
                    PurchaseOrderDetailModel(
                        request_detail_id=int(item['request_detail_id']),
                        mold_id=item.get('mold_id'),
                        mold_no=item.get('mold_no'),
                        quantity=float(item['remaining_quantity'] or 0),
                        unit_price=item.get('unit_price'),
                        total_price=float(item.get('total_price') or 0),
                    )
                    for item in group.get('details', [])
                ]

                purchase_order = PurchaseOrderModel(
                    order_no=group.get('order_no'),
                    request_id=group['request_ids'][0] if len(group.get('request_ids') or []) == 1 else None,
                    partner_id=group['supplier_id'],
                    partner_name=group.get('supplier_name'),
                    mold_id=group['mold_id'],
                    mold_no=group.get('mold_no'),
                    receive_mode=group.get('receive_mode') or 'company_warehouse',
                    receive_party_type=group.get('receive_party_type'),
                    receive_party_id=group.get('receive_party_id'),
                    receive_party_name=group.get('receive_party_name'),
                    expected_date=resolved_expected_date,
                    buyer_id=operator_id,
                    buyer_name=operator_name,
                    remark=remark,
                    created_by=operator_id,
                    created_at=now,
                    total_amount=round(sum(float(detail.total_price or 0) for detail in detail_list), 2),
                    exclude_order_ids=list(exclude_order_ids or []),
                    detail_list=detail_list,
                )
                db_purchase_order = await service._create_purchase_order_core(db, purchase_order)
                created_orders.append(
                    PurchaseOrderBatchCreateItemModel(
                        order_id=int(db_purchase_order.id),
                        order_no=str(db_purchase_order.order_no),
                        supplier_id=group['supplier_id'],
                        supplier_name=group.get('supplier_name'),
                        mold_id=group['mold_id'],
                        mold_no=group.get('mold_no'),
                        receive_mode=group.get('receive_mode'),
                        receive_party_type=group.get('receive_party_type'),
                        receive_party_id=group.get('receive_party_id'),
                        receive_party_name=group.get('receive_party_name'),
                        request_ids=group.get('request_ids') or [],
                        request_nos=group.get('request_nos') or [],
                        detail_count=int(group.get('detail_count') or 0),
                        total_quantity=float(group.get('total_quantity') or 0),
                        total_amount=float(group.get('total_amount') or 0),
                    )
                )
            purchase_request_service = cls._facade_module_attr(service, 'PurchaseRequestService', PurchaseRequestService)
            for request_id in affected_request_ids:
                await purchase_request_service.sync_status_by_detail_services(db, {request_id})
                await purchase_request_service.refresh_purchase_request_flow_fields(db, request_id)
            if commit:
                await db.commit()
        except Exception:
            if commit:
                await db.rollback()
            raise

        return PurchaseOrderBatchCreateResultModel(
            order_count=len(created_orders),
            total_detail_count=sum(order.detail_count for order in created_orders),
            total_quantity=round(sum(float(order.total_quantity or 0) for order in created_orders), 3),
            total_amount=round(sum(float(order.total_amount or 0) for order in created_orders), 2),
            orders=created_orders,
        )

    @classmethod
    async def create_purchase_orders_from_split_services(
        cls,
        db: AsyncSession,
        split_request: PurchaseOrderSplitRequestModel,
        operator_id: int | None = None,
        operator_name: str | None = None,
        *,
        order_service=None,
    ) -> PurchaseOrderBatchCreateResultModel:
        service = cls._order_service(order_service)
        candidates = await service._collect_split_candidates(db, split_request)
        groups = service._build_purchase_order_groups(candidates, split_request)
        return await service.create_purchase_orders_from_workbench_groups_services(
            db,
            groups,
            expected_date=split_request.expected_date,
            operator_id=split_request.buyer_id or operator_id,
            operator_name=split_request.buyer_name or operator_name,
            remark=split_request.remark,
        )

    @classmethod
    async def add_purchase_order_services(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> PurchaseOrder:
        service = cls._order_service(order_service)
        db_purchase_order = await service._create_purchase_order_core(db, purchase_order)
        await db.commit()
        if purchase_order.request_id:
            purchase_request_service = cls._facade_module_attr(service, 'PurchaseRequestService', PurchaseRequestService)
            await purchase_request_service.mark_as_ordered_services(db, purchase_order.request_id)
        return db_purchase_order
